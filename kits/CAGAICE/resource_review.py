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
def book_bindings(b,l,chat_books=()):
 bindings={}
 for scope,ids in [('global',b['global_lorebooks']),('launcher',l['lorebooks']),('chat',chat_books)]:
  for bid in ids:bindings.setdefault(bid,[]).append(scope)
 return bindings

def entries_for(b,l,chat_books=()):
 c=b['cards'][l['character']]['data'];out={}
 for e in c.get('character_book',{}).get('entries',[]):out[f"card:{l['character']}:{e['id']}"]=e
 for bid in book_bindings(b,l,chat_books):
  for e in b['lorebooks'][bid]['entries']:out[f"book:{bid}:{e['id']}"]=e
 return out

def body_volume(entries):
 result={'entries':0,'body_chars':0,'body_utf8_bytes':0}
 for e in entries:
  body=e['content'];result['entries']+=1;result['body_chars']+=len(body);result['body_utf8_bytes']+=len(body.encode('utf-8'))
 return result

def context_inventory(b,l,chat_books=None,active=None):
 d=b['cards'][l['character']]['data'];es=entries_for(b,l,chat_books or [])
 fixed=[d[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example')]
 persona=b['personas'].get(l['persona'],{}).get('description','')
 opening=[d['first_mes'],*d['alternate_greetings']][l['greeting']]
 volume={'stored':body_volume(es.values()),'constant':body_volume(e for e in es.values() if e['constant']),'conditional':body_volume(e for e in es.values() if not e['constant'])}
 if active is not None:
  volume['active']=body_volume(e for k,e in es.items() if k in active)
  volume['inactive']=body_volume(e for k,e in es.items() if k not in active)
 return {'core_chars':sum(map(len,fixed)),'core_utf8_bytes':sum(len(s.encode('utf-8')) for s in fixed),'constant_lore_chars':volume['constant']['body_chars'],'all_lore_chars_upper_bound':volume['stored']['body_chars'],'persona_chars':len(persona),'persona_utf8_bytes':len(persona.encode('utf-8')),'opening_chars':len(opening),'opening_utf8_bytes':len(opening.encode('utf-8')),'greeting_index':l['greeting'],'book_bindings':book_bindings(b,l,chat_books or []),'chat_scope':'unknown' if chat_books is None else 'supplied','lore_volume':volume,'memory_tokens':'unknown','native_prompt_overhead':'unknown','scope_note':'Source body inventory, not assembled prompt. Book IDs counted once locally; actual duplicate handling, retrieval, dynamic memory, history and response reserve require separate evidence.'}

def lore_findings(b,l,chat_books=()):
 loc=l['id'];es=entries_for(b,l,chat_books);find=[]
 def add(code,msg):find.append(issue(code,loc,msg))
 for bid,scopes in book_bindings(b,l,chat_books).items():
  if len(scopes)>1:add('REPEATED_BOOK_BINDING',bid+' is bound through '+', '.join(scopes)+'; counted once locally, verify native behavior.')
 exact_bodies=defaultdict(list);normalized=defaultdict(list);triggers=defaultdict(list)
 for key,e in es.items():
  body=e['content'];exact_bodies[body].append(key);normalized[' '.join(body.split())].append((key,body))
  for k in e['keys']:triggers[k.casefold()].append(key)
 for vals in exact_bodies.values():
  if len(vals)>1:add('DUPLICATE_INJECTION',', '.join(vals)+' repeat exact source lore text; coactivation and safe deduplication are unverified.')
 for vals in normalized.values():
  if len({body for _,body in vals})>1:add('NORMALIZED_LORE_MATCH',', '.join(key for key,_ in vals)+' match after whitespace normalization; review distinct original text.')
 for vals in triggers.values():
  if len(vals)>1:add('SHARED_TRIGGER',', '.join(vals)+' share a trigger; simultaneous retrieval is unverified and overlap may be intentional.')
 return find
def audit_bundle(b):
 _validate_bundle(b);find=[];mem=defaultdict(list);contexts={}
 def add(code,loc,msg,blocking=False):find.append(issue(code,loc,msg,blocking))
 for bid in b['global_lorebooks']:
  if bid not in b['lorebooks']:add('MISSING_BOOK','global:'+bid,'Unknown global lorebook',True)
 for l in b['launchers']:
  loc=l['id'];c=b['cards'].get(l['character']);bad=False
  if c is None:add('MISSING_CARD',loc,'Unknown character',True);bad=True
  elif l['greeting']>len(c['data']['alternate_greetings']):add('GREETING_RANGE',loc,'Greeting index outside the card',True);bad=True
  if l['persona'] is not None and l['persona'] not in b['personas']:add('MISSING_PERSONA',loc,'Unknown persona',True);bad=True
  for bid in set(l['lorebooks']+b['global_lorebooks']):
   if bid not in b['lorebooks']:add('MISSING_BOOK',loc+':'+bid,'Unknown lorebook',True);bad=True
  for m in set(l['memories']):
   if m not in b['memories']:add('MISSING_MEMORY',loc+':'+m,'Unknown memory label',True);bad=True
   else:mem[m].append(loc)
  if l['app_tools']:add('APP_TOOL_ACCESS',loc,'Review access to private library and mutation permissions.')
  if l['mcp_servers']:add('MCP_ACCESS',loc,'Review external data transfer and per-launcher permission.')
  if bad:continue
  find.extend(lore_findings(b,l))
  contexts[loc]=context_inventory(b,l)
 for m,ls in mem.items():
  if len(ls)>1:add('SHARED_MEMORY',m,'Shared memory across '+', '.join(ls)+'; verify intended continuity.')
 return {'ready':not any(f['severity']=='blocker' for f in find),'findings':find,'context_inventory':contexts,'native_verified':False,'scope':'local resource links and text inventory; not native context budget'}
def simulate_case(b,case):
 r=audit_bundle(b)
 if not r['ready']:raise ValueError('Fix blocking resource references before simulation')
 size_check(case);exact(case,{'launcher','messages','window','expected'},{'chat_lorebooks'});strings(case['messages']);strings(case['expected'])
 chat_books=case.get('chat_lorebooks')
 if 'chat_lorebooks' in case:
  strings(chat_books)
  if any(bid not in b['lorebooks'] for bid in chat_books):raise ValueError('Unknown chat lorebook')
 if type(case['window']) is not int or not 1<=case['window']<=100:raise ValueError('Local test window 1–100 messages')
 ls=[l for l in b['launchers'] if l['id']==case['launcher']]
 if not ls:raise ValueError('Unknown launcher')
 es=entries_for(b,ls[0],chat_books or []);expected=set(case['expected'])
 if len(expected)!=len(case['expected']) or expected-set(es):raise ValueError('Unknown or repeated expected entry reference')
 messages=[m.casefold() for m in case['messages'][-case['window']:]]
 active={k for k,e in es.items() if e['constant'] or any(t.casefold() in msg for t in e['keys'] for msg in messages)}
 return {'context_inventory':context_inventory(b,ls[0],chat_books,active),'lore_findings':lore_findings(b,ls[0],chat_books or []),'pass':active==expected,'active':sorted(active),'missing':sorted(expected-active),'unexpected':sorted(active-expected),'active_lore_chars':sum(len(es[k]['content']) for k in active),'native_verified':False,'model':'synthetic case-insensitive substring in chosen message window; native matching/depth unknown'}


def launcher_plan(b,launcher_id):
 r=audit_bundle(b)
 if not r['ready']:raise ValueError('Resolve blocking resource references first')
 l=next((x for x in b['launchers'] if x['id']==launcher_id),None)
 if l is None:raise ValueError('Unknown launcher')
 d=b['cards'][l['character']]['data'];p=b['personas'].get(l['persona'])
 return {'format':'manual_editor_worksheet','name':l['name'],'character':{'local_id':l['character'],'name':d['name']},'greeting':{'index':l['greeting'],'text':[d['first_mes'],*d['alternate_greetings']][l['greeting']]},'persona':p,'embedded_book':d.get('character_book',{}).get('name'),'global_books':[{'local_id':i,'name':b['lorebooks'][i].get('name',i)} for i in dict.fromkeys(b['global_lorebooks'])],'launcher_books':[{'local_id':i,'name':b['lorebooks'][i].get('name',i)} for i in dict.fromkeys(l['lorebooks'])],'memory_labels':l['memories'],'app_tools':l['app_tools'],'mcp_servers':l['mcp_servers'],'review_findings':r['findings'],'native_verified':False,'instructions':['Import and verify card and standalone lorebooks; create or select persona.','Create Launcher, select character and exact greeting. Attach only intended memories and books. Review global book settings separately.','Leave tools off unless explicitly required; verify external services and permission scope. Review model, prompt, theme and voice in editor.','Start a new chat for positive and negative trigger checks; verify actual context before reuse.']}
