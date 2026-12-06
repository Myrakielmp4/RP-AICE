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
        if not _text(rid) or not _text(r['kind']) or r['kind'] not in KINDS or not all(_text(r[k]) for k in ('world','branch')) or not _ids(r['requires']) or len(r['requires'])>512 or not _count(r['tokens']) or not (r['tokenizer'] is None or _text(r['tokenizer'])):raise ValueError('Invalid resource '+str(rid))
        fields=r['fields']
        if not isinstance(fields,dict) or not fields or any(not _text(k) or not isinstance(v,str) for k,v in fields.items()):raise ValueError('Invalid field map')
        total_chars+=sum(len(s) for s in fields.values())
        if total_chars>4_000_000 or fingerprint(fields)!=r['sha256']:raise ValueError('Snapshot mismatch or text bound exceeded')
    seen=set(); index=defaultdict(list); claim_resources={}
    for c in claims:
        _shape(c,'id resource field quote subject property epoch value status role')
        if any(not _text(c[k]) for k in ('id','resource','field','quote','subject','property','epoch','value')) or c['id'] in seen or not _text(c['status']) or c['status'] not in STATUSES or not _text(c['role']) or c['role'] not in ROLES:raise ValueError('Invalid claim')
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

# Explicit semantic annotations supplement scalar canon facts; no NLP or execution.
def audit_semantics(request):
    """Check reviewer-bound annotations within explicit same-time/condition cases.

    Time values are exact comparable story ordinals, not inferred dates or estimates.
    No cross-case conclusions, condition solving, automatic precedence or edits.
    """
    _shape(request,'ensemble annotations cases')
    ensemble=request['ensemble']; base=audit(ensemble)
    resources=ensemble['resources']; profiles={p['id']:p for p in ensemble['profiles']}
    annotations=request['annotations']; cases=request['cases']
    if not isinstance(annotations,list) or len(annotations)>4096 or not isinstance(cases,list) or not 1<=len(cases)<=128:
        raise ValueError('Invalid semantic inventory or local bound exceeded')
    index={}
    shapes={'relation':'actor target property value','knowledge':'actor fact state','event':'event start end requires','rule':'actor action condition effect'}
    for a in annotations:
        _shape(a,'id resource field quote kind data')
        if any(not _text(a[k]) for k in ('id','resource','field','quote','kind')) or a['id'] in index or a['kind'] not in shapes:
            raise ValueError('Invalid semantic annotation')
        r=resources.get(a['resource'])
        if r is None or a['field'] not in r['fields'] or a['quote'] not in r['fields'][a['field']]:
            raise ValueError('Unbound semantic quote')
        d=a['data']; kind=a['kind']; _shape(d,shapes[kind])
        if kind=='event':
            if not _text(d['event']) or not _ids(d['requires']) or len(d['requires'])>512 or any(v is not None and (type(v) is not int or abs(v)>10**12) for v in (d['start'],d['end'])) or (d['start'] is not None and d['end'] is not None and d['start']>d['end']):
                raise ValueError('Invalid event interval or prerequisite')
        elif not all(_text(v) for v in d.values()):raise ValueError('Invalid annotation data')
        elif kind=='knowledge' and d['state'] not in ('knows','unknown','asserts','believes'):raise ValueError('Invalid knowledge state')
        elif kind=='rule' and d['effect'] not in ('require','forbid'):raise ValueError('Invalid rule effect')
        index[a['id']]=a
    findings=[]; seen=set(); results=[]
    for c in cases:
        _shape(c,'id profile active complete')
        if not _text(c['id']) or c['id'] in seen or not _text(c['profile']) or c['profile'] not in profiles or not _ids(c['active']) or len(c['active'])>4096 or type(c['complete']) is not bool:
            raise ValueError('Invalid semantic case')
        seen.add(c['id']); p=profiles[c['profile']]; available=set(p['active']); groups=defaultdict(list); events=defaultdict(list)
        def add(code,ids,detail=''):
            findings.append({'case':c['id'],'profile':p['id'],'code':code,'ids':sorted(set(ids)),'detail':detail})
        if not c['complete'] or not p['complete'] or available-resources.keys():add('incomplete_semantic_case',[])
        for ident in c['active']:
            a=index.get(ident)
            if a is None or a['resource'] not in available:raise ValueError('Unbound active annotation')
            r=resources[a['resource']]; scope=(r['world'],r['branch']); d=a['data']; kind=a['kind']
            if kind=='event':events[(*scope,d['event'])].append(a)
            else:
                keys={'relation':('actor','target','property'),'knowledge':('actor','fact'),'rule':('actor','action','condition')}[kind]
                groups[(kind,*scope,*(d[k] for k in keys))].append(a)
        for key,rows in sorted(groups.items()):
            kind=key[0]; field={'relation':'value','knowledge':'state','rule':'effect'}[kind]
            by=defaultdict(list)
            for a in rows:by[a['data'][field]].append(a['id'])
            detail=' / '.join(key[1:])
            if kind=='relation' and len(by)>1:add('directional_relation_conflict',[a['id'] for a in rows],detail)
            elif kind=='knowledge':
                if 'unknown' in by and 'knows' in by:add('knowledge_state_conflict',by['unknown']+by['knows'],detail)
                if 'unknown' in by and 'asserts' in by:add('knowledge_leak_candidate',by['unknown']+by['asserts'],detail)
            elif kind=='rule' and len(by)>1:add('instruction_conflict_candidate',[a['id'] for a in rows],detail+'; resolve scope, exceptions and verified precedence manually.')
        # Exact identical event annotations are projections, not divergent events.
        unique={}
        for key,rows in sorted(events.items()):
            if len({fingerprint(a['data']) for a in rows})>1:add('event_definition_conflict',[a['id'] for a in rows],' / '.join(key))
            else:unique[key]=rows
        indegree={k:0 for k in unique}; dependents=defaultdict(list)
        for key,rows in unique.items():
            d=rows[0]['data']; ids=[a['id'] for a in rows]
            for dep in d['requires']:
                dk=(*key[:2],dep)
                if dk not in unique:
                    add('prerequisite_unavailable',ids,' / '.join(dk)+'; missing or ambiguous in this case.');continue
                pre=unique[dk]; end=pre[0]['data']['end']; start=d['start']; paired=ids+[a['id'] for a in pre]
                indegree[key]+=1;dependents[dk].append(key)
                if end is None or start is None:add('event_order_unknown',paired,'Exact prerequisite completion or event start unknown.')
                elif end>start:add('prerequisite_after_start',paired,f'{end} > {start}')
        queue=deque(sorted(k for k,n in indegree.items() if not n)); visited=set()
        while queue:
            k=queue.popleft();visited.add(k)
            for dep in dependents[k]:
                indegree[dep]-=1
                if indegree[dep]==0:queue.append(dep)
        if unique.keys()-visited:add('causal_cycle_candidate',[a['id'] for k in unique.keys()-visited for a in unique[k]],'Cycle or downstream of a cycle; examine temporal scope.')
        results.append({'id':c['id'],'profile':p['id'],'annotations':len(c['active']),'declared_complete':c['complete'] and p['complete'] and not bool(available-resources.keys())})
    return {'request_sha256':fingerprint(request),'ensemble_audit':base,'findings':findings,'cases':results,'semantic_verified':False,'native_verified':False,'status':'candidate_requires_review','scope':'Reviewer-declared same-case relations, knowledge, exact time ordinals and identical-condition rules only.'}
