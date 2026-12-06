"""Local analysis and literal activation model; native validation shared with Bridge."""
from collections import defaultdict
import re
from risu_contract import *
from native import validate

def prepare(req):
 bounded(req)
 require(isinstance(req,dict) and set(req)=={'character','chat','modules','messages','scan_depth','token_budget','recursive','full_word','costs'},'Invalid simulation request fields')
 require(integer(req['scan_depth'],1,1000) and integer(req['token_budget'],0,10000000),'Invalid scan depth or budget')
 require(type(req['recursive']) is bool and type(req['full_word']) is bool,'Expected boolean settings')
 messages=req['messages'];require(isinstance(messages,list) and len(messages)<=10000 and all(isinstance(m,str) for m in messages),'Expected bounded text messages')
 modules=req['modules'];require(isinstance(modules,list) and len(modules)<=128,'Expected enabled module list in database order')
 entries=[]
 for source in ('character','chat'):
  entries.extend((source,e) for e in build_lore(req[source])['data'])
 seen=set()
 for m in modules:
  report=audit_module(m);require(report['ready_for_literal_simulation'],'Module includes unsupported features: '+str(report['review_fields']))
  require(m['id'] not in seen,'Duplicate module identity; resolve enabled modules before simulation');seen.add(m['id'])
  require(m.get('type')=='risuModule','Expected native JSON module')
  entries.extend(('module:'+m['id'],e) for e in build_lore({'type':'risu','ver':1,'data':m.get('lorebook',[])})['data'])
 names=[e['comment'] for _,e in entries];require(len(entries)<=MAX_ENTRIES and len(set(names))==len(names),'Local entry limit or ambiguous entry labels; use unique comments')
 costs=req['costs'];require(isinstance(costs,dict) and set(costs)==set(names) and all(integer(v,0,10000000) for v in costs.values()),'Provide measured token costs for every entry')
 return entries

def simulate(req):
 entries=prepare(req);full=req['full_word'];costs=req['costs'];depth=req['scan_depth']
 def clean(text):return norm(re.sub(r'\{\{(?:\/\/|comment:)(.+?)\}\}','',text.lower()),full)
 # Reject unresolved message macros except documented comment patterns (no expansion).
 history=req['messages'][-depth:]
 require(all(literal(re.sub(r'\{\{(?:\/\/|comment:)(.+?)\}\}','',m,flags=re.I)) for m in history),'Unresolved message macro')
 scanned=[('message:'+str(i+len(req['messages'])-len(history)),clean(m)) for i,m in enumerate(history)]
 active=[];seen=set();trace={};work=0
 def matches(terms):
  nonlocal work
  for source,m in scanned:
   for k in terms:
    work+=1
    require(work<=2000000,'Local matching work limit; reduce scan or split books')
    if norm(k,True) in m.split(' ') if full else norm(k) in m:return [(source,k)]
  return []
 for iteration in range(len(entries)+1):
  new=False
  for source,e in entries:
   name=e['comment']
   if name in seen:continue
   primary=matches(keys(e['key']));secondary=matches(keys(e['secondkey']))
   if e['alwaysActive'] or (primary and (not e['selective'] or secondary)):
    seen.add(name);active.append(e);new=True
    trace[name]={'source':source,'pass':iteration+1,'primary':primary,'secondary':secondary,'permanent':e['alwaysActive']}
    if req['recursive']:scanned.append(('lore:'+name,clean(e['content'])))
  if not new or not req['recursive']:break
 ranked=sorted(active,key=lambda e:-e['insertorder']);selected=[];excluded=[];used=0
 for e in ranked:
  name=e['comment'];c=costs[name]
  if used+c<=req['token_budget']:selected.append(name);used+=c
  else:excluded.append(name)
 return {'native_verified':False,'profile':'literal-source-model','candidates':[e['comment'] for e in active],'injected':list(reversed(selected)),'excluded':excluded,'used_tokens':used,'trace':trace,'assumptions':['Source snapshot, not live runtime; locale-sensitive lowercasing approximated by Python lower.','Token costs supplied externally; no CBS or decorators.','Equal insertion orders follow stable activation order before final reversal.']}

def audit_bundle(req):
 entries=prepare(req);groups=defaultdict(set);contents=defaultdict(list);findings=[]
 for _,e in entries:
  n=e['comment'];contents[e['content'].strip()].append(n)
  for k in keys(e['key'])+keys(e['secondkey']):
   groups[norm(k,req['full_word'])].add(n)
   if len(k)<3:findings.append({'code':'short-key','entries':[n],'key':k})
 for k,names in groups.items():
  if len(names)>1:findings.append({'code':'shared-key','entries':sorted(names),'key':k})
 for names in contents.values():
  if len(names)>1:findings.append({'code':'duplicate-content','entries':names})
 r=simulate(req)
 if r['excluded']:findings.append({'code':'budget-exclusion','entries':r['excluded']})
 return {'native_verified':False,'findings':findings,'simulation':r,'review_required':['Canon and relevance of shared keys','Character agency and semantic contradictions','Script permissions and native activation tests']}

def compare(before,after):
 a={e['comment']:e for _,e in prepare(before)};b={e['comment']:e for _,e in prepare(after)};x=simulate(before);y=simulate(after)
 common=a.keys()&b.keys()
 return {'native_verified':False,'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'content_changed':sorted(k for k in common if a[k]['content']!=b[k]['content']),'entry_changed':sorted(k for k in common if a[k]!=b[k]),'injection_added':sorted(set(y['injected'])-set(x['injected'])),'injection_removed':sorted(set(x['injected'])-set(y['injected'])),'injection_order_changed':x['injected']!=y['injected'],'before':x,'after':y}

def audit_character(card):
 bounded(card);d=validate(card)['data'];findings=[]
 starts=[d['first_mes']]+d['alternate_greetings'];seen={}
 for i,t in enumerate(starts):
  n=' '.join(t.lower().split())
  if n in seen:findings.append({'code':'duplicate-opening','indices':[seen[n],i]})
  else:seen[n]=i
  if re.search(r'(?i)\{\{user\}\}\s+(?:said|says|thought|thinks|decided|decides|felt|feels|répond|pense|décide|ressent)\b',t):findings.append({'code':'possible-agency-violation','index':i,'heuristic':True})
 for x in ('description','personality','scenario','system_prompt','post_history_instructions'):
  for y in ('description','personality','scenario','system_prompt','post_history_instructions'):
   if x<y and d[x].strip() and d[x].strip()==d[y].strip():findings.append({'code':'duplicate-fixed-field','fields':[x,y]})
 return {'native_verified':False,'findings':findings,'review_required':['Canon, characterization and agency','Prompt placement and macro binding','Private notes, permissions and publication'],'scope':'V2 text-only audit; findings require editorial review'}

def test_cases(request):
 bounded(request);require(isinstance(request,dict) and set(request)=={'cases'} and isinstance(request['cases'],list) and 0<len(request['cases'])<=64,'Expected 1–64 cases')
 results=[];seen=set()
 for c in request['cases']:
  require(isinstance(c,dict) and set(c)=={'name','request','expected_injected'} and isinstance(c['name'],str) and c['name'].strip() and c['name'] not in seen,'Invalid or duplicate case name')
  seen.add(c['name']);expected=c['expected_injected'];require(isinstance(expected,list) and all(isinstance(x,str) for x in expected),'Expected ordered name list')
  actual=simulate(c['request'])['injected'];results.append({'name':c['name'],'passed':actual==expected,'expected':expected,'actual':actual})
 return {'native_verified':False,'passed':all(r['passed'] for r in results),'cases':results}
