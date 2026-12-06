"""Shared, loss-aware JSON preflight for Tavern-family artifacts.
Not a native validator, runtime, PNG reader, or cross-platform converter.
Never executes extension data or reads network assets.
"""
import hashlib,json,math,datetime
from copy import deepcopy
MAX_BYTES=8*1024*1024
V1=('name','description','personality','scenario','first_mes','mes_example')
TEXT=V1+('creator_notes','system_prompt','post_history_instructions','creator','character_version')
BASE=set(TEXT)|{'alternate_greetings','tags','extensions','character_book'}
V3={'assets','nickname','creator_notes_multilingual','source','creation_date','modification_date','group_only_greetings'}
BOOK={'name','description','scan_depth','token_budget','recursive_scanning','extensions','entries'}
ENTRY={'id','keys','secondary_keys','content','extensions','enabled','insertion_order','case_sensitive','name','priority','comment','selective','constant','position','use_regex'}
WI={'uid','key','keysecondary','content','comment','order','position','disable','constant','selective'}
def _hash(b):return hashlib.sha256(b).hexdigest()
def _ptr(p,k):return p+'/'+str(k).replace('~','~0').replace('/','~1')
def _dump(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode('utf-8')
def _same(a,b):return _dump(a)==_dump(b)
def _load(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:raise ValueError('Expected JSON bytes within local 8 MiB bound')
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('Duplicate JSON member: '+k)
            d[k]=v
        return d
    def invalid(x):raise ValueError('Nonfinite JSON')
    try:
        x=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=pairs,parse_constant=invalid)
        _dump(x) # Reject nonfinite overflow, invalid Unicode and excessive nesting.
        if type(x) is not dict:raise ValueError('Expected object')
        return x
    except (UnicodeError,RecursionError,OverflowError,TypeError) as e:raise ValueError('Invalid JSON') from e

def inspect_json(raw):
    x=_load(raw);errors=[];risks=set();mirrors=[];count=0
    def error(path,msg):errors.append({'path':path,'reason':msg})
    def typed(d,k,t,p,required=False):
        if k not in d:
            if required:error(_ptr(p,k),'missing field')
            return
        if type(d[k]) is not t:error(_ptr(p,k),'wrong type')
    def keys(d,k,p,required=False):
        typed(d,k,list,p,required)
        if type(d.get(k)) is list:
            if any(type(s) is not str for s in d[k]):error(_ptr(p,k),'expected string array')
            elif any(s.startswith('/') or '{{' in s or '}}' in s or not s.strip() for s in d[k]):risks.add(_ptr(p,k))
    def lore(b,p,world=False,v=None):
        nonlocal count
        if type(b) is not dict:error(p,'expected book object');return
        entries=b.get('entries');expected=dict if world else list
        if type(entries) is not expected:error(_ptr(p,'entries'),'unexpected entries shape');return
        count=len(entries)
        if count>4096:error(_ptr(p,'entries'),'local entry bound exceeded')
        if not world:
            typed(b,'extensions',dict,p,True)
            for k in ('name','description'):typed(b,k,str,p)
            typed(b,'recursive_scanning',bool,p)
            for k in ('scan_depth','token_budget'):
                if k in b and type(b[k]) not in (int,float):error(_ptr(p,k),'expected number')
        for k in b:
            if k!='entries' and (world or k not in BOOK or k in ('scan_depth','token_budget','recursive_scanning') or (k=='extensions' and b[k]!={})):risks.add(_ptr(p,k))
        ids=set()
        for i,e in (entries.items() if world else enumerate(entries)):
            ep=_ptr(_ptr(p,'entries'),i)
            if type(e) is not dict:error(ep,'expected entry object');continue
            typed(e,'content',str,ep,True)
            keys(e,'key' if world else 'keys',ep,True);keys(e,'keysecondary' if world else 'secondary_keys',ep)
            ident='uid' if world else 'id'
            if world:
                typed(e,'uid',int,ep,True);typed(e,'order',int,ep,True);typed(e,'position',int,ep,True)
                if 'uid' in e and (type(e['uid']) is not int or str(e['uid'])!=i):error(ep,'UID/key mismatch')
                # Hybrid community World Info carries both native fields and aliases.
                # Compare only observed pairs; do not infer missing defaults or order semantics.
                for alias,original in (('id','uid'),('keys','key'),('secondary_keys','keysecondary'),('enabled','disable')):
                    if alias not in e:continue
                    path=_ptr(ep,alias)
                    if alias in ('keys','secondary_keys'):keys(e,alias,ep)
                    else:typed(e,alias,int if alias=='id' else bool,ep)
                    if original not in e:continue
                    mirrors.append(path)
                    expected=not e[original] if alias=='enabled' and type(e[original]) is bool else e[original]
                    if not _same(e[alias],expected):error(path,'hybrid alias conflicts with '+original)
            else:
                typed(e,'enabled',bool,ep,True);typed(e,'extensions',dict,ep,True)
                if type(e.get('insertion_order')) not in (int,float):error(_ptr(ep,'insertion_order'),'expected numeric insertion order')
                if v==3:typed(e,'use_regex',bool,ep,True)
            if ident in e:
                val=e[ident]
                if type(val) not in ((int,) if world else ((int,float,str) if v!=2 else (int,float))):error(_ptr(ep,ident),'invalid ID type')
                else:
                    key=(type(val) is str,val)
                    if key in ids:error(_ptr(ep,ident),'duplicate entry ID')
                    ids.add(key)
            for k in ('constant','selective','disable' if world else 'enabled','use_regex'):
                if k in e:typed(e,k,bool,ep)
            for k in e:
                if world:
                    if k not in WI or k in ('position','selective','constant','keysecondary','disable'):risks.add(_ptr(ep,k))
                elif k not in ENTRY or k in ('case_sensitive','priority','position','selective','secondary_keys','constant','use_regex') or (k=='extensions' and e[k]!={}):risks.add(_ptr(ep,k))
            if type(e.get('content')) is str and any(line.lstrip().startswith('@@') for line in e['content'].splitlines()):risks.add(_ptr(ep,'content'))
    fmt='unknown'
    if x.get('spec')=='lorebook_v3':
        fmt='lorebook-v3';lore(x.get('data'),'/data',v=3)
        for k in set(x)-{'spec','data'}:risks.add(_ptr('',k))
    elif 'spec' in x or 'spec_version' in x:
        if x.get('spec') in ('chara_card_v2','chara_card_v3'):
            v=int(x['spec'][-1]);fmt='ccv'+str(v);d=x.get('data')
            if x.get('spec_version')!=f'{v}.0':error('/spec_version','unexpected version')
            if type(d) is not dict:error('/data','expected object')
            else:
                for k in TEXT:typed(d,k,str,'/data',True)
                for k in ('alternate_greetings','tags')+ (('group_only_greetings',) if v==3 else ()):keys(d,k,'/data',True)
                typed(d,'extensions',dict,'/data',True)
                for k in d:
                    if k=='character_book':
                        risks.add('/data/character_book');lore(d[k],'/data/character_book',v=v)
                    elif k not in BASE or (k=='extensions' and d[k]!={}) or k in ('system_prompt','post_history_instructions') and d[k]:risks.add(_ptr('/data',k))
                for k in x:
                    if k in V1:
                        mirrors.append(_ptr('',k));risks.add(_ptr('',k))
                        if k not in d or not _same(x[k],d[k]):error(_ptr('',k),'legacy mirror conflicts with data')
                    elif k not in ('spec','spec_version','data'):risks.add(_ptr('',k))
    elif all(k in x for k in V1):
        fmt='ccv1'
        for k in V1:typed(x,k,str,'',True)
        for k in set(x)-set(V1):risks.add(_ptr('',k))
    elif type(x.get('entries')) is dict:
        fmt='st-world-info';lore(x,'',world=True)
    elif type(x.get('entries')) is list:
        fmt='character-book-unspecified';lore(x,'')
    if fmt=='unknown':error('','unrecognized or unsupported format')
    return {'format':fmt,'raw_sha256':_hash(raw),'data_sha256':_hash(_dump(x)),'bytes':len(raw),'book_entries':count,'mirrors':sorted(mirrors),'review_paths':sorted(risks),'errors':errors,'native_verified':False}

def compare_readback(before,after):
    a,b=_load(before),_load(after);changes=[]
    def walk(a,b,p):
        if type(a) is not type(b):changes.append({'path':p,'kind':'type_changed'});return
        if type(a) is dict:
            for k in sorted(a.keys()|b.keys()):
                q=_ptr(p,k)
                if k not in a:changes.append({'path':q,'kind':'added'})
                elif k not in b:changes.append({'path':q,'kind':'removed'})
                else:walk(a[k],b[k],q)
        elif type(a) is list:
            for i in range(max(len(a),len(b))):
                q=_ptr(p,i)
                if i>=len(a):changes.append({'path':q,'kind':'added'})
                elif i>=len(b):changes.append({'path':q,'kind':'removed'})
                else:walk(a[i],b[i],q)
        elif not _same(a,b):changes.append({'path':p,'kind':'changed'})
    walk(a,b,'')
    return {'equal_data':not changes,'equal_bytes':before==after,'changes':changes,'native_verified':False,'semantic_equivalence':False}

def _plan_reuse(r,destination,today,evidence):
    issues=[]
    try:date_ok=datetime.date.fromisoformat(today).isoformat()==today
    except (ValueError,TypeError):date_ok=False
    ev=evidence if type(evidence) is dict else {}
    covered=ev.get('reviewed_paths',[])
    if not date_ok or type(destination) is not str or not destination.strip() or any(ev.get(k)!=v for k,v in {'destination':destination,'format':r['format'],'carrier':'json','direction':'import','checked_on':today,'source_sha256':r['raw_sha256']}.items()) or not isinstance(ev.get('source'),str) or not ev['source'].startswith('https://'):
        issues.append('Missing current exact-format/direction/destination evidence')
    if type(covered) is not list or any(type(p) is not str for p in covered) or set(r['review_paths'])-set(covered):issues.append('Unreviewed source features')
    if r['format']=='character-book-unspecified':issues.append('Resolve standalone Character Book edition and native route explicitly')
    if r['errors']:issues.append('Source preflight errors')
    return {'destination':destination,'status':'review_required' if issues else 'reuse_candidate','issues':issues,'native_verified':False,'free_release_status':'PROVISIONAL','strategy':'retain original bytes; run native validator and free/policy checks; no automatic conversion'}

def plan_reuse(raw,destination,today,evidence):
    r=inspect_json(raw)
    return {'source':r,**_plan_reuse(r,destination,today,evidence)}

def plan_reuse_many(raw,today,targets):
    if type(targets) is not dict or not 1<=len(targets)<=128 or any(type(t) is not str or not t.strip() for t in targets):raise ValueError('Expected 1–128 named destination evidence records')
    r=inspect_json(raw)
    return {'source':r,'targets':{t:_plan_reuse(r,t,today,e) for t,e in targets.items()},'native_verified':False,'free_release_status':'PROVISIONAL'}

def revise_text(raw,source_sha256,edits):
    r=inspect_json(raw)
    if r['errors'] or r['format'] not in ('ccv1','ccv2','ccv3') or source_sha256!=r['raw_sha256']:raise ValueError('Wrong, stale or conflicting source')
    x=_load(raw);d=x if r['format']=='ccv1' else x['data']
    if type(edits) is not dict or not edits or any(k not in TEXT or k not in d or type(v) is not str for k,v in edits.items()):raise ValueError('Only existing known text fields can be revised')
    # ACCAICE local editorial safeguard, not a card-format requirement.
    for k in ('name','first_mes'):
        if d[k].strip() and not edits.get(k,d[k]).strip():raise ValueError('Revision would erase existing '+k)
    core=('description','personality')
    if any(d[k].strip() for k in core) and not any(edits.get(k,d[k]).strip() for k in core):
        raise ValueError('Revision would erase the existing character definition')
    for k,v in edits.items():
        d[k]=v
        if d is not x and k in V1 and k in x:x[k]=v
    b=json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2).encode('utf-8')
    if inspect_json(b)['errors']:raise ValueError('Invalid revised shape')
    return b


def lore_inventory(sources):
    """Inventory selected portable books without inferring downstream activation."""
    if type(sources) is not dict or not 1<=len(sources)<=128 or any(type(k) is not str or not k.strip() or type(v) is not bytes for k,v in sources.items()):
        raise ValueError('Expected 1–128 explicitly named JSON byte sources')
    if sum(map(len,sources.values()))>64*1024*1024:
        raise ValueError('Local aggregate input limit: 64 MiB')
    buckets=('inventory','enabled_constant','enabled_nonconstant','enabled_constant_unknown','disabled','enablement_unknown')
    def empty():return {k:{'entries':0,'characters':0,'utf8_bytes':0} for k in buckets}
    totals=empty();books=[];keys={};texts={};hashes={}
    for name,payload in sources.items():
        report=inspect_json(payload)
        if report['errors']:
            raise ValueError('Source preflight failed for '+name+': '+report['errors'][0]['path']+' '+report['errors'][0]['reason'])
        x=_load(payload);fmt=report['format'];world=fmt=='st-world-info'
        if world or fmt=='character-book-unspecified':book=x;path=''
        elif fmt=='lorebook-v3':book=x['data'];path='/data'
        elif fmt in ('ccv2','ccv3') and 'character_book' in x['data']:book=x['data']['character_book'];path='/data/character_book'
        else:raise ValueError('No supported lorebook in '+name)
        volumes=empty();review_entries=0;entry_path=_ptr(path,'entries')
        rows=book['entries'].items() if world else enumerate(book['entries'])
        for i,e in rows:
            flag='disable' if world else 'enabled'
            if flag not in e:state='enablement_unknown'
            elif e[flag]==world:state='disabled'
            elif 'constant' not in e:state='enabled_constant_unknown'
            else:state='enabled_constant' if e['constant'] else 'enabled_nonconstant'
            content=e['content'];size={'entries':1,'characters':len(content),'utf8_bytes':len(content.encode('utf-8'))}
            for k in ('inventory',state):
                for metric,value in size.items():volumes[k][metric]+=value;totals[k][metric]+=value
            occurrence={'book':name,'path':_ptr(entry_path,i),'state':state,'characters':size['characters']}
            texts.setdefault(content,[]).append(occurrence)
            primary=e['key' if world else 'keys']
            mode_review=any(k in e and e[k] is not False for k in ('useRegex','use_regex'))
            special=lambda k:not k.strip() or k.lstrip().startswith('/') or '{{' in k or '}}' in k
            if mode_review or any(special(k) for k in primary):review_entries+=1
            if not mode_review:
                for k in dict.fromkeys(primary):
                    if not special(k):keys.setdefault(k,[]).append(occurrence)
        hashes.setdefault(report['raw_sha256'],[]).append(name)
        books.append({'book':name,'format':fmt,'raw_sha256':report['raw_sha256'],'book_path':path,'volume':volumes,'primary_key_review_entries':review_entries,'review_path_count':len(report['review_paths'])})
    return {'scope':'Original lore content only; explicit flags, not host defaults. Exact non-special primary-key strings are overlap hints, not matching or activation. No alias double counting, implicit deduplication, tokenization, budget or prompt assembly.',
            'books':books,'totals':totals,'distinct_literal_keys':len(keys),
            'shared_literal_keys':[{'key':k,'occurrences':v} for k,v in sorted(keys.items()) if len({o['book'] for o in v})>1],
            'duplicate_content':[{'content_sha256':_hash(k.encode('utf-8')),'occurrences':v} for k,v in texts.items() if len(v)>1],
            'duplicate_sources':[{'raw_sha256':k,'books':v} for k,v in hashes.items() if len(v)>1],
            'activation':None,'token_count':None,'native_verified':False}
