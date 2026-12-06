"""Conservative native-format audit based on supplied vFlip export code and Forge examples.
Not an importer, server validator or cross-platform converter. Never mutates input.
"""
from .editor import issue
from .persona_fields import PERSONA_CAPS, PERSONA_PRONOUNS
from .export_contract import audit_script, audit_director, audit_native_chapters
from .narrative_semantics import detect_player_agency

SCHEMAS={'vflip_character_v1':'avatar','vflip_persona_v1':'persona','vflip_world_v1':'world','vflip_lorebook_v1':None}
CHAR_CAPS={'name':60,'chatName':40,'bio':20000,'personality':140000,'scenario':40000,'greeting':80000,'greetingSetup':4000,'systemPrompt':20000,'postHistoryInstructions':8000,'soundcloudUrl':2048}
SECTIONS={k:16000 for k in ('appearance','background','psychology','behavior','relationships','voice','guidance','sexuality','intimacy')}
WORLD_CAPS={'name':60,'premise':600,'setting':4000,'userRole':300,'soundcloudUrl':2048}
LORE_CAPS={'name':120,'description':4000}
LORE_FIELDS=set('chapter title content activation keys secondary probability minMessages maxMessages priority revealMinCloseness position enabled caseSensitive matchWholeWords useRegex scanDepth inclusionGroup groupWeight groupPrioritize excludeRecursion preventRecursion delayUntilRecursion sticky cooldown delay insertionPosition insertionDepth insertionOrder insertionRole contentKind scriptSource'.split())

def audit_native(data):
 f=[]; inventory={}; kind=None
 def add(code,path,severity='warning',message=''):f.append(issue(code,path,severity,message))
 def finish():return {'status':'blocked' if any(x['severity']=='blocking' for x in f) else 'reviewable','native_validated':False,'scope':'offline audit of observed native v1 format; no live import','schema':kind,'inventory':inventory,'findings':f}
 def text(d,k,p,cap=None,nullable=False):
  if k not in d:return
  v=d[k]; path=p+k
  if v is None and nullable:return
  if not isinstance(v,str):add('type',path,'blocking','Expected text.');return
  # JS editor likely counts UTF-16; count both and make the threshold a review flag, not a server rejection.
  n=len(v); units=len(v.encode('utf-16-le',errors='surrogatepass'))//2
  inventory[path]={'code_points':n,'utf16_units':units}
  if cap is not None and max(n,units)>cap:add('source_limit',path,message=f'Exceeds source-reported limit {cap}; verify current editor counting.')
 def array(d,k,p,cap=None,strings=False):
  if k not in d:return []
  v=d[k];path=p+k
  if not isinstance(v,list):add('type',path,'blocking','Expected array.');return []
  inventory[path]={'items':len(v)}
  if cap is not None and len(v)>cap:add('source_limit',path,message=f'Exceeds source-reported count {cap}.')
  if strings and any(not isinstance(x,str) for x in v):add('type',path,'blocking','Expected text items.')
  return v
 def fields(d,caps,p):
  for k,cap in caps.items():text(d,k,p,cap,nullable=k in ('description','personality','systemPrompt','postHistoryInstructions','characterNote'))
 def object_(d,k,p):
  v=d.get(k)
  if v is None:return {}
  if not isinstance(v,dict):add('type',p+k,'blocking','Expected object.');return {}
  return v
 def name(d,p):
  if not isinstance(d.get('name'),str) or not d['name'].strip():add('name',p+'name','blocking','Nonempty name required for authoring.')
 def rating(d,p):
  if 'contentRating' in d and d['contentRating'] not in ('limited','limitless'):add('rating',p+'contentRating','blocking','Expected limited or limitless.')
 def media(d,k,p):
  v=d.get(k)
  if v is not None and v!='' and (not isinstance(v,str) or not v.strip().lower().startswith(('http://','https://'))):add('media_reference',p+k,message='Expected hosted HTTP(S) URL; media files remain separate. Verify current field.')
 def agency(v,p):
  if isinstance(v,str) and detect_player_agency(v,'first_message'):add('agency',p,message='Inspect opening for imposed player agency; heuristic, not a score deduction.')
 def integer(d,k,p,lo=None,hi=None,nullable=False):
  if k not in d:return
  v=d[k]
  if v is None and nullable:return
  if type(v) is not int or (lo is not None and v<lo) or (hi is not None and v>hi):add('numeric',p+k,'blocking','Invalid integer or source-reported range.')
 if not isinstance(data,dict):add('schema','schema','blocking');return finish()
 kind=data.get('schema')
 if not isinstance(kind,str) or kind not in SCHEMAS:kind=None;add('schema','schema','blocking','Unknown native format; cross-platform adaptation belongs to Bridge.');return finish()
 if type(data.get('schema_version')) is not int or data['schema_version']!=1:add('schema_version','schema_version','blocking');return finish()
 wrapper=SCHEMAS[kind];d=data if wrapper is None else data.get(wrapper);p='' if wrapper is None else wrapper+'.'
 if not isinstance(d,dict):add('wrapper',wrapper or '$','blocking');return finish()
 name(d,p)
 if wrapper=='avatar':
  fields(d,CHAR_CAPS,p);rating(d,p);array(d,'tags',p,80,True);array(d,'gallery',p,8);array(d,'storyVisuals',p,50)
  note=d.get('characterNote')
  if isinstance(note,dict):text(note,'text',p+'characterNote.',4000);
  elif isinstance(note,str):
   add('legacy_note',p+'characterNote',message='Current export uses an object; retain legacy text.');text(d,'characterNote',p,4000)
  elif note is not None:add('type',p+'characterNote','blocking','Expected object or historical text.')
  sec=object_(d,'definitionSections',p);fields(sec,SECTIONS,p+'definitionSections.')
  text(d,'exampleDialogue',p,nullable=True)
  agency(d.get('greeting'),p+'greeting');agency(d.get('greetingSetup'),p+'greetingSetup')
  for i,v in enumerate(array(d,'firstMessages',p)):
   q=p+f'firstMessages.{i}'
   if isinstance(v,str):add('legacy_opener',q,message='Older Forge sample uses a string; captured code uses text/setup object. Verify before import.');agency(v,q)
   elif isinstance(v,dict):
    if not isinstance(v.get('text'),str):add('type',q+'.text','blocking')
    text(v,'text',q+'.',80000);text(v,'setup',q+'.',4000,nullable=True);agency(v.get('text'),q+'.text');agency(v.get('setup'),q+'.setup')
   else:add('type',q,'blocking')
  if 'age' in d and d['age'] is not None and not isinstance(d['age'],str):add('age_representation',p+'age',message='Forge examples use strings or null; verify actual current field.')
  if 'gender' in d and d['gender'] not in ('male','female','non-binary',None):add('gender_representation',p+'gender',message='Verify editor option; archived examples differ.')
  object_(d,'creatorControls',p)
  for k in ('imageUrl','soundcloudUrl'):media(d,k,p)
  director=object_(d,'relationshipDirector',p)
  f.extend(audit_director(director,p+'relationshipDirector'))
  for i,v in enumerate(array(director,'bands',p+'relationshipDirector.')):
   if isinstance(v,dict):fields(v,{'label':40,'guidance':500,'icon':12},p+f'relationshipDirector.bands.{i}.')
 elif wrapper=='persona':
  for k,cap in PERSONA_CAPS.items():text(d,k,p,cap)
  text(d,'pronouns',p);media(d,'image_url',p)
  if isinstance(d.get('pronouns'),str) and d['pronouns'] not in PERSONA_PRONOUNS:add('persona_pronouns',p+'pronouns',message='Not a captured editor option; preserve identity and verify manually.')
  if isinstance(d.get('image_url'),str) and len(d['image_url'].encode('utf-16-le',errors='surrogatepass'))//2>2048:add('source_limit',p+'image_url',message='Captured importer truncates hosted media URLs to 2048 UTF-16 units; verify manually.')
  if 'anythingElse' in d:add('non_export_metadata',p+'anythingElse',message='Captured persona import reads details, not this alias; preserve source and inspect.')
  for k in ('id','user_id','is_default','assignedAvatars','created_at','updated_at'):
   if k in d:add('non_export_metadata',p+k,message='Excluded by captured native export.')
 elif wrapper=='world':
  if 'enforcePersonas' in d and type(d['enforcePersonas']) is not bool:add('type',p+'enforcePersonas','blocking','Expected boolean; captured exporter checks true exactly.')
  fields(d,WORLD_CAPS,p);text(d,'groupScenario',p);rating(d,p);array(d,'tags',p,80,True);array(d,'storyVisuals',p,100);array(d,'lorebookIds',p,strings=True)
  for k in ('coverUrl','coverVideoUrl','soundcloudUrl'):media(d,k,p)
  if 'navigationMode' in d and d['navigationMode'] not in ('connected','freeform'):add('navigation_mode',p+'navigationMode',message='Captured exporter normalizes to connected/freeform.')
  rooms=array(d,'rooms',p,6);cast=array(d,'cast',p,12);named=0;complete=0;linked=0
  # The current editor counts chapters and endings together. The captured exporter
  # recursively passes through chapters; nested containers are not fully documented.
  if isinstance(d.get('chapters'),list):
   array(d,'chapters',p,40);f.extend(audit_native_chapters(d['chapters'],p+'chapters'))
  elif 'chapters' in d and d['chapters'] is not None:add('chapter_count_unverified',p+'chapters',message='Current UI limit is 40 including endings; exact nested JSON shape is not verified. Count in editor.')
  if 'endings' in d:add('chapter_count_unverified',p+'endings',message='Separate native endings key not established; verify combined count and round-trip preservation.')
  for i,v in enumerate(rooms):
   q=p+f'rooms.{i}.'
   if not isinstance(v,dict):add('type',q,'blocking');continue
   if 'startsOpen' in v and type(v['startsOpen']) is not bool:add('type',q+'startsOpen','blocking','Expected boolean; captured exporter checks false exactly.')
   if 'unlockWhen' in v and not isinstance(v['unlockWhen'],dict):add('type',q+'unlockWhen','blocking','Expected object; gate semantics unverified.')
   fields(v,{'name':80,'description':600},q);text(v,'intro',q);agency(v.get('intro'),q+'intro')
   if isinstance(v.get('name'),str) and v['name'].strip():named+=1
   for k in ('imageUrl','videoUrl'):media(v,k,q)
   if not v.get('imageUrl') and not v.get('videoUrl'):add('publication_backdrop',q,message='Source-reported publication condition: room needs a backdrop.')
  for i,v in enumerate(cast):
   q=p+f'cast.{i}.'
   if not isinstance(v,dict):add('type',q,'blocking');continue
   fields(v,{'name':60,'bio':300},q);text(v,'personality',q);text(v,'greeting',q);array(v,'roomIds',q,strings=True);agency(v.get('greeting'),q+'greeting')
   if all(isinstance(v.get(k),str) and v[k].strip() for k in ('name','bio','personality','greeting')):complete+=1
   elif isinstance(v.get('existingAvatarId'),str) and v['existingAvatarId'].strip():linked+=1
  from .world_workflow import audit_world_links
  links=audit_world_links(d);f.extend(links['findings']);inventory['world.links']=links['inventory']
  if named<2:add('publication_room_count',p+'rooms',message='Historical publication condition: at least two named rooms; not reconfirmed in latest transcription.')
  if len(cast)<2:add('publication_cast_count',p+'cast',message='Current editor reports a minimum of two characters; draft may be incomplete.')
  elif complete<2:add('publication_cast_completeness',p+'cast',message='Historical complete-character condition; linked characters may keep details on their own pages. Verify completeness in editor.')
  inventory['world.cast_completeness']={'compact_fields_populated':complete,'linked_refs_without_all_compact_fields':linked}
 elif wrapper is None:
  fields(d,LORE_CAPS,p)
  for k in ('scan_depth','token_budget','min_activations','max_recursion_steps'):integer(d,k,p,nullable=True)
  for k in ('cover','tags','content_warning','is_public','forge_metadata','characterIds','worldIds'):
   if k in d:add('non_export_metadata',k,message='Not emitted by captured lorebook export; retain original, verify import handling.')
  if 'entries' not in d:add('entries','entries','blocking')
  for i,v in enumerate(array(d,'entries',p)):
   q=f'entries.{i}.'
   if not isinstance(v,dict):add('type',q,'blocking');continue
   for k in ('title','content'):
    if not isinstance(v.get(k),str):add('type',q+k,'blocking','Expected text.')
   if v.get('contentKind')=='script':f.extend(audit_script(v,q.rstrip('.')))
   text(v,'chapter',q,nullable=True);array(v,'keys',q,strings=True)
   sec=object_(v,'secondary',q)
   for k in ('any','all','none','notAll'):array(sec,k,q+'secondary.',strings=True)
   integer(v,'probability',q,0,100);integer(v,'minMessages',q,0);integer(v,'maxMessages',q,nullable=True)
   if 'priority' in v and (type(v['priority']) is not int or not 1<=v['priority']<=5):add('priority_convention',q+'priority',message='Outside source-reported 1–5 convention; verify.')
   if v.get('activation') not in ('auto','constant','keyword','always'):add('activation_unverified',q+'activation',message='Not among observed Forge values; runtime semantics unverified.')
   if 'enabled' in v and type(v['enabled']) is not bool:add('type',q+'enabled','blocking')
   for k in sorted(set(v)-LORE_FIELDS):add('unknown_entry_field',q+k,message='Preserve source; not in observed entry baseline.')
 return finish()
