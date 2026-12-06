"""Bounded reviewed SillyTavern-specific World Info / character_book interchange.
ST extensions are not a portable lorebook runtime. No evaluation of triggers.
"""
from copy import deepcopy
from .reverse import digest, encoded
from .card_versions import _book, validate_version
from tavern_interchange import world_alias_checks

MAX_BYTES = 8 * 1024 * 1024
MAX_ENTRIES = 4096
BOOKS = ('ccv2-book', 'ccv3-book')
STANDALONE_V3 = 'lorebook-v3'
EMBEDDED_BOOKS = ('ccv2-embedded', 'ccv3-embedded')
STANDARD_BOOK_SOURCES = (*BOOKS, STANDALONE_V3, *EMBEDDED_BOOKS)
BINDING_REVIEW = 'Review the original character/book association, scope, external books and activation independently. Retain the complete source card and assets; no target attachment or remote ID inferred.'
BOOK_SOURCES = (*STANDARD_BOOK_SOURCES, 'st-character-book')
# World Info field -> (SillyTavern character_book extension, validator)

def integer(low, high):
    return lambda v: type(v) is int and low <= v <= high


def nullable(check):
    return lambda v: v is None or check(v)


def boolean(v): return type(v) is bool

def string(v): return type(v) is str


NAT = integer(0, 2**31-1)
IDENT = integer(0, 2**31-1)
CONTROLS = {
    'position': ('position', integer(0, 7)),
    'selectiveLogic': ('selectiveLogic', integer(0, 3)),
    'probability': ('probability', nullable(integer(0, 100))),
    'useProbability': ('useProbability', boolean),
    'depth': ('depth', NAT),
    'role': ('role', integer(0, 2)),
    'scanDepth': ('scan_depth', nullable(integer(0, 1000))),
    'caseSensitive': ('case_sensitive', nullable(boolean)),
    'matchWholeWords': ('match_whole_words', nullable(boolean)),
    'group': ('group', string),
    'groupWeight': ('group_weight', nullable(NAT)),
    'groupOverride': ('group_override', boolean),
    'useGroupScoring': ('use_group_scoring', nullable(boolean)),
    'excludeRecursion': ('exclude_recursion', boolean),
    'preventRecursion': ('prevent_recursion', boolean),
    'delayUntilRecursion': ('delay_until_recursion', lambda v: boolean(v) or NAT(v)),
    'sticky': ('sticky', nullable(NAT)),
    'cooldown': ('cooldown', nullable(NAT)),
    'delay': ('delay', nullable(NAT)),
    'outletName': ('outlet_name', string),
    'displayIndex': ('display_index', NAT),
    'matchPersonaDescription': ('match_persona_description', boolean),
    'matchCharacterDescription': ('match_character_description', boolean),
    'matchCharacterPersonality': ('match_character_personality', boolean),
    'matchCharacterDepthPrompt': ('match_character_depth_prompt', boolean),
    'matchScenario': ('match_scenario', boolean),
    'matchCreatorNotes': ('match_creator_notes', boolean),
}
NEUTRAL = {'automationId': ('automation_id', ''), 'vectorized': ('vectorized', False),
           'triggers': ('triggers', []), 'ignoreBudget': ('ignore_budget', False)}
EXT = {ext: k for k, (ext, _) in {**CONTROLS, **NEUTRAL}.items()}
CORE = {'uid', 'key', 'keysecondary', 'comment', 'content', 'constant', 'selective', 'order', 'disable', 'addMemo', 'extensions'}


def require(ok, path, reason):
    if not ok:
        raise ValueError(f'{path}: {reason}')


def size(value):
    try:
        require(len(encoded(value)) <= MAX_BYTES, '/', 'local 8 MiB JSON limit exceeded')
    except (TypeError, UnicodeError, RecursionError) as e:
        raise ValueError('Invalid or excessively nested JSON') from e


def same(a, b):
    return type(a) is type(b) and a == b


def literal_keys(value, forbidden=()):
    """Shared conservative literal subset. Each adapter may exclude additional syntax."""
    blocked = ('{{', '}}', *forbidden)
    return type(value) is list and all(type(k) is str and k.strip() and k.strip() == k
        and not k.startswith('/') and not any(token in k for token in blocked) for k in value)


def validate_embedded_card(source, fmt):
    """Strict card subset; allow equal V1 mirror fields in actual Tavern exports.

    Do not strip unknown envelope data or reinterpret a mismatched edition.
    Validate the full canonical card while keeping the original for fingerprints.
    """
    size(source)
    require(fmt in EMBEDDED_BOOKS, '/', 'explicit embedded book edition required')
    version = fmt[3]
    require(type(source) is dict and source.get('spec') == 'chara_card_v'+version
            and source.get('spec_version') == version+'.0' and type(source.get('data')) is dict,
            '/', 'card format/version does not match explicit book selection')
    keys = {'spec', 'spec_version', 'data'}
    mirrors = {'name','description','personality','scenario','first_mes','mes_example'}
    require(set(source) - keys <= mirrors, '/', 'unknown card envelope fields require separate review')
    for key in set(source)-keys:
        require(key in source['data'] and digest(source[key]) == digest(source['data'][key]),
                '/'+key, 'conflicting legacy mirror')
    validate_version({k:source[k] for k in keys})
    return source['data']


def standard_book(source, fmt):
    """Validate the common subset, without normalization or automatic semantics.

    Return the original book and its source JSON Pointer prefix. Opaque extension
    data is still subject to the stricter destination adapter.
    """
    size(source)
    require(fmt in STANDARD_BOOK_SOURCES, '/', 'explicit standard book format required')
    prefix = ''
    if fmt == STANDALONE_V3:
        require(type(source) is dict and set(source) == {'spec', 'data'}
                and source['spec'] == 'lorebook_v3', '/', 'expected exact standalone V3 lorebook envelope')
        source = source['data']
        prefix = '/data'
    elif fmt in EMBEDDED_BOOKS:
        data = validate_embedded_card(source, fmt)
        prefix = '/data/character_book'
        require('character_book' in data, prefix, 'no embedded Character Book; external books must be supplied separately')
        source = data['character_book']
    _book(source, 'v2' if fmt in ('ccv2-book','ccv2-embedded') else 'v3')
    require(len(source['entries']) <= MAX_ENTRIES, prefix+'/entries', 'local entry limit exceeded')
    seen = set()
    for i, entry in enumerate(source['entries']):
        if 'id' in entry:
            ident = entry['id']
            require(ident not in seen, f'{prefix}/entries/{i}/id', 'duplicate source identity')
            seen.add(ident)
    return source, prefix


def prefix_source_paths(losses, mapping, prefix):
    """Paths refer to the full input, not a detached embedded book."""
    if prefix:
        for loss in losses:
            if loss['path'].startswith('/'): loss['path'] = prefix + loss['path']
        for edge in mapping:
            edge['source'] = prefix + edge['source']


def reviewed_lore_payload(request, plan):
    """One common source/candidate and exact loss-acceptance gate for all three routes."""
    require(all(request.get(k) is True for k in ('reviewed','classification_reviewed')), '/', 'explicit editorial and classification review required')
    require(all(request.get(k)==plan[k] for k in ('source_sha256','candidate_sha256')), '/', 'source or candidate fingerprint mismatch; replan')
    accepted=request.get('accepted_losses')
    require(type(accepted) is list and all(type(x) is str for x in accepted) and sorted(accepted)==sorted(x['path'] for x in plan['losses']), '/', 'exact loss acceptance required')
    return {'ready':True,'payload':plan['candidate'],'losses':plan['losses'],'warnings':plan['warnings'],'native_verified':False}


def validate_wi_entry(e, path):
    require(type(e) is dict, path, 'expected entry object')
    require(not set(e) - CORE - set(CONTROLS) - set(NEUTRAL), path, 'unknown World Info control')
    require({'uid','key','content','order','position'} <= set(e), path, 'missing uid, key, content, order or position')
    require(IDENT(e['uid']) and NAT(e['order']), path, 'expected bounded integer uid and order')
    for k in ('key','keysecondary'):
        require(literal_keys(e.get(k, [])), path+'/'+k, 'only unambiguous literal keywords; no regex or macros')
    for k in ('content','comment'):
        require(string(e.get(k,'')), path+'/'+k, 'expected text')
    require(not any(line.lstrip().startswith('@@') for line in e['content'].splitlines()), path, 'decorators require manual migration')
    for k in ('disable','constant','selective','addMemo'):
        require(boolean(e.get(k,False)), path+'/'+k, 'expected boolean')
    require(not e.get('selective',False) or bool(e.get('keysecondary')), path, 'selective entry needs secondary keys')
    require('selective' in e or not e.get('keysecondary'), path, 'explicit selective flag required with secondary keys')
    for k,(_,check) in CONTROLS.items():
        if k in e: require(check(e[k]), path+'/'+k, 'unsupported value')
    for k,(_,neutral) in NEUTRAL.items():
        if k in e: require(same(e[k],neutral), path+'/'+k, 'active control not supported')
    mirrors=e.get('extensions',{})
    require(type(mirrors) is dict, path+'/extensions', 'expected mirrored extensions object')
    for k,v in mirrors.items():
        require(k in EXT and EXT[k] in e and same(e[EXT[k]],v), path+'/extensions/'+str(k), 'unknown, absent or conflicting mirrored value')
    require(e['position'] != 7 or bool(e.get('outletName','').strip()), path, 'outlet position requires explicit outlet name')
    require(not (e.get('useProbability') is not False and e.get('probability',100) is None), path, 'ambiguous enabled probability')
    return e


def wi_to_book(source, target, losses, mapping):
    require(type(source) is dict and set(source)=={'entries'} and type(source['entries']) is dict,
            '/', 'expected standalone World Info with entries only; originalData requires separate review')
    require(0 < len(source['entries']) <= MAX_ENTRIES, '/entries', 'expected 1–4096 entries')
    rows = []
    # Stable numerical order, independent of JSON object member ordering. Explicit displayIndex is retained.
    for uid,e in source['entries'].items():
        validate_wi_entry(e,'/entries/'+str(uid))
        require(type(uid) is str and uid==str(e['uid']), '/entries', 'entry key must match canonical uid')
    for uid,e in sorted(source['entries'].items(),key=lambda kv:kv[1]['uid']):
        path='/entries/'+uid
        ext={name:deepcopy(e[k]) for k,(name,_) in CONTROLS.items() if k in e}
        ext.update({name:deepcopy(e[k]) for k,(name,_) in NEUTRAL.items() if k in e})
        row={'id':e['uid'],'keys':deepcopy(e['key']),'secondary_keys':deepcopy(e.get('keysecondary',[])),
             'comment':e.get('comment',''),'content':e['content'],'constant':e.get('constant',False),
             'selective':e.get('selective',False),'enabled':not e.get('disable',False),
             'insertion_order':e['order'],'position':'before_char' if e['position']==0 else 'after_char','extensions':ext}
        if target=='ccv3-book':row['use_regex']=False
        if 'addMemo' in e and e['addMemo'] != bool(e.get('comment','')):
            losses.append({'path':path+'/addMemo','reason':'Editor memo toggle is not a standard Character Book field; recheck display.'})
        mapping.append({'source':path,'target':'/entries/'+str(len(rows))});rows.append(row)
    result={'extensions':{},'entries':rows};_book(result,'v3' if target=='ccv3-book' else 'v2');return result


def book_to_wi(source, src, losses, mapping):
    require(type(source) is dict, '/', 'expected Character Book')
    # Preserve the existing raw-book normalization, but use the exact full V3 envelope.
    if src==STANDALONE_V3 or src in EMBEDDED_BOOKS:
        b,prefix=standard_book(source,src)
    else:
        b=deepcopy(source);b.setdefault('extensions',{});prefix=''
    if src=='st-character-book':
        require(type(b.get('entries')) is list, '/entries', 'expected embedded entry array')
        for i,e in enumerate(b['entries']):
            require(type(e) is dict, f'/entries/{i}', 'expected entry object')
            if 'use_regex' in e:
                require(boolean(e['use_regex']), f'/entries/{i}/use_regex', 'expected boolean')
                losses.append({'path':f'/entries/{i}/use_regex','reason':'ST export compatibility flag is not an independent World Info control. This route accepts literal keys only, never V3 regex semantics.'})
                del e['use_regex']
    if src!=STANDALONE_V3 and src not in EMBEDDED_BOOKS:
        standard_book(b, 'ccv2-book' if src=='st-character-book' else src)
    require(not b['extensions'], '/extensions', 'opaque book extensions not supported')
    require(0 < len(b['entries']) <= MAX_ENTRIES, '/entries', 'expected 1–4096 entries')
    for k in ('name','description','scan_depth','token_budget','recursive_scanning'):
        if k in b:
            losses.append({'path':'/'+k,'reason':'Book-level metadata/settings are not embedded in this standalone World Info candidate; preserve original and configure separately.'})
    used=set()
    for i,e in enumerate(b['entries']):
        if 'id' in e:
            require(IDENT(e['id']) and e['id'] not in used, f'/entries/{i}/id', 'duplicate or unsupported id')
            used.add(e['id'])
    rows={};next_id=0
    for i,e in enumerate(b['entries']):
        path=f'/entries/{i}';ext=e['extensions']
        require(not set(ext)-set(EXT), path+'/extensions', 'unknown extension; no silent drop')
        require('priority' not in e, path+'/priority', 'standard budget priority cannot be mapped to ST insertion order')
        require(not e.get('use_regex',False), path+'/use_regex', 'V3 regex syntax not converted to ST literal keys')
        require('position' in e or 'position' in ext, path+'/position', 'explicit position required')
        if 'id' in e:uid=e['id']
        else:
            while next_id in used:next_id+=1
            uid=next_id;used.add(uid);next_id+=1
        pos=ext.get('position',0 if e.get('position')=='before_char' else 1)
        if 'position' in e:
            require(e['position']==('before_char' if pos==0 else 'after_char'), path+'/position', 'conflicting standard and ST extension positions')
        comment=e.get('comment',e.get('name',''))
        if 'name' in e and 'comment' in e and e['name']!=e['comment']:
            losses.append({'path':path+'/name','reason':'Distinct entry name has no separate ST memo field; retain source.'})
        row={'uid':uid,'key':deepcopy(e['keys']),'keysecondary':deepcopy(e.get('secondary_keys',[])),
             'comment':comment,'content':e['content'],'constant':e.get('constant',False),
             'selective':e.get('selective',False),'disable':not e['enabled'],'order':e['insertion_order'],
             'position':pos,'addMemo':bool(comment)}
        for k,v in ext.items():row[EXT[k]]=deepcopy(v)
        if 'case_sensitive' in e:
            require('caseSensitive' not in row or same(e['case_sensitive'],row['caseSensitive']),path+'/case_sensitive','conflicting case sensitivity')
            row['caseSensitive']=e['case_sensitive']
        if 'selective' not in e and e.get('secondary_keys'):
            raise ValueError(path+': explicit selective flag required with secondary keys')
        validate_wi_entry(row,path);rows[str(uid)]=row
        mapping.append({'source':path,'target':'/entries/'+str(uid)})
    prefix_source_paths(losses,mapping,prefix)
    return {'entries':rows}


def plan_lore_profile(request):
    require(type(request) is dict, '/', 'expected request object')
    src=request.get('source_format');target=request.get('target_format');source=request.get('source')
    require(request.get('target_profile')=='sillytavern','/target_profile','explicit SillyTavern profile required; extensions are not portable')
    size(source);losses=[];mapping=[]
    if src=='st-world-info' and target in (*BOOKS, STANDALONE_V3):
        candidate=wi_to_book(source,'ccv3-book' if target==STANDALONE_V3 else target,losses,mapping)
        if target==STANDALONE_V3:
            candidate={'spec':'lorebook_v3','data':candidate}
            for edge in mapping:edge['target']='/data'+edge['target']
    elif src in BOOK_SOURCES and target=='st-world-info':
        candidate=book_to_wi(source,src,losses,mapping)
    else:raise ValueError('Unsupported lore profile route')
    if src in EMBEDDED_BOOKS:losses.append({'path':'@binding','reason':BINDING_REVIEW})
    size(candidate)
    return {'schema':'rp-aice-bridge.lore-profile-plan/v1','source_format':src,'target_format':target,'target_profile':'sillytavern',
            'source_sha256':digest(source),'candidate_sha256':digest(candidate),'candidate':candidate,'mapping':mapping,'losses':losses,
            'warnings':['SillyTavern extension semantics only, not universal V2/V3 semantics. Review global matching, token budget, recursion, equal-order ties, display order, groups and timing before attaching the book. Entry array order or missing IDs may be normalized. Never overwrite an existing attached book without a backup. No runtime or native import verification.'],
            'status':'editorial_review_required','native_verified':False}


def build_lore_profile(request):
    return reviewed_lore_payload(request, plan_lore_profile(request))


def _validate_janitor_array(source):
    """Observed 2026-12-02 editor baseline; no import or runtime claim."""
    require(0 < len(source) <= MAX_ENTRIES, '/', 'expected nonempty bounded Janitor editor array')
    ids=set()
    for i,e in enumerate(source):
        path=f'/{i}'
        require(type(e) is dict,path,'expected native Janitor entry object')
        for k in ('category','id','content','keysRaw','keywordsRaw'):
            require(type(e.get(k)) is str and (k not in ('category','id') or bool(e[k].strip())),path+'/'+k,'invalid native editor text field')
        require(e['id'].casefold() not in ids,path+'/id','duplicate native ID')
        ids.add(e['id'].casefold())
        require(type(e.get('enabled')) is bool,path+'/enabled','expected explicit native enablement')
        require(type(e.get('key')) is list and all(type(k) is str for k in e['key']),path+'/key','expected native string key array')
        for k in ('minMessages','priority','probability','insertion_order'):
            require(type(e.get(k)) is int and e[k]>=0 and (k!='probability' or e[k]<=100),path+'/'+k,'invalid native integer control')
        require(not e['enabled'] or bool(e['content'].strip()),path+'/content','enabled content cannot be blank')
        if 'uid' in e:require(type(e['uid']) is int,path+'/uid','expected integer legacy UID')
        if 'constant' in e:require(type(e['constant']) is bool,path+'/constant','expected explicit boolean if supplied')
        if 'keys' in e:require(type(e['keys']) is list and e['keys']==e['key'],path+'/keys','conflicting primary-key alias')


def static_lore_source(source, source_format=None):
    """Shared, nonexecuting inventory for bounded static native drafts.

    Return original entries with stable source pointers and legacy dot labels.
    No ST intermediary, activation defaults, or inferred keywords. Caller owns
    destination policy (e.g. retain disabled candidate vs withhold chapter).
    """
    size(source)
    native_array=type(source) is list
    require(type(source) is dict or (native_array and source_format is None), '/', 'expected lore source object or native Janitor array')
    pending=[source]
    while pending:
        value=pending.pop()
        if type(value) is dict:
            require(all(type(k) is str for k in value), '/', 'JSON object keys must be strings')
            pending.extend(value.values())
        elif type(value) is list:pending.extend(value)
    if native_array:
        _validate_janitor_array(source)
        # Internal inventory view only; hashes and paths refer to the original array.
        root, prefix = {'entries':source}, ''
        kind, field, body, title, keys = 'janitor_native_lorebook', 'entries', 'content', 'comment', 'key'
        items = enumerate(source)
    elif source_format is not None:
        root, prefix = standard_book(source, source_format)
        kind, field, body, title, keys = source_format, 'entries', 'content', 'name', 'keys'
        items = enumerate(root[field])
    elif source.get('spec') == 'lorebook_v3':
        root, prefix = standard_book(source, STANDALONE_V3)
        kind, field, body, title, keys = 'lorebook_v3', 'entries', 'content', 'name', 'keys'
        items = enumerate(root[field])
    elif 'spec' not in source and source.get('schema') == 'vflip_lorebook_v1':
        require(type(source.get('schema_version')) is int and source['schema_version']==1 and type(source.get('entries')) is list, '/', 'invalid vFlip lorebook envelope')
        from .import_formats import inspect_external
        info=inspect_external(source)
        require(info['shape_ok'], '/', '; '.join(info['errors']))
        root, prefix = source, ''
        kind, field, body, title, keys = 'vflip_lorebook_v1', 'entries', 'content', 'title', 'keys'
        items = enumerate(root[field])
    elif not {'spec','schema','content'} & source.keys() and type(source.get('entries')) is dict:
        root, prefix = source, ''
        kind, field, body, title, keys = 'sillytavern_world_info', 'entries', 'content', 'comment', 'key'
        items = root[field].items()
    elif not {'spec','schema','entries','card','starting_scenarios'} & source.keys() and type(source.get('content')) is list and 'name' in source:
        root, prefix = source, ''
        kind, field, body, title, keys = 'saucepan_lorebook', 'content', 'text', 'title', None
        items = enumerate(root[field])
    else:
        raise ValueError('Unsupported or ambiguous lore source')
    require(len(root[field]) <= MAX_ENTRIES, prefix+'/'+field, 'local entry limit exceeded')
    rows=[]; seen=set()
    def escape(k):return str(k).replace('~','~0').replace('/','~1')
    for i,e in items:
        path='/'+escape(i) if native_array else prefix+'/'+field+'/'+escape(i)
        require(type(e) is dict, path, 'expected entry object')
        require(type(e.get(body)) is str, path+'/'+body, 'expected entry text')
        label_field=title if title in e else 'comment' if 'comment' in e else None
        label=e[label_field] if label_field else ''
        require(type(label) is str, path+'/'+title, 'expected entry title')
        if kind=='sillytavern_world_info':
            require(keys in e,path+'/'+keys,'missing trigger keys')
            _,conflicts=world_alias_checks(e)
            for alias,reason in conflicts:require(False,path+'/'+alias,reason)
        raw=e.get(keys,[]) if keys else []
        require(type(raw) is list and all(type(k) is str for k in raw), path, 'malformed trigger keys')
        for k in ('disable','enabled','use_regex','useRegex'):
            if k in e: require(type(e[k]) is bool, path+'/'+k, 'expected boolean')
        if 'disable' in e and 'enabled' in e:
            require(e['disable'] != e['enabled'],path,'contradictory enabled/disable flags')
        for k in ('uid','id'):
            if k in e:
                ident=e[k]
                require(type(ident) in (str,int,float) and (type(ident) is not str or bool(ident.strip())),path+'/'+k,'invalid source identity')
                # Separate uid/id namespaces; duplicate explicit identity within one is ambiguous.
                require((k,ident) not in seen,path+'/'+k,'duplicate source identity')
                seen.add((k,ident))
        ext=e.get('extensions',{})
        require(type(ext) is dict,path+'/extensions','expected extension object')
        dynamic=any(k in e or k in ext for k in ('scriptSource','contentKind','script','code')) or any(x.get('activationScript') not in (None,'') or x.get('activation_script') not in (None,'') or x.get('automationId') not in (None,'') or x.get('automation_id') not in (None,'') for x in (e,ext)) or has_decorator(e[body])
        # Unknown extension data stays in original, never executed or copied into static text.
        unsafe_keys=not literal_keys(raw) or any(x.get(k) is True for x in (e,ext) for k in ('use_regex','useRegex'))
        rows.append({'path':path,'legacy_path':path if native_array or prefix or source_format is not None else f'{field}.{i}', 'entry':e,
                     'title':label or f'Entry {i}', 'body':e[body], 'keys':[] if unsafe_keys else deepcopy(raw),
                     'unsafe_keys':unsafe_keys,'dynamic':dynamic,'disabled':e.get('disable') is True or e.get('enabled') is False,
                     'key_field':keys, 'text_fields':{body} | ({label_field} if label_field else set()) | ({keys} if keys else set())})
    return kind,root,prefix,field,rows


def has_decorator(text):
    return any(line.lstrip().startswith('@@') for line in text.splitlines())


def static_review_errors(request, plan):
    errors=[]
    if request.get('reviewed') is not True or request.get('classification_reviewed') is not True:
        errors.append('Explicit editorial and classification review required')
    if request.get('source_sha256') != plan['source_sha256']:
        errors.append('Source fingerprint mismatch')
    r=request.get('resolutions')
    if not isinstance(r,dict) or set(r)!={x['path'] for x in plan['review']} or any(not isinstance(v,str) or not v.strip() for v in r.values()):
        errors.append('Every review path requires a nonblank resolution')
    return errors


def static_control_reason(key):
    """Explain what needs reconciliation, without asserting target equivalence."""
    if key in {'keysRaw','keywordsRaw'}:
        return 'Janitor editor text representation: preserve original; do not reconstruct matching or infer alternate keys from raw text.'
    if key in {'disable','enabled','constant','activation','selective','selectiveLogic','secondary','secondary_keys','keysecondary','use_regex','useRegex','case_sensitive','caseSensitive','matchWholeWords','match_whole_words','minMessages','maxMessages','revealMinCloseness'}:
        return 'Activation/visibility: resolve literal matching, conditions and knowledge access in destination; not translated.'
    if key in {'sticky','cooldown','delay','delayUntilRecursion','delay_until_recursion'}:
        return 'Timing: preserve original units, trigger state, branch/reset behavior; no equivalent timer inferred.'
    if key in {'position','order','priority','insertion_order','depth','role','insertionPosition','insertionDepth','insertionOrder','insertionRole','outletName','outlet_name'}:
        return 'Injection/priority: distinguish budget selection, placement and insertion order; not translated.'
    if key in {'probability','useProbability','group','groupWeight','group_weight','groupOverride','group_override','inclusionGroup','groupPrioritize','use_group_scoring','useGroupScoring'}:
        return 'Selection: reconcile probabilistic checks, grouping and competition; do not make deterministic or unconditional.'
    if key in {'scan_depth','scanDepth','recursive_scanning','excludeRecursion','preventRecursion','exclude_recursion','prevent_recursion','vectorized','ignoreBudget','ignore_budget','token_budget'}:
        return 'Retrieval/budget: reconcile scan scope, recursion and context limits; not translated.'
    return 'Source metadata/control not translated; preserve source and resolve manually before deployment.'


def static_control_paths(row, pointer=True):
    """Enumerate exact omitted controls; drill into explicit extension keys."""
    def suffix(k):return '/'+k.replace('~','~0').replace('/','~1') if pointer else '.'+k
    for key,value in row['entry'].items():
        if key in row['text_fields']:continue
        tail=suffix(key)
        yield tail,static_control_reason(key)
        if key=='extensions' and isinstance(value,dict):
            for ext in value:yield tail+suffix(ext),static_control_reason(ext)
