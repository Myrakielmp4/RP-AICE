"""Source-grounded local simulations and editorial plans. Not the native engine."""
import re
from copy import deepcopy
from collections import defaultdict
from agnai_contract import *
def ident(v):
 text(v,True);require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',v),'Invalid local identifier');return v
def names(xs):
 strings(xs);require(0<len(xs)<=100 and len({x.casefold() for x in xs})==len(xs),'Unique participants required');return xs
def memory_request(r):
 bounded(r);exact(r,{'books','participants','speaker','user','history','depth','budget','costs'},{'guest'})
 ps=names(r['participants']);require(r['speaker'] in ps,'Unknown speaker');text(r['user'],True);require(r['user'].casefold() not in {x.casefold() for x in ps},'Player and AI identities collide')
 require(type(r['history']) is list and len(r['history'])<=4096,'Local history bound')
 for h in r['history']:text(h);require(len(h)<=16384,'Local message bound')
 integer(r['depth'],1,4096);integer(r['budget'],1);require(type(r.get('guest',False)) is bool,'Expected guest boolean');require(type(r['books']) is list and len(r['books'])<=64,'Local book bound')
 refs={};ids=set()
 for b in r['books']:
  exact(b,{'id','owner','book'});bid=ident(b['id']);require(bid not in ids,'Duplicate book ID');ids.add(bid);require(b['owner'] is None or b['owner'] in ps,'Unknown book owner')
  for i,e in enumerate(validate_memory(b['book'])['entries']):refs[f'{bid}:{i}']=(b['owner'],e)
 require(len(refs)<=4096,'Local total entry bound');require(type(r['costs']) is dict and set(r['costs'])<=set(refs),'Unknown cost reference')
 for cost in r['costs'].values():integer(cost,1)
 return refs

def pattern(k):
 # Source dev uses word boundaries, ASCII \w globs, case-insensitive matching.
 # No arbitrary regex. Limit stars and line size in contract.
 p=''.join(r'\w*' if c=='*' else r'\w' if c=='?' else re.escape(c) for c in k)
 return re.compile(r'\b(?:'+p+r')\b',re.I|re.ASCII)
def body_volume(bodies):
 stats=dict(entries=0,body_chars=0,body_utf8_bytes=0)
 for body in bodies:
  stats['entries']+=1;stats['body_chars']+=len(body);stats['body_utf8_bytes']+=len(body.encode('utf-8'))
 return stats

def memory_inventory(r,refs):
 categories=('stored','enabled_in_speaker_scope','enabled_other_speaker','disabled')
 def empty():return {category:body_volume([]) for category in categories}
 total=empty();books={b['id']:dict(id=b['id'],owner=b['owner'],**empty()) for b in r['books']}
 for ref,(owner,e) in refs.items():
  category='disabled' if not e['enabled'] else ('enabled_in_speaker_scope' if owner is None or owner==r['speaker'] else 'enabled_other_speaker')
  stats=body_volume([e['entry']]);book=books[ref.split(':',1)[0]]
  for dest in (total,book):
   for bucket in ('stored',category):
    for key,value in stats.items():dest[bucket][key]+=value
 return dict(speaker=r['speaker'],total=total,books=list(books.values()),note='Original stored bodies only; enabled in scope does not mean retrieved or injected.')

def simulate_memory(r):
 refs=memory_request(r);hist=list(reversed(r['history'][-r['depth']:]))
 matches=[];inactive=[];out_scope=[];disabled=[];warnings=[]
 if not r.get('guest',False) and r['depth']>100 and len(r['history'])<=100:warnings.append('Requested depth exceeds normally initially loaded 100 messages; load older messages before testing.')
 for ref,(owner,e) in refs.items():
  if owner is not None and owner!=r['speaker']:out_scope.append(ref);continue
  if not e['enabled']:disabled.append(ref);continue
  patterns=[pattern(k) for k in e['keywords']]
  age=next((i for i,line in enumerate(hist) if any(p.search(line) for p in patterns)),None)
  if age is None:inactive.append(ref);continue
  require(ref in r['costs'],'Measured expanded entry + newline cost required: '+ref)
  rendered=re.sub(r'\{\{(char|user)\}\}',lambda m:r['speaker'] if m.group(1).lower()=='char' else r['user'],e['entry'],flags=re.I)
  if re.search(r'\{\{.*?\}\}',rendered):warnings.append('Unresolved macro: '+ref)
  matches.append(dict(ref=ref,age=age,priority=e['priority'],weight=e['weight'],tokens=r['costs'][ref],text=rendered))
 ranked=sorted(matches,key=lambda m:(-m['priority'],m['age']));allowed=[];used=0;blocked=None
 for m in ranked:
  if used+m['tokens']>=r['budget']:blocked=m['ref'];break
  allowed.append(m);used+=m['tokens']
 ordered=list(reversed(sorted(allowed,key=lambda m:(-m['weight'],m['age']))))
 prompt='\n'.join(m['text'] for m in ordered)
 volume=dict(candidate_bodies=body_volume(m['text'] for m in ranked),selected_bodies=body_volume(m['text'] for m in ordered),selected_prompt=dict(chars=len(prompt),utf8_bytes=len(prompt.encode('utf-8'))),note='Local rendered body and joined prompt sizes only; not observed native injections or token counts.')
 return dict(native_verified=False,scope='local bounded dev-source model; measured expanded token costs',selected=[m['ref'] for m in ordered],candidates=[m['ref'] for m in ranked],blocked_by_budget=[m['ref'] for m in ranked[len(allowed):]],first_blocked=blocked,used=used,prompt=prompt,context_volume=volume,details=ranked,inactive=inactive,out_of_scope=out_scope,disabled=disabled,warnings=warnings)
def audit_memory(r):
 refs=memory_request(r);findings=[];keys=defaultdict(list);contents=defaultdict(list);normalized=defaultdict(list)
 for ref,(owner,e) in refs.items():
  if not e['enabled']:continue
  for k in e['keywords']:
   keys[k.lower()].append((ref,owner))
   if k=='*':findings.append(dict(code='broad-wildcard',refs=[ref]))
  body=e['entry'];contents[body].append((ref,owner))
  normalized[' '.join(body.split()).casefold()].append((ref,owner,body))
 for code,groups in [('shared-keyword',keys),('duplicate-content',contents)]:
  for group in groups.values():
   # Different character-only books never compete in a single speaker context.
   counts=defaultdict(int)
   for _,owner in group:counts[owner]+=1
   overlapping=[ref for ref,owner in group if (owner is None and len(group)>1) or (owner is not None and (counts[None] or counts[owner]>1))]
   if overlapping:findings.append(dict(code=code,refs=sorted(set(overlapping))))
 for group in normalized.values():
  all_bodies={body for _,_,body in group}
  if len(all_bodies)<2:continue
  by_owner=defaultdict(set)
  for _,owner,body in group:by_owner[owner].add(body)
  def different(bodies,body):return len(bodies)>1 or (bool(bodies) and body not in bodies)
  overlapping=[ref for ref,owner,body in group if (owner is None and different(all_bodies,body)) or (owner is not None and (different(by_owner[owner],body) or different(by_owner[None],body)))]
  if overlapping:findings.append(dict(code='normalized-content-match',refs=sorted(set(overlapping))))
 return dict(native_verified=False,findings=findings,inventory=memory_inventory(r,refs),review_required=['semantic redundancy, canon, confidentiality, actual prompt and tokenizer','Even exact duplicate bodies may have distinct triggers, priorities or scopes; normalized matches are not exact duplicates. No automatic deletion.'])

def compare_memory(r):
 exact(r,{'before','after'});a=simulate_memory(r['before']);b=simulate_memory(r['after']);x=memory_request(r['before']);y=memory_request(r['after'])
 return dict(native_verified=False,changed=sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k)),changed_settings=sorted(k for k in ('participants','speaker','user','history','depth','budget','costs','guest') if r['before'].get(k)!=r['after'].get(k)),selected_before=a['selected'],selected_after=b['selected'],prompt_changed=a['prompt']!=b['prompt'],used_before=a['used'],used_after=b['used'])
def test_memory_cases(r):
 exact(r,{'cases'});require(type(r['cases']) is list and 0<len(r['cases'])<=256,'Expected cases');results=[]
 for c in r['cases']:
  exact(c,{'request','expected'});strings(c['expected']);actual=simulate_memory(c['request'])['selected'];results.append(dict(expected=c['expected'],actual=actual,passed=actual==c['expected']))
 return dict(native_verified=False,passed=all(x['passed'] for x in results),cases=results)
TRIGGERS={'greeting','manual','opened','message'};TYPES={'hidden','world','character','ooc'}
def flags(xs,neg=True):
 strings(xs);seen={}
 for x in xs:
  k=x[1:] if x.startswith('!') and neg else x;ident(k);require(k not in seen,'Duplicate or contradictory flag');seen[k]=not x.startswith('!')
 return seen
def validate_scenario(s,ps):
 bounded(s);exact(s,{'prompt','override','user_instructions','events'});text(s['prompt']);text(s['user_instructions']);require(type(s['override']) is bool,'Expected override boolean');require(type(s['events']) is list and len(s['events'])<=256,'Local event bound');ids=set()
 for e in s['events']:
  exact(e,{'id','trigger','type','prompt','required','assign'},{'speaker'});i=ident(e['id']);require(i not in ids,'Duplicate event ID');ids.add(i);require(e['trigger'] in TRIGGERS and e['type'] in TYPES,'Unknown trigger or event type');text(e['prompt'],True);flags(e['required']);flags(e['assign'])
  require(e['trigger']!='greeting' or not(e['required'] or e['assign']),'Greeting flags unsupported by documented profile')
  require(('speaker' not in e and e['type']!='character') or (e['type']=='character' and e.get('speaker') in ps),'Character event must target a known AI participant')
 return deepcopy(s)
def event_request(r):
 bounded(r);exact(r,{'scenario','participants','initial_flags','steps'});ps=names(r['participants']);s=validate_scenario(r['scenario'],ps);flags(r['initial_flags'],False);require(type(r['steps']) is list and len(r['steps'])<=1024,'Local step bound')
 for step in r['steps']:
  exact(step,{'trigger'},{'choice'});require(step['trigger'] in TRIGGERS,'Unknown trigger');
  if 'choice' in step:ident(step['choice'])
 return s

def simulate_events(r):
 s=event_request(r);state=set(r['initial_flags']);results=[];greeted=False
 for step in r['steps']:
  t=step['trigger'];candidates=[] if t=='greeting' and greeted else [e for e in s['events'] if e['trigger']==t and all((k in state)==v for k,v in flags(e['required']).items())]
  ids=[e['id'] for e in candidates];choice=step.get('choice');require(choice is None or choice in ids,'Selected event is unavailable')
  if t=='greeting':greeted=True
  if choice is None and len(ids)>1:
   # No random selection; do not simulate later steps after unresolved state.
   results.append(dict(trigger=t,status='ambiguous',candidates=ids,flags=sorted(state)));return dict(native_verified=False,steps=results,flags=sorted(state),complete=False)
  if not ids:results.append(dict(trigger=t,status='none',selected=None,flags=sorted(state)));continue
  e=next(e for e in candidates if e['id']==(choice or ids[0]));before=sorted(state)
  for k,v in flags(e['assign']).items():
   if v:state.add(k)
   else:state.discard(k)
  results.append(dict(trigger=t,status='selected',selected=e['id'],candidates=ids,flags_before=before,flags=sorted(state),type=e['type'],prompt=e['prompt'],speaker=e.get('speaker'),visible_to_player=e['type']!='hidden',model_visibility='not_certified' if e['type']=='ooc' else 'expected'))
 return dict(native_verified=False,steps=results,flags=sorted(state),complete=True)
def audit_scenario(r):
 s=event_request(r);known=set(r['initial_flags']);findings=[]
 for e in s['events']:known.update(k for k,v in flags(e['assign']).items() if v)
 for e in s['events']:
  for k,v in flags(e['required']).items():
   if v and k not in known:findings.append(dict(code='unassigned-flag',event=e['id'],flag=k))
  if e['trigger']=='message':findings.append(dict(code='message-extra-reply',event=e['id']))
 return dict(native_verified=False,findings=findings,review_required=['flag reachability under actual event selection; no NLP trigger from chat text; agency; canon; hidden is not publication security'])
def context_budget(r):
 exact(r,{'capacity','core','response','reserve','memory','chat_embeds','user_embeds'});integer(r['capacity'],1)
 for k in set(r)-{'capacity'}:integer(r[k])
 total=sum(v for k,v in r.items() if k!='capacity');return dict(native_verified=False,history_remaining=max(0,r['capacity']-total),overflow=max(0,total-r['capacity']),allocated=total,scope='creator-measured allocations, not native truncation algorithm')
def plan_editor(r):
 bounded(r);exact(r,{'card','participants','main','scenario'});c=validate_card_book(r['card']);d=c['data'];ps=names(r['participants']);require(r['main'] in ps and d['name'] in ps,'Unknown main or card participant');s=validate_scenario(r['scenario'],ps);warnings=[]
 openings=[d['first_mes'],*d['alternate_greetings']]
 if len(set(openings))!=len(openings):warnings.append('Repeated greetings')
 if d['name']!=r['main'] and any('{{char}}' in t.lower() for t in [d['mes_example'],*openings,d['personality'],d['description']]):warnings.append('Secondary-character {{char}} may bind to main character; review each field and sample dialogue.')
 if any(re.search(r'\{\{user\}\}\s*:',o,re.I) for o in openings):warnings.append('Potential player speech in opening; semantic agency review required.')
 result={'name':d['name'],'personality_plain_text':'\n\n'.join(x for x in (d['description'],d['personality']) if x),'scenario':d['scenario'],'greetings':openings,'sample_conversation':d['mes_example'],'system_prompt':d['system_prompt'],'post_history_instructions':d['post_history_instructions'],'scenario_library':s}
 if 'character_book' in d:result['character_book']=book_to_memory(d['character_book'])
 return dict(native_verified=False,editor_fields=result,review_only_fields=['creator_notes','creator','character_version','tags'],warnings=warnings,scope='local worksheet; not native import; private notes remain in original')

def audit_character(r):
 bounded(r);exact(r,{'card','main'},{'private_markers'});d=validate_card_book(r['card'])['data'];text(r['main'],True);markers=strings(r.get('private_markers',[]));findings=[]
 core=('description','personality','scenario','system_prompt','post_history_instructions','mes_example');seen={}
 for k in core:
  value=' '.join(d[k].split()).casefold()
  if value and value in seen:findings.append(dict(code='duplicate-core',fields=[seen[value],k]))
  if value:seen[value]=k
 openings=[d['first_mes'],*d['alternate_greetings']];seen={}
 for i,o in enumerate(openings):
  v=' '.join(o.split()).casefold()
  if v in seen:findings.append(dict(code='duplicate-opening',openings=[seen[v],i]))
  seen[v]=i
  if re.search(r'\{\{user\}\}\s*:',o,re.I):findings.append(dict(code='agency-review',opening=i))
 if r['main']!=d['name']:
  for k in (*core,'first_mes'):
   if '{{char}}' in d[k].lower():findings.append(dict(code='secondary-char-macro',field=k))
  for i,o in enumerate(d['alternate_greetings']):
   if '{{char}}' in o.lower():findings.append(dict(code='secondary-char-macro',field=f'alternate_greetings/{i}'))
 exposed={k:d[k] for k in (*core,'name','first_mes','creator_notes','creator','character_version')}
 exposed.update({f'alternate_greetings/{i}':o for i,o in enumerate(d['alternate_greetings'])});exposed.update({f'tags/{i}':t for i,t in enumerate(d['tags'])})
 if 'character_book' in d:
  for i,e in enumerate(d['character_book']['entries']):
   for k in ('name','comment','content'):
    if k in e:exposed[f'character_book/{i}/{k}']=e[k]
   for j,k in enumerate(e['keys']):exposed[f'character_book/{i}/keys/{j}']=k
 for i,m in enumerate(markers):
  for k,v in exposed.items():
   if m.casefold() in v.casefold():findings.append(dict(code='private-marker',field=k,marker_index=i))
 return dict(native_verified=False,findings=findings,opening_count=len(openings),core_characters=sum(len(d[k]) for k in core),review_required=['Alerts are heuristic. Review character autonomy, canon, secrecy, and actual prompt. No automatic semantic grade.'])
def test_event_cases(r):
 exact(r,{'cases'});require(type(r['cases']) is list and 0<len(r['cases'])<=256,'Expected cases');results=[]
 for c in r['cases']:
  exact(c,{'request','expected_selected','expected_flags'});require(type(c['expected_selected']) is list,'Expected selected list');flags(c['expected_flags'],False)
  for v in c['expected_selected']:
   if v is not None:ident(v)
  out=simulate_events(c['request']);selected=[x.get('selected') for x in out['steps']];passed=out['complete'] and selected==c['expected_selected'] and out['flags']==sorted(c['expected_flags']);results.append(dict(passed=passed,actual_selected=selected,actual_flags=out['flags'],complete=out['complete']))
 return dict(native_verified=False,passed=all(x['passed'] for x in results),cases=results)

def build_card_request(r):
 bounded(r);exact(r,{'card','book'});return create_character_book(r['card'],r['book'])
