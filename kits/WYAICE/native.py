"""Local editor worksheets, never platform import files."""
from copy import deepcopy
COMMON={'title','premise','setting','style','history','player_role','cast','locations','objects','openings','examples','instructions','tags','publication'}
PROFILES={('dreamgen','scenario'):COMMON|{'mode'},('fictionlab','scenario'):COMMON|{'story_cards','memory_plan'},('wyvern','character'):COMMON|{'character_name','description','personality'},('wyvern','character_scenario'):COMMON|{'slots','world_lore'},('wyvern','world'):COMMON|{'start_location','world_lore','travel_plan'},('wyvern','storyengine'):{'title','host_mode','purpose','state_contract','scripts','commands','rules','test_cases'}}
LISTS={'openings','examples','tags','test_cases','slots','story_cards','world_lore','scripts','commands','rules','cast','locations','objects'}
REVIEW={'creator_notes','system_prompt','post_history_instructions','creator','character_version','tags','extensions','mes_example'}
def _text(v):
 if not isinstance(v,str):raise ValueError('Expected text')
 v.encode('utf-8');return v

def structured_scenario(s):
 return any(isinstance(v,list) and any(isinstance(x,dict) for x in v) for v in (s.get('slots'),s.get('openings')))

def _nonblank(v):
 if not _text(v).strip():raise ValueError('Expected nonblank text')
 return v

def _scenario_greetings(s):
 slots=s.get('slots');openings=s.get('openings')
 if not all(isinstance(v,list) and v and all(isinstance(x,dict) for x in v) for v in (slots,openings)):
  raise ValueError('Use structured slots and greetings together; preserve legacy text for manual review')
 keys=set()
 for slot in slots:
  if not {'label','key'}<=set(slot) or set(slot)-{'label','key','pool'}:raise ValueError('Unexpected or missing slot field')
  _nonblank(slot['label']);key=_nonblank(slot['key'])
  if key!=key.strip():raise ValueError('Slot key has surrounding whitespace')
  if key in keys:raise ValueError('Duplicate slot key: '+key)
  keys.add(key)
  if 'pool' in slot:_text(slot['pool'])
 for greeting in openings:
  if not {'name','description','messages'}<=set(greeting) or set(greeting)-{'name','description','messages','linked_personas'}:raise ValueError('Unexpected or missing greeting field')
  _nonblank(greeting['name']);_text(greeting['description'])
  messages=greeting['messages']
  if not isinstance(messages,list) or not 1<=len(messages)<=20:raise ValueError('A greeting requires 1–20 ordered messages')
  for message in messages:
   if not isinstance(message,dict) or set(message)!={'sender','content'}:raise ValueError('Expected sender and content for each message')
   if _nonblank(message['sender']) not in keys:raise ValueError('Unknown greeting sender slot: '+message['sender'])
   _nonblank(message['content'])
  if 'linked_personas' in greeting:
   if not isinstance(greeting['linked_personas'],list):raise ValueError('Expected linked persona references')
   for persona in greeting['linked_personas']:_nonblank(persona)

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
 structured=(t,k)==('wyvern','character_scenario') and structured_scenario(s)
 if structured:_scenario_greetings(s)
 for key,v in s.items():
  if structured and key in ('slots','openings'):continue
  if key in LISTS:
   if not isinstance(v,list) or any(not _text(x).strip() for x in v):raise ValueError('Expected nonblank string list: '+key)
  else:_text(v)
 if not s.get('title','').strip():raise ValueError('Title required')
 if k=='storyengine':
  if s.get('host_mode') not in ('world','character','both') or not s.get('purpose','').strip() or not s.get('state_contract','').strip() or not s.get('test_cases'):raise ValueError('Engine requires host mode, purpose, state contract and tests')
 else:
  if not s.get('openings'):raise ValueError('At least one opening required by worksheet profile')
  if k=='character':
   if not (s.get('description','').strip() or s.get('personality','').strip()):raise ValueError('Character core required')
  elif not (s.get('premise','').strip() or s.get('cast')):raise ValueError('Premise or cast required')
  if t=='fictionlab' and s.get('player_role') not in ('character','director'):raise ValueError('Explicit player role required')
  if t=='dreamgen' and s.get('mode') not in ('roleplay','story'):raise ValueError('Explicit mode required')
  if t=='fictionlab' and len(s.get('tags',[]))>5:raise ValueError('At most five proposed tags; verify dropdown availability')
  if len(set(s.get('tags',[])))!=len(s.get('tags',[])):raise ValueError('Duplicate tags')
 return deepcopy(d)

def new_draft(target,kind,sections,review_only=None):
 return validate_draft({'schema':'rp-aice.editor-draft/v1','target':target,'kind':kind,'sections':sections,'review_only':{} if review_only is None else review_only})
