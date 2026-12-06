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
 if t=='tipsy' and 'character_type' in s and s['character_type'] not in ('single','multi'):raise ValueError('Choose single or multi character explicitly')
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
   if not (s.get('description','').strip() or s.get('personality','').strip()):raise ValueError('Character core required')
  elif not (s.get('premise','').strip() or s.get('cast')):raise ValueError('Premise or cast required')
  if t=='fictionlab' and s.get('player_role') not in ('character','director'):raise ValueError('Explicit player role required')
  if t=='dreamgen' and s.get('mode') not in ('roleplay','story'):raise ValueError('Explicit mode required')
  if t=='fictionlab' and len(s.get('tags',[]))>5:raise ValueError('At most five proposed tags; verify dropdown availability')
  if len(set(s.get('tags',[])))!=len(s.get('tags',[])):raise ValueError('Duplicate tags')
 return deepcopy(d)

def new_draft(target,kind,sections,review_only=None):
 return validate_draft({'schema':'rp-aice.editor-draft/v1','target':target,'kind':kind,'sections':sections,'review_only':{} if review_only is None else review_only})


# anime.gf Studio transfer: local editorial placement, not a native JSON schema.
def _studio_volume(values):
 rows=list(values)
 chars=sum(len(v) for v in rows)
 return {'body_chars':chars,'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows),
         'body_utf16_units':sum(len(v.encode('utf-16-le'))//2 for v in rows),
         'estimated_tokens':(chars+3)//4}

def plan_studio(req):
 required={'draft','selected_opening'}
 if type(req) is not dict or not required<=set(req)<=required|{'placements','private_markers'}:
  raise ValueError('Expected draft, selected_opening and optional placements/private_markers')
 d=validate_draft(req['draft'])
 if (d['target'],d['kind'])!=('animegf','character'):raise ValueError('Expected anime.gf character; use Bridge for conversions')
 s=d['sections'];r=d['review_only'];openings=s['openings'];index=req['selected_opening']
 if type(index) is not int or not 0<=index<len(openings):raise ValueError('Select a valid independent opening')
 visibility={'private':'Private','public':'Public','unlisted':'Unlisted'}.get(s.get('visibility','').strip().casefold(),'')
 def combine(values):return '\n\n'.join(v for v in values if v)
 fields={'title':s['title'],'name':s.get('character_name',''),
         'description':combine(s[k] for k in ('description','personality') if k in s),
         'greeting':openings[index],'alternate_greetings':[v for i,v in enumerate(openings) if i!=index],
         'lore':s.get('lore',''),'message_examples':deepcopy(s.get('examples',[])),
         'tagline':s.get('tagline',''),'tags':deepcopy(s.get('tags',[])),'visibility':visibility}
 direct={'title','character_name','description','personality','openings','lore','examples','tagline','tags','visibility'}
 transferable={'premise','setting','style','history','player_role','cast','locations','objects','instructions'}
 sources={k:s[k] for k in sorted(transferable & s.keys()) if s[k]}
 # Instruction position is deliberately not retained by a manual transfer.
 for k in ('system_prompt','post_history_instructions'):
  if r.get(k,'').strip():sources['review_only/'+k]=r[k]
 mapping=req.get('placements',{})
 if type(mapping) is not dict or any(k not in sources or v not in ('description','lore') for k,v in mapping.items()):
  raise ValueError('Explicit placements must refer to supported source sections/instructions and description or lore')
 for k,v in sources.items():
  if k not in mapping:continue
  block='\n'.join(v) if isinstance(v,list) else v
  dest=mapping[k];fields[dest]=combine([fields[dest],block])
 unplaced=sorted(k for k in s if k not in direct and k not in mapping and s[k])
 unplaced_review=sorted(k for k in r if r[k] and 'review_only/'+k not in mapping)
 blockers=[]
 if not fields['name'].strip():blockers.append('character_name')
 if not fields['description'].strip():blockers.append('description')
 if not visibility:blockers.append('visibility')
 # These are literal checks across proposed fields, not privacy certification.
 markers=req.get('private_markers',[])
 if type(markers) is not list or any(not _text(v).strip() for v in markers):raise ValueError('Expected nonblank private markers')
 private_fields=[]
 for k,v in fields.items():
  values=v if isinstance(v,list) else [v]
  if any(m.casefold() in t.casefold() for m in markers for t in values):private_fields.append(k)
 permanent=[fields['name'],fields['description']]
 fixed=permanent+[fields['lore'],*fields['message_examples']]
 inventory={'permanent':_studio_volume(permanent),
            'lore':_studio_volume([fields['lore']]),
            'examples':_studio_volume(fields['message_examples']),
            'opening_totals':[{'source_index':i,**_studio_volume(fixed+[v])} for i,v in enumerate(openings)],
            'selected_opening':index,
            'stored_openings':_studio_volume(openings),
            'scope':'Documented counter components with local character/4 approximation; independent opening totals are editorial comparisons, not native counters or runtime prompt size.'}
 review=['actual_editor_and_avatar','complete_source_conservation','visibility_rating_downloads_and_rights','actual_model_and_free_context']
 if fields['message_examples'] or r.get('mes_example','').strip():review.append('structured_examples_review')
 if unplaced or unplaced_review:review.append('unplaced_source_review')
 if any(k.startswith('review_only/') for k in mapping):review.append('instruction_placement_changed')
 return {'editor_fields':fields,'source_draft':d,'placements':deepcopy(mapping),
         'unplaced_sections':unplaced,'unplaced_review_only':unplaced_review,'review_only':deepcopy(r),
         'delivery_blockers':blockers,'private_marker_fields':private_fields,
         'publication_blocked_by_markers':bool(private_fields),
         'context_inventory':inventory,'review_required':review,
         'native_verified':False,'native_free_fit':None,'complete_prompt_budget':False,
         'scope':'Manual Studio transfer plan. Not a native import file or proof of complete delivery. Unplaced source and structured examples require review.'}
