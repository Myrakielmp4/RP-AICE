"""Assistant-side graph review of supplied snapshots; no native import or semantic certification."""
import hashlib
import json
from collections import defaultdict, deque

KINDS={'character','persona','world','scenario','lorebook','script','memory','opening','metadata','asset','collection','other'}
STATUSES={'fact','belief','rumor','proposal','unknown'}
ROLES={'primary','projection','required_repeat','other'}

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')).hexdigest()

def _shape(row,keys):
    if not isinstance(row,dict) or set(row)!=set(keys.split()):raise ValueError('Expected exactly '+keys)

def _text(x):
    return isinstance(x,str) and bool(x.strip())

def _count(x):
    return x is None or type(x) is int and 0<=x<=10**12

def _ids(x):
    return isinstance(x,list) and all(_text(v) for v in x) and len(x)==len(set(x))

def audit(request):
    """Compare reviewer-declared scalar facts only in explicit coactivation scenarios.
    Counts are conditional arithmetic, not measured native totals. Findings never edit resources.
    """
    _shape(request,'resources claims profiles')
    resources,claims,profiles=(request[k] for k in ('resources','claims','profiles'))
    if not isinstance(resources,dict) or not 1<=len(resources)<=512 or not isinstance(claims,list) or len(claims)>4096 or not isinstance(profiles,list) or not 1<=len(profiles)<=128:raise ValueError('Invalid inventory or local bound exceeded')
    total_chars=0
    for rid,r in resources.items():
        _shape(r,'kind world branch fields sha256 requires tokens tokenizer')
        if not _text(rid) or r['kind'] not in KINDS or not all(_text(r[k]) for k in ('world','branch')) or not _ids(r['requires']) or len(r['requires'])>512 or not _count(r['tokens']) or not (r['tokenizer'] is None or _text(r['tokenizer'])):raise ValueError('Invalid resource '+str(rid))
        fields=r['fields']
        if not isinstance(fields,dict) or not fields or any(not _text(k) or not isinstance(v,str) for k,v in fields.items()):raise ValueError('Invalid field map')
        total_chars+=sum(len(s) for s in fields.values())
        if total_chars>4_000_000 or fingerprint(fields)!=r['sha256']:raise ValueError('Snapshot mismatch or text bound exceeded')
    seen=set(); index=defaultdict(list); claim_resources={}
    for c in claims:
        _shape(c,'id resource field quote subject property epoch value status role')
        if any(not _text(c[k]) for k in ('id','resource','field','quote','subject','property','epoch','value')) or c['id'] in seen or c['status'] not in STATUSES or c['role'] not in ROLES:raise ValueError('Invalid claim')
        r=resources.get(c['resource']); seen.add(c['id'])
        if r is None or c['field'] not in r['fields'] or c['quote'] not in r['fields'][c['field']]:raise ValueError('Unbound claim quote')
        index[c['resource']].append(c); claim_resources[c['id']]=c['resource']
    findings=[]; results=[]; seen=set()
    for p in profiles:
        _shape(p,'id active active_claims complete tokenizer limit overhead')
        pid=p['id']; active=p['active']
        if not _text(pid) or pid in seen or not _ids(active) or len(active)>512 or type(p['complete']) is not bool or not _count(p['limit']) or not _count(p['overhead']) or not (p['tokenizer'] is None or _text(p['tokenizer'])):raise ValueError('Invalid profile')
        seen.add(pid); aset=set(active); available=aset&resources.keys()
        if not _ids(p['active_claims']) or len(p['active_claims'])>4096 or any(c not in claim_resources or claim_resources[c] not in available for c in p['active_claims']):raise ValueError('Unbound active claim')
        active_claims=set(p['active_claims'])
        def add(code,ids,detail=''):
            findings.append({'profile':pid,'code':code,'ids':sorted(ids),'detail':detail})
        if aset-available:add('unavailable_resource',aset-available)
        if not p['complete']:add('incomplete_activation',[])
        if len({(resources[x]['world'],resources[x]['branch']) for x in available})>1:add('mixed_scope',available,'Check intentional crossover; no automatic merge.')
        indegree={x:0 for x in available}; dependents=defaultdict(list); groups=defaultdict(list)
        for rid in sorted(available):
            r=resources[rid]
            for dep in r['requires']:
                if dep not in resources:add('missing_dependency',[rid,dep])
                elif dep not in available:add('inactive_dependency',[rid,dep])
                elif (r['world'],r['branch'])!=(resources[dep]['world'],resources[dep]['branch']):add('cross_scope_dependency',[rid,dep])
                if dep in available:indegree[rid]+=1;dependents[dep].append(rid)
            for c in index[rid]:
                if c['id'] in active_claims and c['status']=='fact':groups[(r['world'],r['branch'],c['subject'],c['property'],c['epoch'])].append(c)
        queue=deque(sorted(x for x,n in indegree.items() if not n)); visited=set()
        while queue:
            rid=queue.popleft();visited.add(rid)
            for d in dependents[rid]:
                indegree[d]-=1
                if indegree[d]==0:queue.append(d)
        if available-visited:add('dependency_cycle',available-visited,'Cycle or downstream of a cycle; required availability graph only.')
        for key,rows in sorted(groups.items()):
            detail=' / '.join(key); ids=[c['id'] for c in rows]
            if len({c['value'] for c in rows})>1:add('conflicting_values',ids,detail)
            if sum(c['role']=='primary' for c in rows)>1:add('multiple_primaries',[c['id'] for c in rows if c['role']=='primary'],detail)
            byvalue=defaultdict(list)
            for c in rows:byvalue[c['value']].append(c)
            for same in byvalue.values():
                if len({c['resource'] for c in same})>1 and any(c['role']=='projection' for c in same):add('repeated_projection',[c['id'] for c in same],detail+'; candidate only, never delete required repetitions.')
        known=0; unknown=[]
        for rid in sorted(aset):
            r=resources.get(rid)
            if not r or r['tokens'] is None or not p['tokenizer'] or r['tokenizer']!=p['tokenizer']:unknown.append(rid)
            else:known+=r['tokens']
        known+=p['overhead'] or 0
        total=known if not unknown and p['complete'] and p['overhead'] is not None and p['tokenizer'] else None
        budget='unknown' if total is None or p['limit'] is None else 'over' if total>p['limit'] else 'within_declared_limit'
        if budget=='over':add('budget_exceeded',[],f'{total} > {p["limit"]}')
        results.append({'id':pid,'known_total':known,'total':total,'unknown_resources':unknown,'budget':budget,'limit':p['limit'],'tokenizer':p['tokenizer']})
    return {'request_sha256':fingerprint(request),'findings':findings,'profiles':results,'semantic_verified':False,'native_verified':False,'status':'candidate_requires_review','scope':'Declared scalar values, explicit coactivation and conditional count arithmetic only.'}
