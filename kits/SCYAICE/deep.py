"""Offline editorial model, not ScyllaChat's runtime. Never runs supplied scripts or calls models."""
import re, hashlib, json
from collections import defaultdict, deque
from scylla_contract import validate_world,validate_card,require,exact,integer,text,bounded

def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def finding(kind,ids):return {'kind':kind,'entries':ids,'severity':'review'}

def audit_world(world):
 es=validate_world(world)['entries'];keys=defaultdict(list);contents=defaultdict(list);findings=[]
 for uid,r in es.items():
  if r.get('disable'):continue
  for k in r['key']:
   keys[k.casefold()].append(uid)
   if len(k)<3:findings.append(finding('short_key',[uid]))
  contents[' '.join(r['content'].casefold().split())].append(uid)
  if r.get('constant') and (r.get('delay') or r.get('cooldown') or r.get('probability',100)<100):findings.append(finding('constant_with_controls',[uid]))
 for label,groups in [('shared_key',keys),('duplicate_content',contents)]:
  findings.extend(finding(label,ids) for ids in groups.values() if len(ids)>1)
 orders=defaultdict(list)
 for uid,r in es.items():
  if not r.get('disable'):orders[r['order']].append(uid)
 findings.extend(finding('equal_order_budget_tie',ids) for ids in orders.values() if len(ids)>1)
 return {'entries':len(es),'enabled':sum(not r.get('disable') for r in es.values()),'findings':findings,'native_verified':False}

def matches(k,hay,r):
 if not r.get('caseSensitive',False):k,hay=k.casefold(),hay.casefold()
 if r.get('matchWholeWords',False):return re.search(r'(?<!\w)'+re.escape(k)+r'(?!\w)',hay) is not None
 return k in hay

def activated(r,hay):
 return (r.get('constant',False) or (any(matches(k,hay,r) for k in r['key']) and (not r.get('selective',False) or any(matches(k,hay,r) for k in r['keysecondary']))))

def simulate(req):
 bounded(req);exact(req,{'world','steps','costs','scan_depth','recursive'},{'max_recursion_passes'})
 es=validate_world(req['world'])['entries'];costs=req['costs'];steps=req['steps'];depth=req['scan_depth'];rec=req['recursive'];limit=req.get('max_recursion_passes',8)
 require(type(costs) is dict and set(costs)==set(es) and all(integer(v,1,10000000) for v in costs.values()),'Provide positive measured costs for every entry')
 require(integer(depth,1,1000) and type(rec) is bool and integer(limit,1,16),'Invalid scan settings')
 require(type(steps) is list and 1<=len(steps)<=256,'Expected 1–256 generation observations')
 if rec:require(all('{{' not in r['content'] for r in es.values()),'Recursive macro expansion not simulated')
 state={};previous=[];out=[]
 for s in steps:
  exact(s,{'messages','rolls','budget'});m=s['messages'];rolls=s['rolls'];budget=s['budget']
  require(type(m) is list and 1<=len(m)<=10000 and all(text(x) for x in m),'Expected full message history')
  require(len(m)>len(previous) and m[:len(previous)]==previous,'Only strictly appended history simulated; edits and swipes need separate run')
  require(type(rolls) is dict and set(rolls)<=set(es) and all(type(v) in (int,float) and 0<=v<100 for v in rolls.values()),'Rolls must be explicit in [0,100)')
  require(integer(budget,0,10000000),'Invalid budget');previous=m;n=len(m)
  hay='\n'.join(m[-depth:]);candidate=[];fresh=set();reasons={};tried=set();recursive_hay=''
  for uid,r in es.items():
   if r.get('disable'):reasons[uid]='disabled';tried.add(uid);continue
   if n<r.get('delay',0):reasons[uid]='delayed';tried.add(uid);continue
   if uid in state:
    sticky,cool=state[uid]
    if n<=sticky: candidate.append(uid);reasons[uid]='sticky';tried.add(uid);continue
    if n<=cool:reasons[uid]='cooldown';tried.add(uid);continue
  def activate_pass(h,recursive_pass):
   new=[]
   for uid,r in es.items():
    if uid in tried or (recursive_pass and r.get('excludeRecursion')):continue
    if not activated(r,h):continue
    tried.add(uid);p=r.get('probability',100) if r.get('useProbability',True) else 100
    if 0<p<100:require(uid in rolls,'Missing explicit probability roll for '+uid)
    if p==0 or (p<100 and rolls[uid]>=p):reasons[uid]='probability_failed';continue
    candidate.append(uid);fresh.add(uid);reasons[uid]='recursive' if recursive_pass else 'matched';new.append(uid)
   return new
  activate_pass(hay,False)
  capped=False
  if rec:
   for _ in range(limit):
    recursive_hay='\n'.join(es[u]['content'] for u in candidate if not es[u].get('preventRecursion'))
    if not activate_pass(hay+'\n'+recursive_hay,True):break
   else:capped=True
  # Equal priorities: numeric uid tie-break is a documented local choice, never claim native equality.
  selected=[];left=budget
  for uid in sorted(candidate,key=lambda u:(-es[u]['order'],int(u))):
   if costs[uid]>left:continue
   selected.append(uid);left-=costs[uid]
   if uid in fresh:
    r=es[uid];sticky=n+r.get('sticky',0);state[uid]=(sticky,sticky+r.get('cooldown',0))
  out.append({'message_count':n,'candidates':sorted(candidate,key=int),'selected':selected,'excluded_budget':[u for u in candidate if u not in selected],'reasons':reasons,'tokens_used':budget-left,'recursion_cap_reached':capped})
 return {'steps':out,'native_verified':False,'model':'local: sticky then cooldown, selected-only timers, recursion before budget, uid tie-break; explicit rolls; literal matching'}

def compare_lore(req):
 exact(req,{'before','after'});a,b=req['before'],req['after'];x,y=simulate(a),simulate(b)
 require(a['steps']==b['steps'],'Use identical history, rolls and budgets for comparison')
 ae,be=a['world']['entries'],b['world']['entries'];common=set(ae)&set(be)
 return {'added':sorted(set(be)-set(ae),key=int),'removed':sorted(set(ae)-set(be),key=int),'changed_content':sorted((u for u in common if ae[u]['content']!=be[u]['content']),key=int),'changed_controls':sorted((u for u in common if {k:v for k,v in ae[u].items() if k!='content'}!={k:v for k,v in be[u].items() if k!='content'}),key=int),'changed_steps':[i for i,(l,r) in enumerate(zip(x['steps'],y['steps'])) if l!=r],'before':x,'after':y,'native_verified':False}

def test_lore(req):
 exact(req,{'simulation','expected_selected'});r=simulate(req['simulation']);expected=req['expected_selected'];require(type(expected) is list and len(expected)==len(r['steps']) and all(type(x) is list and all(type(v) is str for v in x) for x in expected),'Expected one ordered list of IDs per step');actual=[s['selected'] for s in r['steps']];return {'passed':expected==actual,'actual':actual,'expected':expected,'native_verified':False}

def audit_card(card):
 c=validate_card(card);d=c['data'];ordinary=[d['first_mes']]+d['alternate_greetings'];group=d.get('group_only_greetings',[]);openings=ordinary+group;findings=[]
 if len({' '.join(x.casefold().split()) for x in openings})<len(openings):findings.append({'kind':'duplicate_opening','severity':'review'})
 for i,o in enumerate(openings):
  if re.search(r'\b(?:you|tu|vous)\s+(?:think|feel|decide|say|walk|penses|ressens|décides|dis|marchez)\b',o,re.I):findings.append({'kind':'possible_player_control','opening':i,'severity':'review'})
 return {'version':c['spec_version'],'ordinary_openings':len(ordinary),'group_openings':len(group),'field_characters':{k:len(v) for k,v in d.items() if type(v) is str},'findings':findings,'native_verified':False}

# Editorial DAG subset: retry judge/gate can retry only its immediate single non-main predecessor.
# Multi-input judge / boolean routing / nested retries require a separate native design review.
def audit_pipeline(p):
 bounded(p);exact(p,{'nodes','edges'});nodes=p['nodes'];edges=p['edges'];require(type(nodes) is list and 2<=len(nodes)<=128 and type(edges) is list and len(edges)<=512,'Local graph bound')
 by={};allowed={'prepare','main','rewrite','judge','gate','output'}
 for n in nodes:
  exact(n,{'id','kind'},{'max_output_tokens','max_attempts'});uid=n['id'];k=n['kind'];require(text(uid,True) and uid not in by and type(k) is str and k in allowed,'Invalid or duplicate node')
  if k=='output':require(set(n)=={'id','kind'},'Output has no model call')
  else:require(integer(n.get('max_output_tokens'),1,1000000),'Explicit bounded output token cap required')
  if k in ('judge','gate'):require(integer(n.get('max_attempts'),1,20),'Explicit retry limit required')
  else:require('max_attempts' not in n,'Retry limit belongs to judge/gate')
  by[uid]=n
 main=[u for u,n in by.items() if n['kind']=='main'];output=[u for u,n in by.items() if n['kind']=='output'];require(len(main)==len(output)==1,'Exactly one Main and Output required');main,output=main[0],output[0]
 incoming={u:set() for u in by};outgoing={u:set() for u in by}
 for e in edges:
  require(type(e) is list and len(e)==2 and all(type(u) is str and u in by for u in e),'Invalid edge');a,b=e;require(a!=b and b not in outgoing[a],'Duplicate or self edge');incoming[b].add(a);outgoing[a].add(b)
 require(not outgoing[output] and len(incoming[output])==1,'Output requires exactly one input and no outgoing edges');degree={u:len(v) for u,v in incoming.items()};q=deque(u for u in by if not degree[u]);order=[]
 while q:
  u=q.popleft();order.append(u)
  for v in sorted(outgoing[u]):
   degree[v]-=1
   if degree[v]==0:q.append(v)
 require(len(order)==len(by),'Explicit cycles are not supported')
 def reach(start,graph):
  seen={start};todo=[start]
  while todo:
   for v in graph[todo.pop()]-seen:seen.add(v);todo.append(v)
  return seen
 ancestors=reach(main,incoming);descendants=reach(main,outgoing);require(output in descendants and reach(output,incoming)==set(by),'Output must be reachable and every node contribute')
 require(set(by)==ancestors|descendants,'Bypass of Main not supported')
 attempts={u:1 for u in by if u!=output};retried=set()
 for u,n in by.items():
  k=n['kind']
  if k=='prepare':require(u in ancestors,'Prepare must precede Main')
  elif k in ('rewrite','judge','gate'):require(u in descendants and len(incoming[u])==1,'Only single-input post-main transformations supported')
  if k in ('judge','gate'):
   require(len(incoming[u])==1,'Multi-input judges need manual review');v=next(iter(incoming[u]));require(by[v]['kind']=='rewrite' and outgoing[v]=={u} and v not in retried,'Only a dedicated immediate Rewrite may be retried');retried.add(v);attempts[v]=attempts[u]=n['max_attempts']
 return {'max_calls':sum(attempts.values()),'max_output_tokens':sum(attempts[u]*by[u]['max_output_tokens'] for u in attempts),'attempts':attempts,'topological_order':order,'native_verified':False,'scope':'editorial DAG subset; excludes input tokens, nested calls, multi-input/boolean judge and native execution'}

def context_budget(req):
 fields={'capacity','preset','card','persona','lore','history','output','overhead'};exact(req,fields)
 require(all(integer(req[k],0,10000000) for k in fields) and req['capacity']>0,'Expected measured nonnegative token costs and positive capacity')
 fixed=sum(req[k] for k in fields-{'capacity','history'});left=max(0,req['capacity']-fixed)
 return {'fixed_tokens':fixed,'history_available':left,'history_overflow':max(0,req['history']-left),'fixed_overflow':max(0,fixed-req['capacity']),'total_requested':fixed+req['history'],'native_verified':False}

def audit_bundle(req):
 exact(req,{'card','world'},{'private_markers'});card=validate_card(req['card']);world=validate_world(req['world']);d=card['data'];ca=audit_card(card);wa=audit_world(world);findings=ca['findings']+wa['findings']
 core=' '.join(' '.join(d[k].casefold().split()) for k in ('description','personality','scenario','system_prompt','post_history_instructions'))
 for uid,r in world['entries'].items():
  normalized=' '.join(r['content'].casefold().split())
  if len(normalized)>=20 and normalized in core:findings.append(finding('core_lore_duplicate',[uid]))
 markers=req.get('private_markers',[]);require(type(markers) is list and all(text(x,True) for x in markers),'Expected explicit private marker strings')
 # Sharing an entire card exposes every field, not just public description; report fields, not private text.
 for k in sorted(d):
  if type(d[k]) not in (str,list):continue
  value=d.get(k,'');hay='\n'.join(value) if type(value) is list else value
  if any(m.casefold() in hay.casefold() for m in markers):findings.append({'kind':'private_marker_in_shareable_field','field':k,'severity':'review'})
 for uid,r in world['entries'].items():
  if any(m.casefold() in (r['content']+'\n'+r.get('comment','')).casefold() for m in markers):findings.append(finding('private_marker_in_lore',[uid]))
 return {'card':ca,'world':wa,'findings':findings,'native_verified':False,'review_required':['canon, player agency, scope, prompt placement, consent and publication; opaque scripts not executed']}


def compare_card(req):
 exact(req,{'before','after'});a,b=validate_card(req['before']),validate_card(req['after']);x,y=a['data'],b['data']
 return {'before_version':a['spec_version'],'after_version':b['spec_version'],'changed_fields':sorted(k for k in set(x)|set(y) if k not in x or k not in y or x[k]!=y[k]),'before_sha256':digest(a),'after_sha256':digest(b),'native_verified':False}
