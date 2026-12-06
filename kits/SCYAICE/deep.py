"""Offline editorial model, not ScyllaChat's runtime. Never runs supplied scripts or calls models."""
import re, hashlib, json
from collections import defaultdict, deque
from copy import deepcopy
from scylla_contract import validate_world,validate_card,create_card,require,exact,integer,text,bounded,keys,MAX_ENTRIES

def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def finding(kind,ids):return {'kind':kind,'entries':ids,'severity':'review'}

def body_volume(values):
 rows=list(values)
 return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows)}

def world_inventory(es):
 return {'stored':body_volume(r['content'] for r in es.values()),
         'disabled':body_volume(r['content'] for r in es.values() if r.get('disable')),
         'enabled_constant':body_volume(r['content'] for r in es.values() if not r.get('disable') and r.get('constant')),
         'enabled_conditional':body_volume(r['content'] for r in es.values() if not r.get('disable') and not r.get('constant'))}

def validate_embedded_book(book):
 """Conservative new CCv2 Character Book authoring subset; not foreign conversion."""
 bounded(book);exact(book,{'extensions','entries'},{'name','description','scan_depth','token_budget','recursive_scanning'})
 require(book['extensions']=={},'Opaque book extensions require separate source review')
 require(all(text(book[k]) for k in ('name','description') if k in book),'Expected book text')
 require(all(integer(book[k]) for k in ('scan_depth','token_budget') if k in book),'Expected nonnegative integer settings')
 require('recursive_scanning' not in book or type(book['recursive_scanning']) is bool,'Expected recursion boolean')
 rows=book['entries'];require(type(rows) is list and 1<=len(rows)<=MAX_ENTRIES,'Expected 1–512 entries (local bound)')
 ids=set()
 for r in rows:
  exact(r,{'keys','content','enabled','insertion_order','extensions'},{'id','name','comment','case_sensitive','priority','constant','selective','secondary_keys','position','use_regex'})
  require(r['extensions']=={},'Opaque entry controls require separate source review')
  require(type(r['enabled']) is bool and integer(r['insertion_order']),'Expected boolean enabled and integer insertion_order')
  require(text(r['content'],True) and not any(l.lstrip().startswith('@@') for l in r['content'].splitlines()),'Expected literal entry body without decorators')
  require(keys(r['keys']) and keys(r.get('secondary_keys',[])),'Expected unique literal keys')
  require(all(type(r[k]) is bool for k in ('case_sensitive','constant','selective','use_regex') if k in r),'Expected explicit boolean entry controls')
  require(not r.get('use_regex',False),'Regex requires separate review')
  require(r.get('selective',False)==bool(r.get('secondary_keys',[])),'Secondary keys and selective must agree')
  require(r.get('constant',False) or not r['enabled'] or bool(r['keys']),'Enabled conditional entry requires primary keys')
  require('position' not in r or r['position'] in ('before_char','after_char'),'Expected V2 before_char/after_char')
  require('priority' not in r or integer(r['priority']),'Expected nonnegative priority')
  require(all(text(r[k]) for k in ('name','comment') if k in r),'Expected text metadata')
  if 'id' in r:
   require(integer(r['id']) and r['id'] not in ids,'Expected unique numeric entry id')
   ids.add(r['id'])
 return deepcopy(book)

def validate_editor_card(card):
 """SCYAICE-local embedded V2 route; keep the shared text-only contract unchanged."""
 bounded(card)
 if type(card) is not dict or type(card.get('data')) is not dict or 'character_book' not in card['data']:
  return validate_card(card)
 c=deepcopy(card);require(c.get('spec')=='chara_card_v2','Embedded authoring profile is V2 only')
 book=validate_embedded_book(c['data'].pop('character_book'))
 c=validate_card(c);c['data']['character_book']=book
 return c

def build_embedded_card(req):
 exact(req,{'fields','character_book'})
 card=create_card(req['fields'],version='v2')
 card['data']['character_book']=validate_embedded_book(req['character_book'])
 return validate_editor_card(card)

def embedded_inventory(book):
 rows=book['entries']
 return {'stored':body_volume(r['content'] for r in rows),
         'disabled':body_volume(r['content'] for r in rows if not r['enabled']),
         'enabled_constant':body_volume(r['content'] for r in rows if r['enabled'] and r.get('constant')),
         'enabled_conditional':body_volume(r['content'] for r in rows if r['enabled'] and not r.get('constant')),
         'scope':'Character Book is documented to bind on import; actual attachment unverified'}

def audit_world(world):
 es=validate_world(world)['entries'];keys=defaultdict(list);contents=defaultdict(list);normalized=defaultdict(list);findings=[]
 for uid,r in es.items():
  if r.get('disable'):continue
  for k in r['key']:
   keys[k.casefold()].append(uid)
   if len(k)<3:findings.append(finding('short_key',[uid]))
  contents[r['content']].append(uid)
  normalized[' '.join(r['content'].casefold().split())].append(uid)
  if r.get('constant') and (r.get('delay') or r.get('cooldown') or r.get('probability',100)<100):findings.append(finding('constant_with_controls',[uid]))
 for label,groups in [('shared_key',keys),('duplicate_content',contents)]:
  findings.extend(finding(label,ids) for ids in groups.values() if len(ids)>1)
 findings.extend(finding('normalized_content_match',ids) for ids in normalized.values() if len({es[u]['content'] for u in ids})>1)
 orders=defaultdict(list)
 for uid,r in es.items():
  if not r.get('disable'):orders[r['order']].append(uid)
 findings.extend(finding('equal_order_budget_tie',ids) for ids in orders.values() if len(ids)>1)
 return {'entries':len(es),'enabled':sum(not r.get('disable') for r in es.values()),'context_inventory':world_inventory(es),'findings':findings,'native_verified':False}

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
  selected_set=set(selected);candidate_set=set(candidate)
  def volume(ids):return body_volume(es[u]['content'] for u in ids)
  cv={'selected':volume(selected),'candidates':volume(candidate),'excluded_budget':volume(u for u in candidate if u not in selected_set),'disabled':volume(u for u in es if es[u].get('disable')),'enabled_not_candidate':volume(u for u in es if not es[u].get('disable') and u not in candidate_set)}
  out.append({'context_volume':cv,'message_count':n,'candidates':sorted(candidate,key=int),'selected':selected,'excluded_budget':[u for u in candidate if u not in selected],'reasons':reasons,'tokens_used':budget-left,'recursion_cap_reached':capped})
 return {'steps':out,'context_inventory':world_inventory(es),'native_verified':False,'model':'local: sticky then cooldown, selected-only timers, recursion before budget, uid tie-break; explicit rolls; literal matching'}

def compare_lore(req):
 exact(req,{'before','after'});a,b=req['before'],req['after'];x,y=simulate(a),simulate(b)
 require(a['steps']==b['steps'],'Use identical history, rolls and budgets for comparison')
 ae,be=a['world']['entries'],b['world']['entries'];common=set(ae)&set(be)
 return {'added':sorted(set(be)-set(ae),key=int),'removed':sorted(set(ae)-set(be),key=int),'changed_content':sorted((u for u in common if ae[u]['content']!=be[u]['content']),key=int),'changed_controls':sorted((u for u in common if {k:v for k,v in ae[u].items() if k!='content'}!={k:v for k,v in be[u].items() if k!='content'}),key=int),'changed_steps':[i for i,(l,r) in enumerate(zip(x['steps'],y['steps'])) if l!=r],'before':x,'after':y,'native_verified':False}

def test_lore(req):
 exact(req,{'simulation','expected_selected'});r=simulate(req['simulation']);expected=req['expected_selected'];require(type(expected) is list and len(expected)==len(r['steps']) and all(type(x) is list and all(type(v) is str for v in x) for x in expected),'Expected one ordered list of IDs per step');actual=[s['selected'] for s in r['steps']];return {'passed':expected==actual,'actual':actual,'expected':expected,'native_verified':False}

def audit_card(card):
 c=validate_editor_card(card);d=c['data'];ordinary=[d['first_mes']]+d['alternate_greetings'];group=d.get('group_only_greetings',[]);openings=ordinary+group;findings=[]
 if len(set(openings))<len(openings):findings.append({'kind':'duplicate_opening','severity':'review'})
 if len({' '.join(x.casefold().split()) for x in openings})<len(set(openings)):findings.append({'kind':'normalized_opening_match','severity':'review'})
 for i,o in enumerate(openings):
  if re.search(r'\b(?:you|tu|vous)\s+(?:think|feel|decide|say|walk|penses|ressens|décides|dis|marchez)\b',o,re.I):findings.append({'kind':'possible_player_control','opening':i,'severity':'review'})
 mode='preset_default' if not d['system_prompt'].strip() else 'wraps_original' if '{{original}}' in d['system_prompt'] else 'replaces_preset_review'
 return {'system_prompt_mode':mode,'embedded_book':embedded_inventory(d['character_book']) if 'character_book' in d else None,'version':c['spec_version'],'ordinary_openings':len(ordinary),'group_openings':len(group),'field_characters':{k:len(v) for k,v in d.items() if type(v) is str},'findings':findings,'native_verified':False}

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
 exact(req,{'card'},{'world','private_markers'});card=validate_editor_card(req['card']);d=card['data']
 embedded=d.get('character_book')
 require('world' in req or embedded is not None,'Expected separate World Info or embedded Character Book')
 world=validate_world(req['world']) if 'world' in req else None
 ca=audit_card(card);wa=audit_world(world) if world is not None else None
 findings=ca['findings']+(wa['findings'] if wa is not None else [])
 fields=('description','personality','scenario','system_prompt','post_history_instructions')
 core=' '.join(' '.join(d[k].casefold().split()) for k in fields)
 es=world['entries'] if world is not None else {}
 for uid,r in es.items():
  if r.get('disable'):continue
  normalized=' '.join(r['content'].casefold().split())
  if len(normalized)>=20 and normalized in core:
   findings.append(finding('core_lore_duplicate' if any(r['content'] in d[k] for k in fields) else 'core_lore_normalized_match',[uid]))
 if embedded is not None:
  by_body=defaultdict(list)
  for uid,r in es.items():
   if not r.get('disable'):by_body[r['content']].append(uid)
  shared=defaultdict(list)
  for i,r in enumerate(embedded['entries']):
   if not r['enabled']:continue
   if r['content'] in by_body:shared[r['content']].append(i)
  for body,ids in shared.items():
   findings.append({'kind':'cross_resource_body_match','embedded_positions':ids,'world_entries':by_body[body],'severity':'review','scope':'Separate resources; coactivation not established'})
 markers=req.get('private_markers',[]);require(type(markers) is list and all(text(x,True) for x in markers),'Expected explicit private marker strings')
 def has(value):
  if isinstance(value,str):return any(m.casefold() in value.casefold() for m in markers)
  if isinstance(value,list):return any(has(v) for v in value)
  if isinstance(value,dict):return any(has(v) for v in value.values())
  return False
 # Disabled entries still travel when the complete file is shared.
 for k in sorted(d):
  if k!='character_book' and has(d[k]):findings.append({'kind':'private_marker_in_shareable_field','field':k,'severity':'review'})
 for uid,r in es.items():
  if has(r):findings.append(finding('private_marker_in_lore',[uid]))
 if embedded is not None:
  if has({k:v for k,v in embedded.items() if k!='entries'}):findings.append({'kind':'private_marker_in_embedded_book_metadata','severity':'review'})
  for i,r in enumerate(embedded['entries']):
   if has(r):findings.append({'kind':'private_marker_in_embedded_lore','position':i,'severity':'review'})
 return {'card':ca,'world':wa,'findings':findings,'native_verified':False,'review_required':['canon, player agency, scope, prompt placement, consent and publication; opaque scripts not executed','Review actual embedded character binding, global and per-chat books; no duplicate runtime injection inferred','Review preset system prompt and {{original}} wrapping before changing card instructions']}


def compare_card(req):
 exact(req,{'before','after'});a,b=validate_editor_card(req['before']),validate_editor_card(req['after']);x,y=a['data'],b['data']
 return {'before_version':a['spec_version'],'after_version':b['spec_version'],'changed_fields':sorted(k for k in set(x)|set(y) if k not in x or k not in y or x[k]!=y[k]),'before_sha256':digest(a),'after_sha256':digest(b),'native_verified':False}
