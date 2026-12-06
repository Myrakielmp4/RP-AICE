"""Local editor worksheets, never platform import files."""
from copy import deepcopy
COMMON={'title','premise','setting','style','history','player_role','cast','locations','objects','openings','examples','instructions','tags','publication'}
PROFILES={('dreamgen','scenario'):COMMON|{'mode'},('fictionlab','scenario'):COMMON|{'story_cards','memory_plan'},('wyvern','character'):COMMON|{'character_name','description','personality'},('wyvern','character_scenario'):COMMON|{'slots','world_lore'},('wyvern','world'):COMMON|{'start_location','world_lore','travel_plan'},('wyvern','storyengine'):{'title','host_mode','purpose','state_contract','scripts','commands','rules','test_cases'}}
for _target in ('spicychat','moescape','crushon','animegf','charsnap','tipsy','aicharactercards'):
 PROFILES[_target,'character']=COMMON|{'character_name','description','personality','lorebook_plan'}
for _target in ('spicychat','moescape'):
 PROFILES[_target,'lorebook']={'title','entries','activation_plan','publication'}
PROFILES['moescape','persona']={'title','description'}
PROFILES['moescape','preset']={'title','purpose','instructions','test_cases'}
PROFILES['animegf','character']|={'lore','tagline','visibility'}
PROFILES['charsnap','character']|={'formatting','visibility'}
PROFILES['tipsy','character']|={'background','character_type','visibility','classification'}
PROFILES['aicharactercards','character']|={'submission_plan','image_plan','rights_review'}
LISTS={'openings','examples','tags','test_cases','slots','story_cards','world_lore','scripts','commands','rules','cast','locations','objects'}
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
   if t=='spicychat' and len(v)>5000:raise ValueError('SpicyChat: at most 5000 entries')
   for e in v:
    if not isinstance(e,dict) or set(e)!={'name','keywords','content'} or not _text(e['name']).strip() or not _text(e['content']).strip():raise ValueError('Expected named lore entry with content')
    keys=e['keywords']
    if not isinstance(keys,list) or not keys or any(not _text(x).strip() for x in keys) or len(set(keys))!=len(keys):raise ValueError('Unique nonblank keywords required')
    if t=='spicychat' and len(e['content'].encode('utf-16-le'))//2>1000:raise ValueError('SpicyChat content exceeds conservative 1000-character bound')
  elif key in LISTS:
   if not isinstance(v,list) or any(not _text(x).strip() for x in v):raise ValueError('Expected nonblank string list: '+key)
  else:_text(v)
 if t=='tipsy' and s.get('character_type') not in ('single','multi'):raise ValueError('Choose single or multi character explicitly')
 if not s.get('title','').strip():raise ValueError('Title required')
 if k=='lorebook':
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
   if not (s.get('description','').strip() or s.get('personality','').strip() or (t=='tipsy' and s.get('background','').strip())):raise ValueError('Character core required')
  elif not (s.get('premise','').strip() or s.get('cast')):raise ValueError('Premise or cast required')
  if t=='fictionlab' and s.get('player_role') not in ('character','director'):raise ValueError('Explicit player role required')
  if t=='dreamgen' and s.get('mode') not in ('roleplay','story'):raise ValueError('Explicit mode required')
  if t=='fictionlab' and len(s.get('tags',[]))>5:raise ValueError('At most five proposed tags; verify dropdown availability')
  if len(set(s.get('tags',[])))!=len(s.get('tags',[])):raise ValueError('Duplicate tags')
 return deepcopy(d)

def new_draft(target,kind,sections,review_only=None):
 return validate_draft({'schema':'rp-aice.editor-draft/v1','target':target,'kind':kind,'sections':sections,'review_only':{} if review_only is None else review_only})
