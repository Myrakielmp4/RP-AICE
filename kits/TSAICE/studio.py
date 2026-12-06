"""Tavern Studio authoring diagnostics. All reports are local, not native backups."""
import math, re, unicodedata
from collections import Counter
from copy import deepcopy
MAX_ITEMS=2048

def obj(x, required, optional=()):
    if not isinstance(x,dict) or not set(required)<=set(x) or set(x)-set(required)-set(optional):
        raise ValueError('Unexpected or missing fields')
    return x

def arr(x, limit=MAX_ITEMS):
    if not isinstance(x,list) or len(x)>limit: raise ValueError('Expected bounded array')
    return x

def txt(x, limit=100000):
    if not isinstance(x,str) or not x.strip() or len(x)>limit: raise ValueError('Expected nonblank bounded text')
    x.encode('utf-8');return x

def norm(x): return unicodedata.normalize('NFKC',txt(x,256)).strip().casefold()
def integer(x,lo=0,hi=100000000):
    if type(x) is not int or not lo<=x<=hi: raise ValueError('Integer out of range')
    return x

def boolean(x):
    if type(x) is not bool: raise ValueError('Expected boolean')
    return x

def number(x,lo,hi):
    if type(x) not in (int,float) or not lo<=x<=hi: raise ValueError('Numeric value out of range')
    return x

def sha(x):
    if not isinstance(x,str) or not re.fullmatch('[a-f0-9]{64}',x): raise ValueError('Expected lowercase SHA-256')
    return x

def unique_strings(xs,limit=MAX_ITEMS):
    xs=arr(xs,limit)
    for x in xs:txt(x,256)
    if len(set(xs))!=len(xs):raise ValueError('Duplicate identifier')
    return xs

def build_world(a):
    obj(a,('entries',));out={}
    if not arr(a['entries']):raise ValueError('World book must not be empty')
    for i,e in enumerate(a['entries']):
        obj(e,('name','keys','content','enabled','order'))
        keys=unique_strings(e['keys'],64)
        if not keys or len(set(k.casefold().strip() for k in keys))!=len(keys):raise ValueError('Empty or duplicate trigger keys')
        if any(',' in k or k!=k.strip() or '{{' in k or '}}' in k or k.startswith('/') for k in keys):raise ValueError('Ambiguous trigger key')
        if any(line.lstrip().startswith('@@') for line in txt(e['content']).splitlines()):raise ValueError('Decorators require manual review')
        out[str(i)]={'uid':i,'comment':txt(e['name'],256),'key':keys,'keysecondary':[],'content':txt(e['content']),'constant':False,'selective':False,'order':integer(e['order']),'position':0,'disable':not boolean(e['enabled'])}
    return {'entries':out}

# Only neutral controls accepted by this *diagnostic*; other controls stay indeterminate.
KNOWN={'uid','comment','key','keysecondary','content','constant','selective','order','position','disable','addMemo'}
def body_volume(values):
    rows=list(values)
    return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),
            'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows)}

def inspect_world(w):
    obj(w,('entries',));es=w['entries']
    if not isinstance(es,dict) or len(es)>MAX_ITEMS:raise ValueError('Expected bounded World Info entries object')
    entries=[];collisions={};duplicates={};normalized={}
    for id,e in es.items():
        txt(id,256)
        if not isinstance(e,dict) or not {'key','content'}<=set(e):raise ValueError('Invalid World Info entry')
        keys=unique_strings(e['key'],64);content=txt(e['content']);disabled=boolean(e.get('disable',False))
        if 'uid' in e and (type(e['uid']) is not int or str(e['uid'])!=id):raise ValueError('UID mismatch')
        if 'order' in e:integer(e['order'])
        if 'position' in e:integer(e['position'])
        if 'comment' in e and not isinstance(e['comment'],str):raise ValueError('Invalid comment')
        for k in ('constant','selective','addMemo'):
            if k in e:boolean(e[k])
        if 'keysecondary' in e:unique_strings(e['keysecondary'],64)
        unsupported=sorted(set(e)-KNOWN)
        unsupported+= [k for k in ('constant','selective','keysecondary') if e.get(k)]
        if e.get('position',0)!=0:unsupported.append('position')
        if any(',' in k or k!=k.strip() or '{{' in k or '}}' in k or k.startswith('/') for k in keys):unsupported.append('ambiguous_keys')
        if not keys:unsupported.append('empty_keys')
        if any(line.lstrip().startswith('@@') for line in content.splitlines()):unsupported.append('decorators')
        if not disabled:
            for k in sorted(set(k.casefold() for k in keys)):collisions.setdefault(k,[]).append(id)
            duplicates.setdefault(content,[]).append(id)
            normalized.setdefault(content.strip().casefold(),[]).append(id)
        entries.append({'id':id,'keys':keys,'disabled':disabled,'unsupported':unsupported,'content_chars':len(content)})
    def volume(rows):return body_volume(es[e['id']]['content'] for e in rows)
    inv={'stored':volume(entries),'disabled':volume(e for e in entries if e['disabled']),
         'enabled_literal':volume(e for e in entries if not e['disabled'] and not e['unsupported']),
         'enabled_indeterminate':volume(e for e in entries if not e['disabled'] and e['unsupported'])}
    return {'entries':entries,'collisions':{k:v for k,v in collisions.items() if len(v)>1},
            'duplicate_content_groups':[v for v in duplicates.values() if len(v)>1],
            'normalized_content_groups':[ids for ids in normalized.values() if len({es[i]['content'] for i in ids})>1],
            'context_inventory':inv,'native_verified':False}

def probe_world(a):
    obj(a,('world','bound','messages','match'))
    bound=boolean(a['bound']);ms=arr(a['messages'],128)
    for m in ms:txt(m,100000)
    if sum(map(len,ms))>500000:raise ValueError('History too large')
    mode=a['match']
    if mode not in ('substring','whole-word'):raise ValueError('Explicit local match hypothesis required')
    r=inspect_world(a['world']);c=[];unknown=[]
    # Avoid a pathological work factor; matching is literal, never executing imported regex.
    if sum(len(e['keys']) for e in r['entries'])*sum(map(len,ms))>50000000:raise ValueError('Probe work limit exceeded')
    if bound:
        ms=[m.casefold() for m in ms]
        for e in r['entries']:
            if e['disabled']:continue
            if e['unsupported']:unknown.append(e['id']);continue
            if any((k.casefold() in m if mode=='substring' else re.search(r'(?<!\w)'+re.escape(k.casefold())+r'(?!\w)',m) is not None) for m in ms for k in e['keys']):c.append(e['id'])
    candidate_ids=set(c);unknown_ids=set(unknown)
    def volume(rows):return body_volume(a['world']['entries'][e['id']]['content'] for e in rows)
    enabled=[e for e in r['entries'] if not e['disabled']]
    v={'stored':r['context_inventory']['stored'],'disabled':r['context_inventory']['disabled'],
       'unbound':volume(enabled if not bound else []),
       'candidate_bodies':volume(e for e in enabled if e['id'] in candidate_ids),
       'indeterminate':volume(e for e in enabled if e['id'] in unknown_ids),
       'untriggered_literal':volume(e for e in enabled if bound and e['id'] not in candidate_ids and e['id'] not in unknown_ids)}
    return {'candidates':c,'indeterminate':unknown,'bound':bound,'match_hypothesis':mode,'native_verified':False,
            'context_volume':v,'scope':'Candidate probe only; no native selection, order, recursion or scan depth inferred'}

def compare_observed(a):
    obj(a,('expected','observed'));x=unique_strings(a['expected']);y=unique_strings(a['observed'])
    return {'missing':sorted(set(x)-set(y)),'unexpected':sorted(set(y)-set(x)),'order_matches':x==y,'matches':set(x)==set(y),'native_verified':False}

def preset(p):
    obj(p,('name','context','response','temperature','top_p','min_p','top_k','prompts'))
    txt(p['name'],256);integer(p['context'],1);integer(p['response'],1);number(p['temperature'],0,10);number(p['top_p'],0,1);number(p['min_p'],0,1);integer(p['top_k'])
    ids=[]
    for e in arr(p['prompts'],128):
        obj(e,('id','text','enabled'));ids.append(txt(e['id'],256));txt(e['text']);boolean(e['enabled'])
    unique_strings(ids)
    return p

def audit_preset(a):
    obj(a,('global','chat','model_context','fixed_tokens','world_tokens','history_tokens','overhead_tokens'))
    g=preset(a['global']);p=g if a['chat'] is None else preset(a['chat']);cap=min(p['context'],integer(a['model_context'],1))
    fixed=sum(integer(a[k]) for k in ('fixed_tokens','world_tokens','overhead_tokens'))+p['response']
    hist=integer(a['history_tokens']);available=max(0,cap-fixed);warnings=[]
    if p['context']>cap:warnings.append('Requested context exceeds model capacity')
    if p['min_p']>0 and p['top_p']<0.5:warnings.append('Combined filters may be restrictive; test with selected model')
    if fixed>cap:warnings.append('Fixed context and output reservation exceed capacity')
    return {'selected':p['name'],'scope':'global' if a['chat'] is None else 'chat','effective_context':cap,'history_capacity':available,'history_overflow':max(0,hist-available),'fixed_overflow':max(0,fixed-cap),'prompt_order':[e['id'] for e in p['prompts'] if e['enabled']],'warnings':warnings,'native_verified':False,'complete_prompt_budget':False,'zero_supplied_costs':[k for k in ('fixed_tokens','world_tokens','history_tokens','overhead_tokens') if a[k]==0]}

KINDS={'card','world','preset'}
def identity(e):
    if not isinstance(e['kind'],str) or e['kind'] not in KINDS:raise ValueError('Unknown asset kind')
    return e['kind'],norm(e['name'])

def plan_migration(a):
    obj(a,('existing','incoming','decisions','bindings'),('backup_sha256',))
    existing={}
    for e in arr(a['existing']):
        obj(e,('kind','name','sha256'));k=identity(e);sha(e['sha256'])
        if k in existing:raise ValueError('Ambiguous existing names')
        existing[k]=e
    if 'backup_sha256' in a:sha(a['backup_sha256'])
    incoming={}
    for e in arr(a['incoming']):
        obj(e,('id','kind','name','sha256'),('encrypted',));id=txt(e['id'],256);identity(e);sha(e['sha256'])
        if id in incoming:raise ValueError('Duplicate incoming ID')
        if 'encrypted' in e:boolean(e['encrypted'])
        incoming[id]=e
    ds=a['decisions']
    if not isinstance(ds,dict) or set(ds)-set(incoming):raise ValueError('Unknown decision ID')
    reserved=set(existing);claimed=set();actions=[];dest={};ready=True
    for id,e in incoming.items():
        k=identity(e);d=ds.get(id);name=e['name'];action='import';h=e['sha256']
        if id in ds:
            if not isinstance(d,dict):raise ValueError('Invalid decision')
            action=d.get('action')
            if action=='rename':
                obj(d,('action','name'));name=txt(d['name'],256);k=(e['kind'],norm(name))
                if k in reserved:raise ValueError('Rename destination already reserved')
            elif action=='skip':obj(d,('action',));name=None
            elif action=='overwrite':
                obj(d,('action','target_sha256','accept_related_data_risk'))
                if k not in existing or k in claimed or sha(d['target_sha256'])!=existing[k]['sha256'] or d['accept_related_data_risk'] is not True or 'backup_sha256' not in a:raise ValueError('Overwrite requires current target fingerprint, backup fingerprint and explicit risk acceptance')
                name=existing[k]['name']
            else:raise ValueError('Unknown decision')
        elif k in reserved:action='review';name=None
        if e.get('encrypted',False) and action!='skip':action='manual_decryption';name=None
        if action in ('review','manual_decryption'):ready=False
        if name is not None:
            if k in claimed:raise ValueError('Destination claimed twice')
            reserved.add(k);claimed.add(k);dest[id]=name
        actions.append({'id':id,'kind':e['kind'],'source':e['name'],'destination':name,'action':action,'sha256':h})
    bindings=[]
    for b in arr(a['bindings']):
        obj(b,('card','world','preset'));out={}
        for kind in KINDS:
            id=b[kind]
            if id is None and kind!='card':out[kind]=None;continue
            if not isinstance(id,str) or id not in incoming or incoming[id]['kind']!=kind:raise ValueError('Invalid binding reference')
            out[kind]=dest.get(id)
            if id not in dest:ready=False
        bindings.append(out)
    return {'ready':ready,'actions':actions,'bindings':bindings,'native_verified':False,'scope':'Manual migration plan, no writes. Hashes supplied by operator; backup existence and related-data preservation not verified.'}

def reconcile(a):
    obj(a,('request','observed'),('observed_bindings',));p=plan_migration(a['request'])
    if not p['ready']:raise ValueError('Migration plan not ready')
    observed={}
    for e in arr(a['observed']):
        obj(e,('kind','name','sha256'));k=identity(e);sha(e['sha256'])
        if k in observed:raise ValueError('Ambiguous observation')
        observed[k]=(e['sha256'],e['name'])
    expected={(e['kind'],norm(e['destination'])):(e['sha256'],e['destination']) for e in p['actions'] if e['destination'] is not None}
    # Existing unmodified assets are checked too, so require a complete inventory.
    for e in a['request']['existing']:
        expected.setdefault(identity(e),(e['sha256'],e['name']))
    missing=sorted([list(k) for k in expected.keys()-observed.keys()]);unexpected=sorted([list(k) for k in observed.keys()-expected.keys()]);changed=sorted([list(k) for k in expected.keys()&observed.keys() if expected[k]!=observed[k]])
    definitions_match=not(missing or unexpected or changed)
    bindings_match=None;missing_bindings=None;unexpected_bindings=None
    if 'observed_bindings' in a:
        kinds=('card','world','preset')
        def binding_tuple(b):
            obj(b,kinds)
            for k in kinds:
                if b[k] is None and k!='card':continue
                txt(b[k],256)
            return tuple(b[k] for k in kinds)
        exp=Counter(binding_tuple(b) for b in p['bindings'])
        obs=Counter(binding_tuple(b) for b in arr(a['observed_bindings']))
        missing_bindings=[dict(zip(kinds,row)) for row in (exp-obs).elements()]
        unexpected_bindings=[dict(zip(kinds,row)) for row in (obs-exp).elements()]
        bindings_match=not(missing_bindings or unexpected_bindings)
    return {'matches':definitions_match,'missing':missing,'unexpected':unexpected,'changed':changed,
            'bindings_match':bindings_match,'missing_bindings':missing_bindings,'unexpected_bindings':unexpected_bindings,
            'complete_reconciliation':definitions_match and bindings_match is True,'native_verified':False,
            'binding_scope':'Exact display-name multisets for declared card/world/preset rows only; no conversation IDs, order, multi-book semantics or activation verified.',
            'scope':'Compare operator supplied comparable asset hashes and optional declared binding rows, not native runtime or chat state'}

def fingerprint_asset(a):
    """Stable comparable definition hash, excluding only the separate display name.
    Not a raw-file hash, not a backup fingerprint. Never returns payload or credentials.
    """
    import hashlib,json
    from native import validate
    obj(a,('kind','payload'),('name',));kind=a['kind'];p=deepcopy(a['payload'])
    if kind=='card':
        p=validate(p);name=p['data'].pop('name')
    elif kind=='world':
        inspect_world(p);name=txt(a.get('name'),256)
    elif kind=='preset':
        preset(p);name=p.pop('name')
    else:raise ValueError('Unsupported fingerprint kind')
    if 'name' in a and a['name']!=name:raise ValueError('Name mismatch')
    raw=json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
    if len(raw)>8*1024*1024:raise ValueError('Local fingerprint size limit exceeded')
    return {'kind':kind,'name':name,'sha256':hashlib.sha256(raw).hexdigest()}
