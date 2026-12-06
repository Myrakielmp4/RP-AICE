"""CharTale import planning; not native world storage or semantic retrieval."""
from copy import deepcopy
import hashlib,json,re
from native import validate
from portable_limits import check_target,units

MAX_WORLD=8_000_000
MAX_ENTRIES=500
ENTRY_FIELDS={'title','text','hints','pinned','enabled','order'}
def size(value):
 return len(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8'))
def digest(value):
 return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()
def obj(v,label):
 if not isinstance(v,dict):raise ValueError(label+' must be an object')
 return v
def arr(v,label):
 if not isinstance(v,list):raise ValueError(label+' must be a list')
 return v
def string(v,label,blank=False):
 if not isinstance(v,str) or (not blank and not v.strip()):raise ValueError(label+' must be text')
 v.encode('utf-8');return v
def boolean(v,label):
 if type(v) is not bool:raise ValueError(label+' must be boolean')
 return v
def integer(v,label,minimum=None):
 if type(v) is not int or (minimum is not None and v<minimum):raise ValueError(label+' must be an integer in range')
 return v
def hints(v):return [string(x,'hint') for x in arr(v,'hints')]
def norm(s):return s.strip().casefold()
def entries_checked(entries,origin=False):
 arr(entries,'entries')
 if len(entries)>MAX_ENTRIES:raise ValueError('More than 500 entries; no silent truncation')
 seen=set();out=[]
 for e in entries:
  obj(e,'entry')
  if set(e)!=(ENTRY_FIELDS|({'origin'} if origin else set())):raise ValueError('Unexpected/missing editorial entry fields')
  string(e['title'],'title');string(e['text'],'text');hints(e['hints']);boolean(e['pinned'],'pinned');boolean(e['enabled'],'enabled');integer(e['order'],'order')
  if units(e['text'])>20000:raise ValueError('Entry exceeds 20000 UTF-16 units (conservative); no truncation')
  k=norm(e['title'])
  if k in seen:raise ValueError('Ambiguous duplicate title: '+e['title'])
  seen.add(k)
  if origin and e['origin'] not in ('local','import'):raise ValueError('Unknown origin')
  out.append(deepcopy(e))
 return out

def build_world(request):
 """Author a supported SillyTavern World Info transport, not a CharTale export."""
 obj(request,'world');name=string(request.get('name'),'name');description=string(request.get('description',''),'description',True)
 if set(request)-{'name','description','entries'}:raise ValueError('Unexpected world fields')
 entries=entries_checked(request.get('entries'))
 if not entries:raise ValueError('No nonempty entries')
 result={'name':name,'description':description,'entries':{str(i):{'uid':i,'key':e['hints'],'keysecondary':[],'comment':e['title'],'content':e['text'],'constant':e['pinned'],'disable':not e['enabled'],'order':e['order'],'position':0,'selective':False} for i,e in enumerate(entries)}}
 if size(result)>MAX_WORLD:raise ValueError('World JSON exceeds 8 MB')
 return result

def body_volume(values):
 rows=list(values)
 return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows)}

def world_inventory(entries):
 return {'stored':body_volume(e['text'] for e in entries),'disabled':body_volume(e['text'] for e in entries if not e['enabled']),'enabled_pinned':body_volume(e['text'] for e in entries if e['enabled'] and e['pinned']),'enabled_conditional':body_volume(e['text'] for e in entries if e['enabled'] and not e['pinned']),'scope':'Original normalized-report body lengths, not measured prompt tokens or actual semantic retrieval.'}

def inspect_world(book):
 """Inventory accepted import shapes. Report dropped semantics; do not convert the source."""
 obj(book,'book');source_hash=digest(book)
 if size(book)>MAX_WORLD:raise ValueError('World JSON exceeds 8 MB')
 review=[];raw=book
 if book.get('type')=='risu' and type(book.get('ver')) is int and book['ver']==1:
  fmt='risu';rows=arr(book.get('data'),'data')
 elif book.get('spec')=='lorebook_v3':
  fmt='character_book';raw=obj(book.get('data'),'data');rows=arr(raw.get('entries'),'entries')
 elif isinstance(book.get('entries'),list):fmt='character_book';rows=book['entries']
 elif isinstance(book.get('entries'),dict):fmt='world_info';rows=list(book['entries'].values())
 else:raise ValueError('Unknown lorebook import shape')
 if len(rows)>MAX_ENTRIES:raise ValueError('More than 500 source entries; review before import')
 root_known={'name','description','entries','extensions'} if fmt!='risu' else {'type','ver','data'}
 for k in sorted(set(raw)-root_known):review.append({'path':k,'reason':'book metadata behavior not guaranteed'})
 if raw.get('extensions'):review.append({'path':'extensions','reason':'opaque book extensions require review'})
 # Keep optional source metadata as proposals, not verified native names.
 name=string(raw['name'],'source name',True) if 'name' in raw else None
 description=string(raw['description'],'source description',True) if 'description' in raw else None
 entries=[];secondary=[]
 for i,e in enumerate(rows):
  obj(e,'source entry');path=f'entries[{i}]'
  if fmt=='risu' and e.get('mode')=='folder':review.append({'path':path,'reason':'folder skipped'});continue
  if fmt=='risu' and e.get('mode','normal')!='normal':raise ValueError('Unknown Risu entry mode')
  content=string(e.get('content',''),'content',True)
  if not content.strip():review.append({'path':path,'reason':'empty entry skipped'});continue
  if fmt=='world_info':
   keys=hints(e.get('key',[]))+hints(e.get('keysecondary',[]));title=e.get('comment','');pin=boolean(e.get('constant',False),'constant');enabled=not boolean(e.get('disable',False),'disable');order=e.get('order',0)
   known={'uid','key','keysecondary','comment','content','constant','disable','order'}
  elif fmt=='character_book':
   keys=hints(e.get('keys',[]))+hints(e.get('secondary_keys',[]));title=e.get('name') or e.get('comment','');pin=boolean(e.get('constant',False),'constant');enabled=boolean(e.get('enabled',True),'enabled');order=e.get('insertion_order',0)
   if e.get('name') and e.get('comment') and e['name']!=e['comment']:review.append({'path':path,'reason':'distinct name and comment; review selected title'})
   known={'keys','secondary_keys','name','comment','content','constant','enabled','insertion_order'}
  else:
   keys=[k.strip() for field in ('key','secondkey') for k in string(e.get(field,''),field,True).split(',') if k.strip()];title=e.get('comment','');pin=boolean(e.get('alwaysActive',False),'alwaysActive');enabled=boolean(e.get('enabled',True),'enabled');order=e.get('insertorder',0)
   known={'mode','key','secondkey','comment','content','alwaysActive','enabled','insertorder'}
  title=string(title,'title',True).strip() or ', '.join(keys)
  if not title:raise ValueError('Title and hints absent; choose explicit title before import')
  ignored=sorted(k for k in set(e)-known if not (k=='extensions' and e[k]=={} or k=='selective' and e[k] is False or k=='position' and type(e[k]) is int and e[k]==0 or k=='use_regex' and e[k] is False))
  if ignored:review.append({'path':path,'reason':'metadata behavior not guaranteed: '+', '.join(ignored)})
  if (fmt=='world_info' and e.get('keysecondary')) or (fmt=='character_book' and e.get('secondary_keys')) or (fmt=='risu' and any(k.strip() for k in e.get('secondkey','').split(','))):secondary.append(title)
  entries.append({'title':title,'text':content,'hints':keys,'pinned':pin,'enabled':enabled,'order':integer(order,'order')})
 entries=entries_checked(entries)
 if not entries:raise ValueError('No nonempty entries')
 return {'format':fmt,'source_sha256':source_hash,'name':name,'description':description,'entries':entries,'pinned_enabled':sum(e['pinned'] and e['enabled'] for e in entries),'review':review,'context_inventory':world_inventory(entries),'secondary_hint_conversions':secondary,'retrieval':'semantic/name hints; not a keyword activation simulation','native_verified':False}

def plan_card(card):
 obj(card,'card');d=obj(card.get('data'),'data');base=deepcopy(card);book=base['data'].pop('character_book',None)
 if 'character_book' in d and book is None:raise ValueError('Null character book')
 advanced={}
 if card.get('spec')=='chara_card_v3' and card.get('spec_version')=='3.0':
  groups=hints(base['data'].get('group_only_greetings'))
  advanced['group_only_greetings']=groups;del base['data']['group_only_greetings']
  for k in ('assets','nickname','creator_notes_multilingual','source','creation_date','modification_date'):
   if k not in base['data']:continue
   v=base['data'].pop(k)
   if k=='nickname':string(v,k,True)
   elif k=='source':hints(v)
   elif k=='creator_notes_multilingual':
    obj(v,k)
    for lang,text in v.items():
     if not re.fullmatch('[a-z]{2}',lang):raise ValueError('Invalid language code')
     string(text,k,True)
   elif k=='assets':
    for asset in arr(v,k):
     if set(obj(asset,'asset'))!={'type','name','uri','ext'}:raise ValueError('Unexpected asset fields')
     for field,value in asset.items():string(value,field)
   else:integer(v,k,0)
   advanced[k]=deepcopy(v)
  base.update(spec='chara_card_v2',spec_version='2.0')
 validate(base);check_target('chartale',card)
 scenarios=[{'id':f'opening-{i+1}','text':s} for i,s in enumerate([d['first_mes'],*d['alternate_greetings']])]
 # source-only fields must not be reclassified or concatenated automatically
 fields={k:d[k] for k in ('name','description','personality','scenario','mes_example','tags')}
 return {'source_sha256':digest(card),'visibility':'private','scenarios':scenarios,'editor_fields':fields,'world':inspect_world(book) if book is not None else None,'review_only':{**{k:deepcopy(d[k]) for k in ('creator_notes','creator','character_version','system_prompt','post_history_instructions')},**advanced},'review':['Check actual greeting-to-scenario mapping and world attachment; keep original language unless explicitly reviewed.','Confirm creator rights, classification and agency before publication.'],'native_verified':False}

def canonical_link(link):
 if link is None:return None
 link=string(link,'source link')
 m=re.fullmatch(r'(?:(?:https://)?(?:www\.|venus\.)?(?:chub\.ai|characterhub\.org)/)?lorebooks/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/?',link)
 if not m or any(x in ('.','..') for x in m.groups()):raise ValueError('Expected public Chub lorebook path; no network access')
 return 'https://chub.ai/lorebooks/'+ '/'.join(m.groups())
def plan_update(request):
 obj(request,'request');incoming=inspect_world(request.get('incoming'));old=request.get('existing');link=canonical_link(request.get('source_link'));translation=string(request.get('translation','original'),'translation');new=[dict(e,origin='import') for e in incoming['entries']];action='new_world';issues=[];name=None;desc=None;target=None;existing_hash=None;changes={'added':[],'replaced':[],'unchanged':[],'absent_from_source':[],'preserved_local':[]}
 replacement_review=[];baseline={};baseline_verified=False
 if 'previous_source' in request and old is None:raise ValueError('Previous source requires existing world fingerprint')
 if old is not None:
  obj(old,'existing');string(old.get('world_id'),'world_id');name=string(old.get('name'),'name');desc=string(old.get('description',''),'description',True);existing=entries_checked(old.get('entries'),origin=True);prior=canonical_link(old.get('source_link'));old_hash=string(old.get('source_sha256'),'source_sha256')
  if not re.fullmatch('[a-f0-9]{64}',old_hash):raise ValueError('Invalid source fingerprint')
  old_translation=string(old.get('translation'),'translation')
  if 'previous_source' in request:
   previous=inspect_world(request['previous_source'])
   if previous['source_sha256']!=old_hash:raise ValueError('Previous source fingerprint mismatch')
   # Fingerprint binds the previous source, but translated/unsupported projections cannot establish the previous editor body.
   baseline_verified=old_translation=='original' and translation=='original' and not previous['review'] and prior is not None and prior==link
   if baseline_verified:baseline={e['title']:dict(e,origin='import') for e in previous['entries']}
  if old_hash==incoming['source_sha256'] and old_translation==translation and prior==link:
   action='open_existing';new=existing;target=old['world_id'];existing_hash=digest(old)
  elif link is not None and prior==link:
   action='update_world';target=old['world_id'];existing_hash=digest(old);new=existing;incoming_titles={e['title'] for e in incoming['entries']};changes['preserved_local']=[e['title'] for e in existing if e['origin']=='local'];changes['absent_from_source']=[e['title'] for e in existing if e['origin']=='import' and e['title'] not in incoming_titles]
   if changes['absent_from_source']:issues.append('Previously imported entries absent from source retained for review; native removal behavior unverified')
   idx={e['title']:i for i,e in enumerate(new)};normalized={norm(e['title']):e['title'] for e in new}
   for e in incoming['entries']:
    title=e['title'];candidate=dict(e,origin='import')
    if title in idx:
     i=idx[title]
     if new[i]['origin']=='local':issues.append('Local title collision: '+title)
     else:
      current=new[i]
      if current==candidate:changes['unchanged'].append(title);continue
      before=baseline.get(title)
      if before is not None and current==before:status='matches_previous_source'
      elif before is not None:status='local_edit_preserved' if candidate==before else 'local_edit_conflict'
      else:status='no_verified_baseline'
      replacement_review.append({'title':title,'status':status,'existing':deepcopy(current),'previous_source':deepcopy(before),'incoming':deepcopy(candidate)})
      if status in ('local_edit_preserved','local_edit_conflict') or (baseline_verified and before is None):
       issues.append('Imported entry has local changes or unresolved provenance; retained for review: '+title)
       continue
      changes['replaced'].append(title);new[i]=candidate
    elif norm(title) in normalized:issues.append('Ambiguous case/spacing collision: '+title)
    else:new.append(candidate);changes['added'].append(title)
   if len(new)>MAX_ENTRIES:issues.append('Update would exceed 500 entries; no automatic deletion')
  else:name=desc=None
 if action=='new_world':
  changes['added']=[e['title'] for e in new];name=incoming['name'];desc=incoming['description']
 if translation!='original' and action!='open_existing':issues.append('Translated text requires separately reviewed observation; no local translation performed')
 if incoming['review'] and action!='open_existing':issues.append('Source metadata/omissions require review before import')
 if issues:action='review_required'
 return {'action':action,'native_apply_ready':False,'previous_source_verified':baseline_verified,'replacement_review':replacement_review,'replacement_review_required':any(r['status']!='matches_previous_source' for r in replacement_review),'target_world_id':target,'existing_sha256':existing_hash,'changes':changes,'entries':new,'name':name,'description':desc,'source_sha256':incoming['source_sha256'],'source_link':link,'translation':translation,'translation_verified':False,'review':incoming['review']+issues,'native_verified':False}

def reconcile(request):
 obj(request,'request');a=entries_checked(request.get('expected'));b=entries_checked(request.get('observed'));x={e['title']:e for e in a};y={e['title']:e for e in b}
 return {'missing':sorted(x.keys()-y.keys()),'unexpected':sorted(y.keys()-x.keys()),'changed':sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]),'changed_fields':{k:sorted(f for f in x[k] if x[k][f]!=y[k][f]) for k in sorted(x.keys()&y.keys()) if x[k]!=y[k]},'order_changed':[e['title'] for e in a]!=[e['title'] for e in b],'native_verified':False}

def audit_bundle(request):
 obj(request,'request');worlds={};chars=set();missing=[];attachments={};character_worlds={}
 for w in arr(request.get('worlds'),'worlds'):
  obj(w,'world');i=string(w.get('id'),'world id')
  if i in worlds:raise ValueError('Duplicate world id')
  worlds[i]=inspect_world(w.get('book'));attachments[i]=[]
 for c in arr(request.get('characters'),'characters'):
  obj(c,'character');i=string(c.get('id'),'character id')
  if i in chars:raise ValueError('Duplicate character id')
  chars.add(i);ids=hints(c.get('world_ids'))
  if len(set(ids))!=len(ids):raise ValueError('Duplicate attachment')
  character_worlds[i]=ids
  for w in ids:
   if w not in worlds:missing.append({'character':i,'world':w})
   else:attachments[w].append(i)
 duplicates=[];seen={};groups={}
 for w,r in worlds.items():
  for e in r['entries']:
   h=digest(e['text']);prev=seen.get(h)
   groups.setdefault(h,[]).append({'world':w,'title':e['title'],'enabled':e['enabled'],'pinned':e['pinned']})
   if prev:duplicates.append([prev,{'world':w,'title':e['title']}])
   else:seen[h]={'world':w,'title':e['title']}
 duplicate_groups=[]
 for h,occurrences in groups.items():
  if len(occurrences)<2:continue
  counts={};enabled_counts={}
  for o in occurrences:
   for c in attachments[o['world']]:
    counts[c]=counts.get(c,0)+1
    if o['enabled']:enabled_counts[c]=enabled_counts.get(c,0)+1
  duplicate_groups.append({'body_sha256':h,'occurrences':occurrences,'coattached_characters':sorted(c for c,n in counts.items() if n>1),'enabled_coattached_characters':sorted(c for c,n in enabled_counts.items() if n>1)})
 character_context={c:{**world_inventory([e for w in ids if w in worlds for e in worlds[w]['entries']]),'world_ids':ids,'missing_world_ids':[w for w in ids if w not in worlds]} for c,ids in character_worlds.items()}
 return {'worlds':worlds,'duplicate_groups':duplicate_groups,'character_context':character_context,'shared_worlds':{k:v for k,v in attachments.items() if len(v)>1},'unattached_worlds':[k for k,v in attachments.items() if not v],'missing_worlds':missing,'duplicate_content':duplicates,'native_verified':False}

def context_budget(request):
 obj(request,'request');cap=integer(request.get('capacity'),'capacity',1);fixed=integer(request.get('fixed'),'fixed',0);reserve=integer(request.get('reserve'),'reserve',0);known=unknown=0;seen=set()
 for e in arr(request.get('entries'),'entries'):
  obj(e,'entry');i=string(e.get('id'),'id');n=integer(e.get('tokens'),'tokens',0);status=e.get('status')
  if i in seen:raise ValueError('Duplicate id')
  seen.add(i)
  if status in ('pinned','observed'):known+=n
  elif status=='unknown':unknown+=n
  elif status not in ('disabled','not_observed'):raise ValueError('Unknown status')
 high=cap-fixed-reserve-known;low=high-unknown
 return {'history_range':[low,high],'known_requested_tokens':known,'possible_extra_tokens':unknown,'overflow_range':[max(0,-high),max(0,-low)],'policy':'requested costs, pinned not guaranteed if budget insufficient; measured tokens only','native_verified':False}
