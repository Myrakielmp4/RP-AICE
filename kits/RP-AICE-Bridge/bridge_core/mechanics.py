"""Source-bound, human-reviewed migration inventory. No JavaScript execution or transpilation."""
import hashlib,json
from .platform_policy import LIMITS
DESTINATIONS={'core','lorebook','logic','luau','llm','manual','unsupported'}

def prepare(request):
    if not isinstance(request,dict):raise ValueError('Expected source request')
    sources=request.get('sources')
    if not isinstance(sources,dict) or not sources or len(sources)>100 or any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() or len(v.encode('utf-8'))>400000 for k,v in sources.items()):raise ValueError('Expected 1–100 named nonblank scripts, at most 400000 UTF-8 bytes each (local guard)')
    rows=[{'id':k,'sha256':hashlib.sha256(v.encode()).hexdigest(),'bytes':len(v.encode()),'lines':len(v.splitlines())} for k,v in sorted(sources.items())]
    revision=hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'schema':'rp-aice-bridge.mechanics-review/v1','revision':revision,'sources':rows,'destinations':sorted(DESTINATIONS),'native_verified':False,'scope':'Inventory only. Review each source for semantics, dependencies, state, triggers, data and loss; no JavaScript executed.'}

def plan_review(r):
    p=prepare(r);sources=r['sources'];rows=r.get('mechanics');coverage=r.get('coverage')
    if r.get('reviewed') is not True or r.get('revision')!=p['revision']:raise ValueError('Explicit review of exact source revision required')
    if not isinstance(rows,list) or not rows or len(rows)>500 or not isinstance(coverage,dict) or set(coverage)!=set(sources) or any(v!='reviewed' for v in coverage.values()):raise ValueError('Review each source; expected 1–500 mechanics')
    by={};covered=set()
    for m in rows:
        if not isinstance(m,dict):raise ValueError('Invalid mechanic')
        ident=m.get('id');src=m.get('source');a,b=m.get('start'),m.get('end');cost=m.get('budget');deps=m.get('dependencies');dest=m.get('destination')
        if not isinstance(ident,str) or not ident.strip() or ident in by or not isinstance(src,str) or src not in sources or not isinstance(dest,str) or dest not in DESTINATIONS:raise ValueError('Invalid identity, source or destination')
        lines=sources[src].splitlines()
        if type(a) is not int or type(b) is not int or not 1<=a<=b<=len(lines) or m.get('quote')!='\n'.join(lines[a-1:b]):raise ValueError('Evidence does not match exact source lines')
        if any(not isinstance(m.get(k),str) or not m[k].strip() for k in ('description','limitations')):raise ValueError('Describe behavior and limitations explicitly')
        if not isinstance(deps,list) or any(not isinstance(d,str) or not d.strip() or d==ident for d in deps) or len(set(deps))!=len(deps):raise ValueError('Invalid dependencies')
        if not isinstance(cost,dict) or set(cost)!=set(LIMITS) or any(type(v) is not int or v<0 for v in cost.values()) or cost['scripts']+cost['llm_rules']>cost['rules']:raise ValueError('Invalid resource budget')
        if dest=='luau' and not cost['scripts'] or dest=='llm' and not cost['llm_rules'] or dest=='logic' and cost['rules']<=cost['scripts']+cost['llm_rules']:raise ValueError('Destination lacks relevant rule budget')
        by[ident]=m;covered.add(src)
    if covered!=set(sources):raise ValueError('Every source needs evidence-backed entries')
    edges={k:set() for k in by}
    for k,m in by.items():
        for d in m['dependencies']:
            if d not in by:raise ValueError('Unknown dependency '+d)
            edges[k].add(d);edges[d].add(k)
    domains=r.get('domains')
    if domains is not None and (not isinstance(domains,dict) or set(domains)!=set(by) or any(not isinstance(d,str) or not d.strip() or d!=d.strip() for d in domains.values())):raise ValueError('Assign every mechanic to one explicit specialization domain')
    pending=set(by);groups=[];unallocated=[];components=[]
    while pending:
        todo=[min(pending)];component=set()
        while todo:
            k=todo.pop()
            if k in component:continue
            component.add(k);todo.extend(edges[k]-component)
        pending-=component;ids=sorted(component);cost={k:sum(by[i]['budget'][k] for i in ids) for k in LIMITS};components.append({'mechanics':ids,'budget':cost})
        if any(cost[k]>LIMITS[k] for k in LIMITS):unallocated.append(ids);continue
        g=next((g for g in groups if all(g['budget'][k]+cost[k]<=LIMITS[k] for k in LIMITS)),None)
        if g is None:g={'mechanics':[],'budget':dict.fromkeys(LIMITS,0)};groups.append(g)
        g['mechanics'].extend(ids)
        for k in LIMITS:g['budget'][k]+=cost[k]
    cross=[]
    if domains is not None:
        cross=[{'mechanic':k,'dependency':d,'from_domain':domains[k],'to_domain':domains[d]} for k,m in by.items() for d in m['dependencies'] if domains[k]!=domains[d]]
        groups=[];unallocated=[]
        for domain in sorted(set(domains.values())):
            ids=sorted(k for k in by if domains[k]==domain);cost={k:sum(by[i]['budget'][k] for i in ids) for k in LIMITS}
            if any(cost[k]>LIMITS[k] for k in LIMITS):unallocated.append(ids)
            else:groups.append({'domain':domain,'mechanics':ids,'budget':cost})
    manual=[k for k,m in by.items() if m['destination'] in ('manual','unsupported')]
    return {'schema':'rp-aice-bridge.mechanics-plan/v1','revision':p['revision'],'ready':not unallocated and not cross and (domains is not None or len(groups)<=1) and not manual,'specialized':domains is not None,'cross_domain_dependencies':cross,'simultaneous_verified':False,'native_verified':False,'components':components,'groups':groups,'unallocated':unallocated,'manual_or_unsupported':manual,'mechanics':rows,'scope':'Ready means reviewed evidence and per-domain additive budgets, not equivalent behavior. Coverage is reviewer declared. Explicit domains are independent; direct cross-domain dependencies block. Without domains, groups are unclassified budget suggestions, not a deployment plan. No shared state, scheduling or target code generated.'}
