"""Reviewed, bounded CCv2/CCv3 structural conversion. No runtime equivalence."""
from copy import deepcopy
import json, math, re
from .portable_contract import TEXT,FIELDS
from .reverse import digest

V3_OPTIONAL={'assets','nickname','creator_notes_multilingual','source','creation_date','modification_date'}
BOOK_TYPES={'name':str,'description':str,'scan_depth':(int,float),'token_budget':(int,float),'recursive_scanning':bool,'extensions':dict,'entries':list}
ENTRY_TYPES={'keys':list,'content':str,'extensions':dict,'enabled':bool,'insertion_order':(int,float),'case_sensitive':bool,'name':str,'priority':(int,float),'id':(int,float),'comment':str,'selective':bool,'secondary_keys':list,'constant':bool,'position':str}
BOOK_REQUIRED={'extensions','entries'}
ENTRY_REQUIRED={'keys','content','extensions','enabled','insertion_order'}
MAX_CARD=8*1024*1024

def _type(value,kind,path):
    if type(value) not in (kind if isinstance(kind,tuple) else (kind,)) or (type(value) is float and not math.isfinite(value)):
        raise ValueError('Invalid type at '+path)

def _strings(value,path):
    _type(value,list,path)
    for i,x in enumerate(value):_type(x,str,f'{path}[{i}]')

def _fields(obj,types,required,path):
    _type(obj,dict,path)
    if required-set(obj) or set(obj)-set(types):raise ValueError('Unsupported or missing fields at '+path)
    for k,v in obj.items():_type(v,types[k],path+'.'+k)

def _book(book,version):
    _fields(book,BOOK_TYPES,BOOK_REQUIRED,'data.character_book')
    for i,e in enumerate(book['entries']):
        path=f'data.character_book.entries[{i}]'
        types=dict(ENTRY_TYPES);required=set(ENTRY_REQUIRED)
        if version=='v3':types.update(use_regex=bool,id=(int,float,str));required.add('use_regex')
        _fields(e,types,required,path)
        for k in ('keys','secondary_keys'):
            if k in e:_strings(e[k],path+'.'+k)
        if 'position' in e and e['position'] not in ('before_char','after_char'):raise ValueError('Unsupported position at '+path)
        if e.get('selective') and 'secondary_keys' not in e:raise ValueError('Missing secondary keys at '+path)

def validate_version(card):
    """Strict known-field subset; opaque extensions retained, not interpreted."""
    try:
        if len(json.dumps(card,ensure_ascii=False,allow_nan=False).encode('utf-8'))>MAX_CARD:raise ValueError('Card exceeds local 8 MiB bound')
    except (TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid card JSON') from e
    if not isinstance(card,dict) or set(card)!={'spec','spec_version','data'}:raise ValueError('Invalid card envelope')
    version={'chara_card_v2':'v2','chara_card_v3':'v3'}.get(card['spec']) if isinstance(card['spec'],str) else None
    if version is None or card['spec_version']!=version[1:]+'.0':raise ValueError('Expected exact V2 or V3 envelope')
    d=card['data'];types={k:str for k in TEXT};types.update(alternate_greetings=list,tags=list,extensions=dict,character_book=dict);required=set(FIELDS)
    if version=='v3':
        types.update(group_only_greetings=list,assets=list,nickname=str,creator_notes_multilingual=dict,source=list,creation_date=(int,float),modification_date=(int,float));required.add('group_only_greetings')
    _fields(d,types,required,'data')
    for k in ('alternate_greetings','tags','group_only_greetings','source'):
        if k in d:_strings(d[k],'data.'+k)
    if 'creator_notes_multilingual' in d:
        for k,v in d['creator_notes_multilingual'].items():
            if not isinstance(k,str) or not re.fullmatch('[a-z]{2}',k):raise ValueError('Expected two-letter language code')
            _type(v,str,'data.creator_notes_multilingual.'+k)
    if 'assets' in d:
        for i,a in enumerate(d['assets']):
            fields={k:str for k in ('type','uri','name','ext')};_fields(a,fields,set(fields),f'data.assets[{i}]')
            if not re.fullmatch('[a-z0-9]+',a['ext']) or not a['uri'] or not a['type']:raise ValueError('Invalid asset metadata')
        for kind in ('icon','background'):
            assets=[a for a in d['assets'] if a['type']==kind];main=sum(a['name']=='main' for a in assets)
            if main>1 or (kind=='icon' and len(assets)>1 and main!=1):raise ValueError('Ambiguous main asset')
    if 'character_book' in d:_book(d['character_book'],version)
    # Strictly JSON-compatible, including extensions (direct API must not silently stringify non-JSON keys).
    def check(v):
        if isinstance(v,dict):
            for k,x in v.items():
                if not isinstance(k,str):raise ValueError('Non-string JSON key')
                check(x)
        elif isinstance(v,list):
            for x in v:check(x)
        elif type(v) not in (str,int,float,bool,type(None)):raise ValueError('Non-JSON value')
    try:check(card)
    except RecursionError as e:raise ValueError('JSON nesting too deep') from e
    return deepcopy(card)

def opaque_extensions(d):
    b=d.get('character_book',{})
    return bool(d['extensions'] or b.get('extensions') or any(e['extensions'] for e in b.get('entries',[])))

LOSS_REASONS={
 'nickname':'Macro substitution may change; review name and all references.',
 'group_only_greetings':'V2 has no group-only opening; do not merge into ordinary openings automatically.',
 'assets':'V2 JSON cannot represent the V3 asset manifest; keep the original container and assets.',
 'creator_notes_multilingual':'V2 retains only the original creator_notes field; review the desired language and visibility.',
 'source':'V2 has no source field; keep provenance in original and ensure attribution independently.',
 'creation_date':'V2 has no creation timestamp.',
 'modification_date':'V2 has no modification timestamp.',
}

def plan_version(request):
    if not isinstance(request,dict):raise ValueError('Expected version conversion request')
    source=validate_version(request.get('source'));v=source['spec'][-2:];target=request.get('target')
    if target not in ('v2','v3') or target==v:raise ValueError('Expected the opposite card version')
    candidate=deepcopy(source);candidate.update(spec='chara_card_'+target,spec_version=target[1:]+'.0');d=candidate['data'];losses=[];warnings=['Application-specific runtime behavior is not verified. Retain the original source and assets.']
    if opaque_extensions(d):warnings.append('Opaque extensions copied exactly; their semantics and version compatibility are unverified. Review separately.')
    for i,e in enumerate(d.get('character_book',{}).get('entries',[])):
        path=f'data.character_book.entries[{i}]'
        if any(line.lstrip().startswith('@@') for line in e['content'].splitlines()):raise ValueError('Potential decorator semantics require manual migration at '+path)
        for field in ('keys','secondary_keys'):
            if any(re.fullmatch(r'/.*?/[a-zA-Z]*', key.strip(), re.DOTALL) for key in e.get(field, [])):
                raise ValueError('Ambiguous regex-delimited key requires manual migration at '+path+'.'+field)
        if target=='v3':e['use_regex']=False
        else:
            if e['use_regex']:raise ValueError('Regex activation cannot be downgraded automatically at '+path)
            if isinstance(e.get('id'),str):raise ValueError('String lore entry ID cannot be downgraded at '+path)
            del e['use_regex']
    if target=='v3':d['group_only_greetings']=[]
    else:
        for k in sorted(V3_OPTIONAL|{'group_only_greetings'}):
            if k not in d:continue
            if k!='group_only_greetings' or d[k]:losses.append({'path':'data.'+k,'reason':LOSS_REASONS[k]})
            del d[k]
    validate_version(candidate)
    return {'schema':'rp-aice-bridge.card-version-plan/v1','source_version':v,'target':target,'source_sha256':digest(source),'candidate_sha256':digest(candidate),'candidate':candidate,'losses':losses,'warnings':warnings,'status':'editorial_review_required','native_verified':False}

def build_version(request):
    p=plan_version(request)
    if any(request.get(k) is not True for k in ('reviewed','classification_reviewed')):raise ValueError('Explicit content and classification reviews required')
    if any(request.get(k)!=p[k] for k in ('source_sha256','candidate_sha256')):raise ValueError('Source or candidate fingerprint mismatch; replan')
    accepted=request.get('accepted_losses');expected=[x['path'] for x in p['losses']]
    if not isinstance(accepted,list) or any(not isinstance(x,str) for x in accepted) or sorted(accepted)!=sorted(expected):raise ValueError('Explicit exact loss acceptance required')
    return {'ready':True,'payload':p['candidate'],'losses':p['losses'],'warnings':p['warnings'],'native_verified':False}
