"""Bounded CHUB authoring and explicit local projections; never executes Stages."""
import json,re,math
from copy import deepcopy
from native import validate

BOOK={'name','description','scan_depth','token_budget','recursive_scanning','extensions','entries'}
ENTRY={'keys','content','extensions','enabled','insertion_order','case_sensitive','name','priority','id','comment','selective','secondary_keys','constant','position'}
MACROS={'personality','scenario','memory','example_dialogue','summary','profile'}
def need(ok,msg):
 if not ok: raise ValueError(msg)
def obj(v,allowed,required=()):
 need(type(v) is dict and not set(v)-set(allowed) and not set(required)-set(v),'Unexpected or missing fields')
def integer(v,minimum=0,maximum=10**9):
 need(type(v) is int and minimum<=v<=maximum,'Integer outside local bounds');return v
def boolean(v):
 need(type(v) is bool,'Expected boolean');return v
def text(v,nonblank=False):
 need(type(v) is str and (not nonblank or bool(v.strip())),'Expected text');v.encode('utf-8');return v
def strings(v):
 need(type(v) is list,'Expected array');return [text(x,True) for x in v]
def json_data(x):
 try:
  need(len(json.dumps(x,ensure_ascii=False,allow_nan=False).encode('utf-8'))<=8*1024*1024,'Local 8 MiB bound exceeded')
  def check(v):
   if type(v) is dict:
    for k,i in v.items():text(k);check(i)
   elif type(v) is list:
    for i in v:check(i)
   else:need(type(v) in (str,int,float,bool,type(None)),'Non-JSON value')
  check(x)
 except (TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid JSON data') from e
 return deepcopy(x)
def build_book(b):
 b=json_data(b);obj(b,BOOK,{'extensions','entries'});need(b['extensions']=={},'Opaque book extensions require review');need(type(b['entries']) is list and len(b['entries'])<=2048,'Invalid entry list')
 for k in ('name','description'):
  if k in b:text(b[k])
 for k in ('scan_depth','token_budget'):
  if k in b:integer(b[k])
 if 'recursive_scanning' in b:boolean(b['recursive_scanning'])
 ids=set()
 for e in b['entries']:
  obj(e,ENTRY,{'keys','content','extensions','enabled','insertion_order'});need(e['extensions']=={},'Opaque entry extensions require review');strings(e['keys']);text(e['content'],True);boolean(e['enabled']);integer(e['insertion_order'],-10**9)
  for k in ('constant','case_sensitive','selective'):
   if k in e:boolean(e[k])
  for k in ('name','comment'):
   if k in e:text(e[k])
  if 'priority' in e:integer(e['priority'],-10**9)
  if 'id' in e:
   i=integer(e['id']);need(i not in ids,'Duplicate entry id');ids.add(i)
  if 'position' in e:need(e['position'] in ('before_char','after_char'),'Unknown insertion position')
  if 'secondary_keys' in e:strings(e['secondary_keys'])
  need(e.get('constant',False) or bool(e['keys']) or not e['enabled'],'Enabled entry requires triggers or constant')
  need(not e.get('selective',False) or bool(e.get('secondary_keys')),'Selective entry requires secondary keys')
  need(not any(s.lstrip().startswith('@@') for s in e['content'].splitlines()),'Decorators not supported')
 return b
def card_with_book(card):
 card=json_data(card);need(type(card) is dict and type(card.get('data')) is dict,'Expected card');present='character_book' in card['data'];b=card['data'].pop('character_book',None);out=validate(card)
 if present:out['data']['character_book']=build_book(b)
 return out
def embed(r):
 obj(r,{'card','book'},{'card','book'});c=validate(r['card']);c['data']['character_book']=build_book(r['book']);return c

def body_volume(entries):
 result={'entries':0,'body_chars':0,'body_utf8_bytes':0}
 for e in entries:
  body=e['content'];result['entries']+=1;result['body_chars']+=len(body);result['body_utf8_bytes']+=len(body.encode('utf-8'))
 return result

def book_volume(entries):
 return {'stored':body_volume(entries),'disabled':body_volume(e for e in entries if not e['enabled']),'enabled_constant':body_volume(e for e in entries if e['enabled'] and e.get('constant',False)),'enabled_conditional':body_volume(e for e in entries if e['enabled'] and not e.get('constant',False))}

def audit_book(b):
 b=build_book(b);keys={};contents={};normalized={};alerts=[]
 for i,e in enumerate(b['entries']):
  for k in e['keys']:keys.setdefault(k.casefold(),set()).add(i)
  body=e['content'];contents.setdefault(body,[]).append(i);normalized.setdefault(body.strip().casefold(),[]).append(i)
  if e.get('constant') and e['enabled']:alerts.append({'index':i,'issue':'permanent budget cost'})
  if any(len(k)<3 for k in e['keys']):alerts.append({'index':i,'issue':'short trigger; review false positives'})
 return {'entries':len(b['entries']),'collisions':{k:sorted(v) for k,v in keys.items() if len(v)>1},'duplicate_content':[v for v in contents.values() if len(v)>1],'normalized_content_matches':[v for v in normalized.values() if len({b['entries'][i]['content'] for i in v})>1],'alerts':alerts,'volume':book_volume(b['entries']),'native_verified':False,'review':'Source inventory includes disabled entries. Exact or normalized matches do not establish redundant facts, controls, or safe removal.'}

def simulate(r):
 r=json_data(r);required={'books','messages','use_v2','chat_settings','costs','controls','draws','responding','player','default_scan_depth','default_token_budget','priority_policy','recursion_policy'};obj(r,required,required)
 boolean(r['use_v2']);text(r['responding'],True);text(r['player'],True);messages=strings(r['messages']);need(len(messages)<=10000,'Too many messages');need(r['priority_policy'] in ('higher_first','lower_first'),'Choose priority direction explicitly');need(r['recursion_policy'] in ('all_candidates','selected_only'),'Choose recursion policy explicitly')
 settings=r['chat_settings'];obj(settings,{'scan_depth','token_budget','recursive_scanning'});depth=integer(r['default_scan_depth']);budget=integer(r['default_token_budget']);
 for k in ('scan_depth','token_budget'):
  if k in settings:integer(settings[k])
 if 'recursive_scanning' in settings:boolean(settings['recursive_scanning'])
 need(type(r['books']) is list and len(r['books'])<=64,'Invalid book list');ids=set();rows=[];excluded=[];effective=[];all_keys=set();inventory=[];stored=[];outside=[]
 for b in r['books']:
  obj(b,{'id','scope','owner','book'},{'id','scope','book'});bid=text(b['id'],True);need(':' not in bid and bid not in ids,'Invalid or duplicate book id');ids.add(bid);scope=b['scope'];need(scope in ('chat','character','persona'),'Unknown scope');owner=b.get('owner');
  if scope!='chat':text(owner,True)
  book=build_book(b['book']);all_keys.update(f'{bid}:{i}' for i in range(len(book['entries'])))
  out_of_scope=(scope=='character' and (not r['use_v2'] or owner!=r['responding'])) or (scope=='persona' and owner!=r['player'])
  stored.extend(book['entries']);inventory.append({'id':bid,'scope':scope,'owner':owner,'in_scope':not out_of_scope,'volume':book_volume(book['entries'])})
  if out_of_scope:excluded.append(bid);outside.extend(book['entries']);continue
  d=settings.get('scan_depth',book.get('scan_depth',depth));cap=settings.get('token_budget',book.get('token_budget',budget));recursive=settings.get('recursive_scanning',book.get('recursive_scanning',False));effective.append({'id':bid,'scan_depth':d,'token_budget':cap,'recursive':recursive})
  for i,e in enumerate(book['entries']):rows.append({'key':f'{bid}:{i}','book':bid,'entry':e,'depth':d,'cap':cap,'recursive':recursive})
 need(len(rows)<=2048,'Local aggregate entry bound exceeded')
 for k in ('costs','controls','draws'):
  need(type(r[k]) is dict and not set(r[k])-all_keys,'Unknown entry reference in '+k)
 for v in r['costs'].values():integer(v)
 for v in r['draws'].values():need(type(v) in (float,int) and 0<=v<100,'Draw must be in [0,100)')
 for k,v in r['controls'].items():
  obj(v,{'logic','probability'});need(v.get('logic','and_any') in ('and_any','not_any'),'Unsupported selective logic');p=v.get('probability',100);need(type(p) in (float,int) and 0<=p<=100,'Invalid probability')
 candidates={};failed=set();passes=[]
 # Local assumption: one aggregate chat budget plus per-book fallback caps. Rank ties preserve source order.
 global_cap=settings.get('token_budget',budget)
 def choose():
  used=0;per={};selected=[]
  for row in sorted(candidates.values(),key=lambda a:(-1 if r['priority_policy']=='higher_first' else 1)*a['entry'].get('priority',0)):
   k=row['key'];need(k in r['costs'],'Measured cost required: '+k);cost=r['costs'][k];b=row['book']
   if used+cost<=global_cap and per.get(b,0)+cost<=row['cap']:
    selected.append(row);used+=cost;per[b]=per.get(b,0)+cost
  return selected,used
 def match(k,s,case):return bool(re.search(r'(?<!\w)'+re.escape(k)+r'(?!\w)',s,0 if case else re.IGNORECASE))
 for step in range(len(rows)+1):
  new=[];seed=list(candidates.values()) if r['recursion_policy']=='all_candidates' else choose()[0]
  for row in rows:
   e=row['entry'];key=row['key'];ctrl=r['controls'].get(key,{});p=ctrl.get('probability',100)
   if not e['enabled'] or key in candidates or key in failed:continue
   corpus=messages[-row['depth']:] if row['depth'] else []
   if row['recursive']:corpus=corpus+[x['entry']['content'] for x in seed if x['recursive']]
   primary=any(match(k,s,e.get('case_sensitive',False)) for k in e['keys'] for s in corpus)
   sec=any(match(k,s,e.get('case_sensitive',False)) for k in e.get('secondary_keys',[]) for s in corpus)
   active=e.get('constant',False) or (primary and (not e.get('selective',False) or (not sec if ctrl.get('logic')=='not_any' else sec)))
   if active:
    if p==0:failed.add(key);continue
    if p<100:
     need(key in r['draws'],'Explicit probability draw required: '+key)
     if r['draws'][key]>=p:failed.add(key);continue
    new.append(row)
  if not new:break
  passes.append([x['key'] for x in new]);candidates.update((x['key'],x) for x in new)
 selected,used=choose();selected.sort(key=lambda x:x['entry']['insertion_order']);selected_keys=[x['key'] for x in selected]
 volume={'stored':body_volume(stored),'out_of_scope':body_volume(outside),'disabled_in_scope':body_volume(x['entry'] for x in rows if not x['entry']['enabled']),'enabled_in_scope':body_volume(x['entry'] for x in rows if x['entry']['enabled']),'candidate_bodies':body_volume(x['entry'] for x in candidates.values()),'selected_bodies':body_volume(x['entry'] for x in selected),'books':inventory,'note':'Original body code points and UTF-8 bytes only. No macro expansion, rendering overhead, Stage output, or actual native token measurement.'}
 return {'context_volume':volume,'candidate':list(candidates),'selected':selected_keys,'excluded_scope':excluded,'budget_excluded':[k for k in candidates if k not in selected_keys],'probability_failed':sorted(failed),'passes':passes,'used':used,'budget':global_cap,'effective':effective,'native_verified':False,'model':'literal Unicode whole word; monotonic passes; skip non-fitting; explicit priority/recursion; aggregate default cap and book caps; ties source order'}
def compare(r):
 obj(r,{'before','after'},{'before','after'});before,after=r['before'],r['after'];a=simulate(before);b=simulate(after)
 def indexed(req):return {f"{book['id']}:{i}":e for book in req['books'] for i,e in enumerate(book['book']['entries'])}
 def metadata(req):
  return {book['id']:{**{k:v for k,v in book.items() if k!='book'},'book':{k:v for k,v in book['book'].items() if k!='entries'}} for book in req['books']}
 x,y=indexed(before),indexed(after);m,n=metadata(before),metadata(after)
 changed=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k])
 return {'changed_entries':changed,'source_added':sorted(y.keys()-x.keys()),'source_removed':sorted(x.keys()-y.keys()),'books_added':sorted(n.keys()-m.keys()),'books_removed':sorted(m.keys()-n.keys()),'changed_books':sorted(k for k in m.keys()&n.keys() if m[k]!=n[k]),'book_order_changed':list(m)!=list(n),'changed_settings':sorted(k for k in before.keys()|after.keys() if k!='books' and before.get(k)!=after.get(k)),'added':[k for k in b['selected'] if k not in a['selected']],'removed':[k for k in a['selected'] if k not in b['selected']],'order_changed':a['selected']!=b['selected'],'before':a,'after':b,'native_verified':False,'source_identity_note':'Source differences use book ID and array position, not stable semantic identity. Reorders and ID changes require content/control reconciliation. Selection changes alone never establish source conservation.'}

def prompt_plan(r):
 obj(r,{'card','use_v2','user_system','user_post','format'},{'card','use_v2','user_system','user_post','format'});c=card_with_book(r['card'])['data'];v=boolean(r['use_v2']);system=text(r['user_system']);post=text(r['user_post']);need(r['format'] in ('normal','agnai'),'Unsupported prompt format')
 def resolve(original,custom):return custom.replace('{{original}}',original) if v and custom else original
 s=resolve(system,c['system_prompt']);p=resolve(post,c['post_history_instructions']);found=re.findall(r'\{\{([a-z_]+)\}\}',s);return {'system':s,'post':p,'character_book_enabled':v and 'character_book' in c,'duplicate_macros':sorted(k for k in MACROS if found.count(k)>1),'unknown_macros':sorted(set(found)-MACROS-{'char','user','original'}),'format':r['format'],'native_verified':False,'review':['actual macro expansion and prompt note position','prefill and model compatibility','creator notes publication']}
def stage_plan(r):
 r=json_data(r);obj(r,{'character','chat'},{'character','chat'});effective={}
 for scope in ('character','chat'):
  seen=set();need(type(r[scope]) is list,'Expected stage list')
  for s in r[scope]:
   obj(s,{'id','enabled','config'},{'id','enabled','config'});key=text(s['id'],True);need(key not in seen,'Duplicate stage ID');seen.add(key);boolean(s['enabled']);need(type(s['config']) is dict,'Stage config must be object');effective[key]=s
 return {'effective':list(effective.values()),'native_verified':False,'review':['Review code, outbound calls, requested secrets and data scope; no execution. Chat configuration replaces character configuration in local model.']}
def stage_restore(r):
 r=json_data(r);obj(r,{'initialization','chat','messages','target'},{'initialization','chat','messages','target'});need(type(r['messages']) is dict,'Expected message states');target=text(r['target'],True);need(target in r['messages'],'No observed snapshot for target')
 return {'initialization_state':r['initialization'],'chat_state':r['chat'],'message_state':r['messages'][target],'native_verified':False,'review':'Local restoration preview: do not infer missing snapshot or roll back chat/initialization state.'}

def context_budget(r):
 keys={'capacity','output','overhead','fixed','lore','history'};obj(r,keys,keys)
 for k in keys-{'history'}:integer(r[k])
 need(type(r['history']) is list,'Expected history costs')
 costs=[integer(x) for x in r['history']];left=r['capacity']-sum(r[k] for k in ('output','overhead','fixed','lore'));overflow=max(0,-left);left=max(0,left);chosen=[]
 for i in range(len(costs)-1,-1,-1):
  if costs[i]>left:break
  left-=costs[i];chosen.append(i)
 return {'history_indices':chosen[::-1],'remaining':left,'overflow':overflow,'native_verified':False,'model':'contiguous newest suffix; supplied token counts'}
def compare_observed(r):
 obj(r,{'simulation','observed'},{'simulation','observed'});a=simulate(r['simulation']);obs=strings(r['observed']);need(len(obs)==len(set(obs)),'Duplicate observed reference');return {'missing':[k for k in a['selected'] if k not in obs],'unexpected':[k for k in obs if k not in a['selected']],'order_matches':a['selected']==obs,'native_verified':False}

def audit_bundle(r):
 obj(r,{'card','private_markers','use_v2'},{'card','private_markers','use_v2'});d=card_with_book(r['card'])['data'];markers=strings(r['private_markers']);v=boolean(r['use_v2']);openings=[d['first_mes']]+d['alternate_greetings'];normalized=[x.strip().casefold() for x in openings];core={d[k].strip().casefold() for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example') if d[k].strip()};b=d.get('character_book');public={k:d[k] for k in ('name','creator_notes','first_mes','creator')};public.update({f'alternate_greetings[{i}]':s for i,s in enumerate(d['alternate_greetings'])});public.update({f'tags[{i}]':s for i,s in enumerate(d['tags'])});hits=[k for k,s in public.items() if any(m.casefold() in s.casefold() for m in markers)];return {'duplicate_openings':len(set(normalized))!=len(normalized),'public_marker_hits':hits,'repeated_lore':[i for i,e in enumerate(b['entries']) if e['content'].strip().casefold() in core] if b else [],'embedded_enabled':v and b is not None,'book_audit':audit_book(b) if b else None,'native_verified':False,'review':['Player agency, canon, warnings, exact prompt and publication visibility; marker checks are heuristic.']}
