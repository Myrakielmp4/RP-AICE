"""Creator migration policy, not a live platform contract or execution engine."""
from .tag_inventory import COMPANION_TAGS
LIMITS={'variables':15,'rules':15,'scripts':3,'llm_rules':3,'lorebooks':4}
def strings(v):
    if not isinstance(v,list) or any(not isinstance(x,str) or not x.strip() for x in v):raise ValueError('Expected nonblank string list')
    return list(dict.fromkeys(v))
def plan(d):
    if not isinstance(d,dict) or (d.get('source'),d.get('target')) not in [('janitor','saucepan'),('saucepan','janitor')]:raise ValueError('Expected Janitor/Saucepan direction')
    sp=d['target']=='saucepan';universe=d.get('universe');tags=strings(d.get('tags',[]));cw=strings(d.get('cw_tags',[]));mapping=d.get('tag_map',{});warnings=[]
    if universe is not None and (not isinstance(universe,str) or not universe.strip()):raise ValueError('Invalid universe')
    if not isinstance(mapping,dict) or any(not isinstance(k,str) or not isinstance(v,str) or not v.strip() for k,v in mapping.items()):raise ValueError('Invalid tag map')
    selected=[];unmapped=[];overflow=[];classified_cw=[];normal=0
    if not sp and universe:selected.append(universe)
    for t in list(dict.fromkeys(tags+cw)):
        if universe and t==universe:continue
        v=mapping.get(t,t)
        if sp and v not in COMPANION_TAGS:unmapped.append(t);continue
        if v in selected:continue
        is_cw=t in cw
        if (sp and not is_cw and normal>=20) or (not sp and len(selected)>=10):overflow.append(t);continue
        selected.append(v)
        if is_cw:classified_cw.append(v)
        else:normal+=1
    if not sp and not universe:warnings.append('Select universe tag before Janitor publication')
    if unmapped or overflow:warnings.append('Review omitted tags; never silently drop a warning or replace its meaning')
    if sp and cw:warnings.append('CW designation is creator supplied; verify actual CW category and editor limits')
    kind=d.get('resource_kind','character');delivery={'kind':('companion' if sp else 'bot'),'mode':'reviewed_candidate'}
    if kind in ('announcement','post'):
        title=d.get('title');body=d.get('body')
        if not isinstance(title,str) or not title.strip() or not isinstance(body,str) or not body.strip():raise ValueError('Publication title and body required')
        delivery={'kind':'post' if sp else 'announcement_bot_bio','title':title,'body':body,'mode':'editor'}
    elif kind!='character':raise ValueError('Unknown resource_kind; explicit editorial classification required')
    result={'schema':'rp-aice-bridge.platform-plan/v1','source':d['source'],'target':d['target'],'native_verified':False,'delivery':delivery,'tags':{'selected':selected,'unmapped':unmapped,'overflow':overflow,'cw':classified_cw,'ready':not unmapped and not overflow and (sp or bool(universe))},'collection':{'name':universe,'mode':'editor'} if sp and universe else None,'warnings':warnings,'lore_policy':'Consolidate reviewed compatible chapters by knowledge scope; do not impose Janitor byte limit' if sp else 'Partition by actual Janitor byte limit; preserve chapter semantics and activation; no automatic split yet'}
    if sp:
        modules=d.get('mechanics',[])
        if not isinstance(modules,list):raise ValueError('Expected mechanics array')
        totals=dict.fromkeys(LIMITS,0);groups=[];unallocated=[];names=set()
        for m in modules:
            if not isinstance(m,dict) or not isinstance(m.get('name'),str) or not m['name'].strip() or m['name'] in names or any(type(m.get(k)) is not int or m[k]<0 for k in LIMITS):raise ValueError('Invalid or duplicate module or resource counts')
            if m['scripts']+m['llm_rules']>m['rules']:raise ValueError('Scripts and LLM rules count toward rules')
            names.add(m['name'])
            for k in LIMITS:totals[k]+=m[k]
            if any(m[k]>LIMITS[k] for k in LIMITS):unallocated.append(m['name']);continue
            group=next((g for g in groups if all(g['budget'][k]+m[k]<=LIMITS[k] for k in LIMITS)),None)
            if group is None:group={'modules':[],'budget':dict.fromkeys(LIMITS,0)};groups.append(group)
            group['modules'].append(m['name'])
            for k in LIMITS:group['budget'][k]+=m[k]
        ok=all(totals[k]<=LIMITS[k] for k in LIMITS)
        result['playbooks']={'totals':totals,'limits':LIMITS.copy(),'single_budget_ok':ok,'alternative_groups':groups,'unallocated':unallocated,'simultaneous_verified':False,'scope':'Additive upper estimate; legacy alternative_groups are unclassified budget suggestions, not deployment. Use explicit domains with mechanics-plan; independence and behavior require review'}
        if not ok:warnings.append('Assign autonomous domains; consolidate true dependencies within each Playbook. Never assume shared state or functions; verify activation separately.')
    return result

def merge_lore(d):
    if not isinstance(d,dict) or not isinstance(d.get('name'),str) or not d['name'].strip() or not isinstance(d.get('books'),list) or not d['books']:raise ValueError('Expected named reviewed draft books')
    out=[];mapping=[];seen=set()
    for b in d['books']:
        if not isinstance(b,dict) or not isinstance(b.get('key'),str) or not b['key'].strip() or b['key'] in seen or not isinstance(b.get('content'),list):raise ValueError('Invalid source book')
        if set(b)-{'key','content'}:raise ValueError('Resolve book metadata separately before merge')
        seen.add(b['key'])
        for i,c in enumerate(b['content']):
            if not isinstance(c,dict) or set(c)-{'title','text','id'} or any(not isinstance(c.get(k),str) or not c[k].strip() for k in ('title','text')):raise ValueError('Resolve chapter metadata/gates before merge')
            mapping.append({'book':b['key'],'index':i,'source_id':c.get('id'),'target_index':len(out)})
            out.append({'title':c['title'],'text':c['text']})
    if not out:raise ValueError('No chapters')
    return {'draft':{'name':d['name'],'content':out},'mapping':mapping,'native_verified':False,'status':'editorial_review_required','scope':'New draft only; rebuild references, review secrecy, classification, retrieval and visibility; no source changes'}
