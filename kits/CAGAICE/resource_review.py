"""Local integration review: not a reconstruction of the native prompt engine."""
from collections import Counter,defaultdict
import re
from agent_contract import validate_card,validate_book,exact,text,strings,size_check

def issue(code,location,message,blocking=False):return {'code':code,'location':location,'message':message,'severity':'blocker' if blocking else 'review','confidence':'mechanical' if blocking else 'candidate'}
def audit_card(card):
 c=validate_card(card);d=c['data'];find=[];seen=set()
 for i,g in enumerate([d['first_mes'],*d['alternate_greetings']]):
  norm=' '.join(g.split())
  if norm in seen:find.append(issue('DUPLICATE_GREETING',str(i),'Identical normalized opening; check whether intentional.'))
  seen.add(norm)
  if re.search(r'(?im)\b(?:you|\{\{user\}\})\s+(?:decide|think|feel|say|remember|realize|walk|answer|nod)\b',g):find.append(issue('AGENCY_CANDIDATE',str(i),'Possible player-controlled action or thought; inspect in context.'))
 texts={k:len(v) for k,v in d.items() if type(v) is str}
 return {'ready':True,'native_verified':False,'findings':find,'characters':texts,'opening_count':1+len(d['alternate_greetings']),'unique_openings':len(seen),'scope':'mechanical review; agency heuristic only; no semantic score'}
def _validate_bundle(b):
 size_check(b);exact(b,{'schema','cards','lorebooks','personas','memories','launchers','global_lorebooks'})
 if b['schema']!='cagaice.resource-set/v1':raise ValueError('Unknown local resource schema')
 for k,validator in [('cards',validate_card),('lorebooks',validate_book)]:
  if type(b[k]) is not dict:raise ValueError('Expected resource map')
  for id,obj in b[k].items():text(id,True);validator(obj)
 if type(b['personas']) is not dict:raise ValueError('Expected persona map')
 for id,p in b['personas'].items():
  text(id,True);exact(p,{'name','description'});text(p['name'],True);text(p['description'])
 for k in ('memories','global_lorebooks'):strings(b[k])
 if type(b['launchers']) is not list or not b['launchers']:raise ValueError('Expected launchers')
 ids=set()
 for l in b['launchers']:
  exact(l,{'id','name','character','greeting','persona','lorebooks','memories','app_tools','mcp_servers'})
  for k in ('id','name','character'):text(l[k],True)
  if l['id'] in ids:raise ValueError('Duplicate launcher ID')
  ids.add(l['id'])
  if l['persona'] is not None:text(l['persona'],True)
  if type(l['greeting']) is not int or l['greeting']<0:raise ValueError('Expected zero-based greeting index')
  for k in ('lorebooks','memories','app_tools','mcp_servers'):strings(l[k])
 return b
def entries_for(b,l):
 c=b['cards'][l['character']]['data'];out={}
 for e in c.get('character_book',{}).get('entries',[]):out[f"card:{l['character']}:{e['id']}"]=e
 for bid in dict.fromkeys(b['global_lorebooks']+l['lorebooks']):
  for e in b['lorebooks'][bid]['entries']:out[f"book:{bid}:{e['id']}"]=e
 return out
def audit_bundle(b):
 _validate_bundle(b);find=[];mem=defaultdict(list);contexts={}
 def add(code,loc,msg,blocking=False):find.append(issue(code,loc,msg,blocking))
 for bid in b['global_lorebooks']:
  if bid not in b['lorebooks']:add('MISSING_BOOK','global:'+bid,'Unknown global lorebook',True)
 for l in b['launchers']:
  loc=l['id'];c=b['cards'].get(l['character']);bad=False
  if c is None:add('MISSING_CARD',loc,'Unknown character',True);bad=True
  elif l['greeting']>len(c['data']['alternate_greetings']):add('GREETING_RANGE',loc,'Greeting index outside the card',True)
  if l['persona'] is not None and l['persona'] not in b['personas']:add('MISSING_PERSONA',loc,'Unknown persona',True)
  for bid in set(l['lorebooks']+b['global_lorebooks']):
   if bid not in b['lorebooks']:add('MISSING_BOOK',loc+':'+bid,'Unknown lorebook',True);bad=True
  for m in set(l['memories']):
   if m not in b['memories']:add('MISSING_MEMORY',loc+':'+m,'Unknown memory label',True)
   else:mem[m].append(loc)
  if l['app_tools']:add('APP_TOOL_ACCESS',loc,'Review access to private library and mutation permissions.')
  if l['mcp_servers']:add('MCP_ACCESS',loc,'Review external data transfer and per-launcher permission.')
  if bad:continue
  es=entries_for(b,l);norm=defaultdict(list);triggers=defaultdict(list)
  for key,e in es.items():
   norm[' '.join(e['content'].split())].append(key)
   for k in e['keys']:triggers[k.casefold()].append(key)
  for vals in norm.values():
   if len(vals)>1:add('DUPLICATE_INJECTION',loc,', '.join(vals)+' repeat normalized lore text.')
  for vals in triggers.values():
   if len(vals)>1:add('SHARED_TRIGGER',loc,', '.join(vals)+' can be retrieved together; may be intentional.')
  core=sum(len(c['data'][k]) for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))
  constant=sum(len(e['content']) for e in es.values() if e['constant']);total=sum(len(e['content']) for e in es.values())
  contexts[loc]={'core_chars':core,'constant_lore_chars':constant,'all_lore_chars_upper_bound':total,'persona_chars':len(b['personas'].get(l['persona'],{}).get('description','')),'memory_tokens':'unknown','native_prompt_overhead':'unknown'}
 for m,ls in mem.items():
  if len(ls)>1:add('SHARED_MEMORY',m,'Shared memory across '+', '.join(ls)+'; verify intended continuity.')
 return {'ready':not any(f['severity']=='blocker' for f in find),'findings':find,'context_inventory':contexts,'native_verified':False,'scope':'local resource links and text inventory; not native context budget'}
def simulate_case(b,case):
 r=audit_bundle(b)
 if not r['ready']:raise ValueError('Fix blocking resource references before simulation')
 exact(case,{'launcher','messages','window','expected'});strings(case['messages']);strings(case['expected'])
 if type(case['window']) is not int or not 1<=case['window']<=100:raise ValueError('Local test window 1–100 messages')
 ls=[l for l in b['launchers'] if l['id']==case['launcher']]
 if not ls:raise ValueError('Unknown launcher')
 es=entries_for(b,ls[0]);expected=set(case['expected'])
 if len(expected)!=len(case['expected']) or expected-set(es):raise ValueError('Unknown or repeated expected entry reference')
 messages=[m.casefold() for m in case['messages'][-case['window']:]]
 active={k for k,e in es.items() if e['constant'] or any(t.casefold() in msg for t in e['keys'] for msg in messages)}
 return {'pass':active==expected,'active':sorted(active),'missing':sorted(expected-active),'unexpected':sorted(active-expected),'active_lore_chars':sum(len(es[k]['content']) for k in active),'native_verified':False,'model':'synthetic case-insensitive substring in chosen message window; native matching/depth unknown'}


def launcher_plan(b,launcher_id):
 r=audit_bundle(b)
 if not r['ready']:raise ValueError('Resolve blocking resource references first')
 l=next((x for x in b['launchers'] if x['id']==launcher_id),None)
 if l is None:raise ValueError('Unknown launcher')
 d=b['cards'][l['character']]['data'];p=b['personas'].get(l['persona'])
 return {'format':'manual_editor_worksheet','name':l['name'],'character':{'local_id':l['character'],'name':d['name']},'greeting':{'index':l['greeting'],'text':[d['first_mes'],*d['alternate_greetings']][l['greeting']]},'persona':p,'embedded_book':d.get('character_book',{}).get('name'),'global_books':[{'local_id':i,'name':b['lorebooks'][i].get('name',i)} for i in dict.fromkeys(b['global_lorebooks'])],'launcher_books':[{'local_id':i,'name':b['lorebooks'][i].get('name',i)} for i in dict.fromkeys(l['lorebooks'])],'memory_labels':l['memories'],'app_tools':l['app_tools'],'mcp_servers':l['mcp_servers'],'review_findings':r['findings'],'native_verified':False,'instructions':['Import and verify card and standalone lorebooks; create or select persona.','Create Launcher, select character and exact greeting. Attach only intended memories and books. Review global book settings separately.','Leave tools off unless explicitly required; verify external services and permission scope. Review model, prompt, theme and voice in editor.','Start a new chat for positive and negative trigger checks; verify actual context before reuse.']}
