"""Local editor worksheets, never platform import files."""
from copy import deepcopy
COMMON={'title','premise','setting','style','history','player_role','cast','locations','objects','openings','examples','instructions','tags','publication'}
PROFILES={('dreamgen','scenario'):COMMON|{'mode'},('fictionlab','scenario'):COMMON|{'story_cards','memory_plan'},('wyvern','character'):COMMON|{'character_name','description','personality'},('wyvern','character_scenario'):COMMON|{'slots','world_lore'},('wyvern','world'):COMMON|{'start_location','world_lore','travel_plan'},('wyvern','storyengine'):{'title','host_mode','purpose','state_contract','scripts','commands','rules','test_cases'}}
for _target in ('spicychat','moescape','crushon','animegf','charsnap','tipsy','aicharactercards','caveduck','xchar','muahai'):
 PROFILES[_target,'character']=COMMON|{'character_name','description','personality','lorebook_plan'}
for _target in ('spicychat','moescape','caveduck'):
 PROFILES[_target,'lorebook']={'title','entries','activation_plan','publication'}
PROFILES['moescape','persona']={'title','description'}
PROFILES['moescape','preset']={'title','purpose','instructions','test_cases'}
PROFILES['animegf','character']|={'lore','tagline','visibility'}
PROFILES['charsnap','character']|={'formatting','visibility'}
PROFILES['tipsy','character']|={'background','character_type','visibility','classification'}
PROFILES['aicharactercards','character']|={'submission_plan','image_plan','rights_review'}
PROFILES['caveduck','character']|={'secret','world_title','production_type','persona_guides','variable_plan','visibility'}
PROFILES['caveduck','world']={'title','setting'}
PROFILES['xchar','character']|={'definition','response_settings','voice','memory_plan','visibility'}
PROFILES['xchar','persona']={'title','description'}
PROFILES['muahai','character']|={'look_like','core_data','texting_style','visibility'}
PROFILES['muahai','xcard']={'title','core_data','look_like'}
LISTS={'persona_guides','openings','examples','tags','test_cases','slots','story_cards','world_lore','scripts','commands','rules','cast','locations','objects'}
REVIEW={'creator_notes','system_prompt','post_history_instructions','creator','character_version','tags','extensions','mes_example'}
def _text(v):
 if not isinstance(v,str):raise ValueError('Expected text')
 v.encode('utf-8');return v

def validate_draft(d):
 if not isinstance(d,dict) or set(d)!={'schema','target','kind','sections','review_only'} or d['schema']!='rp-aice.editor-draft/v1':raise ValueError('Expected local editor draft envelope')
 t,k=d['target'],d['kind'];s=d['sections'];r=d['review_only']
 if not isinstance(t,str) or not isinstance(k,str) or (t,k) not in PROFILES or not isinstance(s,dict) or set(s)-PROFILES[t,k]:raise ValueError('Unsupported target, kind or section')
 if not isinstance(r,dict) or set(r)-REVIEW:raise ValueError('Unexpected review metadata')
 for key,v in r.items():
  if key=='extensions':
   if v!={}:raise ValueError('Unsupported extensions')
  elif key=='tags':
   if not isinstance(v,list):raise ValueError('Expected tags')
   for x in v:_text(x)
  else:_text(v)
 for key,v in s.items():
  if key=='entries' and k=='lorebook':
   if not isinstance(v,list):raise ValueError('Expected entries list')
   if t=='caveduck' and len(v)>100:raise ValueError('Caveduck: at most 100 registered lore entries')
   if t=='spicychat' and len(v)>5000:raise ValueError('SpicyChat: at most 5000 entries')
   for e in v:
    if not isinstance(e,dict) or set(e)!={'name','keywords','content'} or not _text(e['name']).strip() or not _text(e['content']).strip():raise ValueError('Expected named lore entry with content')
    keys=e['keywords']
    if not isinstance(keys,list) or not keys or any(not _text(x).strip() for x in keys) or len(set(keys))!=len(keys):raise ValueError('Unique nonblank keywords required')
    if t=='caveduck' and any('|' in x for x in keys):raise ValueError('Caveduck uses pipe as keyword separator; literal pipe is ambiguous')
    if t=='spicychat' and len(e['content'].encode('utf-16-le'))//2>1000:raise ValueError('SpicyChat content exceeds conservative 1000-character bound')
  elif key in LISTS:
   if not isinstance(v,list) or any(not _text(x).strip() for x in v):raise ValueError('Expected nonblank string list: '+key)
  else:_text(v)
 if t=='tipsy' and 'character_type' in s and s['character_type'] not in ('single','multi'):raise ValueError('Choose single or multi character explicitly')
 if not s.get('title','').strip():raise ValueError('Title required')
 if t=='caveduck':
  def bound(value,maximum,label):
   if len(value.encode('utf-16-le'))//2>maximum:raise ValueError('Caveduck '+label+' exceeds conservative '+str(maximum)+'-character bound')
  if k=='character':
   bound(s.get('character_name',s['title']),50,'name')
   bound('\n'.join(x for x in (s.get('description',''),s.get('personality','')) if x),10000,'combined description')
   bound(s.get('premise',''),10000,'world description');bound(s.get('world_title',''),60,'world title');bound(s.get('secret',''),10000,'secret');bound(s.get('publication',''),15000,'public description')
   if len(s.get('openings',[]))>3:raise ValueError('Caveduck: at most three episodes; select explicitly and preserve source')
   for opening in s.get('openings',[]):bound(opening,10000,'episode')
   if s.get('production_type','roleplay') not in ('roleplay','simulator'):raise ValueError('Caveduck: choose roleplay or simulator')
   if len(s.get('persona_guides',[]))>len(s.get('openings',[])):raise ValueError('At most one persona guide per episode')
   for guide in s.get('persona_guides',[]):bound(guide,300,'persona guide')
  elif k=='world':
   bound(s['title'],60,'world title');bound(s.get('setting',''),10000,'world description')
 if t=='caveduck' and k=='world':
  if not s.get('setting','').strip():raise ValueError('World description required')
 elif k=='xcard':
  if not s.get('core_data','').strip():raise ValueError('Core Data required')
 elif k=='lorebook':
  if not s.get('entries') or not s.get('activation_plan','').strip():raise ValueError('Lorebook needs entries and activation plan')
 elif k=='persona':
  if not s.get('description','').strip():raise ValueError('Persona description required')
 elif k=='preset':
  if not s.get('purpose','').strip() or not s.get('test_cases'):raise ValueError('Preset needs purpose and tests')
 elif k=='storyengine':
  if s.get('host_mode') not in ('world','character','both') or not s.get('purpose','').strip() or not s.get('state_contract','').strip() or not s.get('test_cases'):raise ValueError('Engine requires host mode, purpose, state contract and tests')
 else:
  if not s.get('openings'):raise ValueError('At least one opening required by worksheet profile')
  if k=='character':
   if not (s.get('description','').strip() or s.get('personality','').strip() or (t=='xchar' and s.get('definition','').strip())):raise ValueError('Character core required')
  elif not (s.get('premise','').strip() or s.get('cast')):raise ValueError('Premise or cast required')
  if t=='fictionlab' and s.get('player_role') not in ('character','director'):raise ValueError('Explicit player role required')
  if t=='dreamgen' and s.get('mode') not in ('roleplay','story'):raise ValueError('Explicit mode required')
  if t=='fictionlab' and len(s.get('tags',[]))>5:raise ValueError('At most five proposed tags; verify dropdown availability')
  if len(set(s.get('tags',[])))!=len(s.get('tags',[])):raise ValueError('Duplicate tags')
 return deepcopy(d)

def new_draft(target,kind,sections,review_only=None):
 return validate_draft({'schema':'rp-aice.editor-draft/v1','target':target,'kind':kind,'sections':sections,'review_only':{} if review_only is None else review_only})

def context_inventory(d):
 """Inventory stored Xchar character/persona text, not native prompt or memory."""
 d=validate_draft(d)
 if d['target']!='xchar' or d['kind'] not in ('character','persona'):
  raise ValueError('Xchar character or persona worksheet required')
 categories={'definition':'definition','description':'persona' if d['kind']=='persona' else 'profile_candidate',
             'publication':'public_presentation','tags':'public_presentation',
             'title':'identity_label','character_name':'identity_label','visibility':'configuration',
             'response_settings':'configuration','voice':'configuration','memory_plan':'memory_plan',
             'openings':'opening_variants','examples':'examples','lorebook_plan':'lore_plan'}
 groups={k:{'characters':0,'utf8_bytes':0} for k in sorted(set(categories.values())|{'persona','profile_candidate','authoring_source','review_only'})}
 total={'characters':0,'utf8_bytes':0}
 fields={}; exact={}; normalized={}; variants=[]
 for area in ('sections','review_only'):
  for key,raw in sorted(d[area].items()):
   category='review_only' if area=='review_only' else categories.get(key,'authoring_source')
   for index,value in (enumerate(raw) if isinstance(raw,list) else [(None,raw)]):
    if not isinstance(value,str):continue  # validated empty extensions map
    path=area+'.'+key+('['+str(index)+']' if index is not None else '')
    size={'characters':len(value),'utf8_bytes':len(value.encode('utf-8'))}
    fields[path]={'group':category,**size}
    for unit,count in size.items():
     groups[category][unit]+=count
     total[unit]+=count
    if area=='sections' and key=='openings':
     variants.append({'index':index,**size})
    if value.strip():
     exact.setdefault(value,[]).append(path)
     normalized.setdefault(' '.join(value.split()).casefold(),[]).append((value,path))
 return {'scope':'stored local worksheet text; not native context or live memory',
         'native_verified':False,'native_token_count':None,'native_context_limit':None,
         'native_memory_scope':None,'kind':d['kind'],'selected_opening':None,
         'stored_text':total,'groups':groups,'fields':fields,'opening_variants':variants,
         'exact_duplicates':sorted(sorted(paths) for paths in exact.values() if len(paths)>1),
         'normalized_matches':sorted(sorted(path for _,path in rows) for rows in normalized.values()
                                     if len({value for value,_ in rows})>1)}
