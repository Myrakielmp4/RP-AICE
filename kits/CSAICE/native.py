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


# CharSnap-specific manual editor plan, not an import schema.
# Official guides describe limits in characters; UTF-16 is a conservative
# local check, not an assertion about the native counter.
def _cs_object(value,required,optional=()):
 if not isinstance(value,dict) or not set(required)<=set(value)<=set(required)|set(optional):
  raise ValueError('Missing or unsupported CharSnap planning fields; retain original source')

def _cs_nonblank(value):
 if not _text(value).strip():raise ValueError('Expected nonblank text')
 return value

def _cs_volume(values):
 rows=list(values)
 return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),
         'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows),
         'body_utf16_units':sum(len(v.encode('utf-16-le'))//2 for v in rows)}

def plan_charsnap(req):
 _cs_object(req,('draft','selected_opening','books','creator_books'),('player_book','private_markers'))
 d=validate_draft(req['draft'])
 if (d['target'],d['kind'])!=('charsnap','character'):raise ValueError('Expected CharSnap character; use Bridge for conversions')
 s=d['sections'];r=d['review_only'];openings=s['openings'];i=req['selected_opening']
 if type(i) is not int or not 0<=i<len(openings):raise ValueError('Choose independent opening')
 books=req['books'];creator=req['creator_books'];player=req.get('player_book')
 if not isinstance(books,dict):raise ValueError('Expected books keyed by explicit local identifiers')
 for k in books:_cs_nonblank(k)
 if not isinstance(creator,list) or len(creator)>3 or any(not isinstance(k,str) or k not in books for k in creator) or len(set(creator))!=len(creator):
  raise ValueError('Choose at most three distinct known creator books')
 if player is not None and (not isinstance(player,str) or player not in books or player in creator):
  raise ValueError('Optional player book must be a distinct known source, not a fourth creator slot')
 assigned=set(creator)|({player} if player is not None else set())
 source_findings=[];blockers=[]
 def finding(k,code):
  source_findings.append(code)
  if k in assigned:blockers.append(code)
 for k,b in books.items():
  _cs_object(b,('name','entries'));_cs_nonblank(b['name'])
  if not isinstance(b['entries'],list):raise ValueError('Expected entry list')
  if not 1<=len(b['entries'])<=200:finding(k,k+':entry_count')
  for j,e in enumerate(b['entries']):
   _cs_object(e,('name','triggers','description'),('type','trigger_condition'))
   _cs_nonblank(e['name']);_cs_nonblank(e['description'])
   triggers=e['triggers']
   if not isinstance(triggers,list) or not triggers:raise ValueError('At least one trigger required')
   for t in triggers:_cs_nonblank(t)
   if 'type' in e and e['type'] not in ('Character','Location','PlotEvent','Item','Other'):
    raise ValueError('Unknown documented Entry Type')
   if _cs_volume([e['description']])['body_utf16_units']>1500:finding(k,f'{k}/{j}:description_length')
   if 'trigger_condition' in e and _text(e['trigger_condition']).strip():
    finding(k,f'{k}/{j}:trigger_condition_unverified')
 fields={'name':s.get('character_name',''),'description':s.get('description',''),
         'personality':s.get('personality',''),'scenario':s.get('premise',''),
         'first_message':openings[i],'example_messages':deepcopy(s.get('examples',[])),
         'creator_memo':s.get('publication',''),'visibility':s.get('visibility','')}
 if not fields['name'].strip():blockers.append('character_name')
 if fields['visibility'].strip().casefold() not in ('public','private'):blockers.append('visibility_review')
 direct={'character_name','description','personality','premise','openings','examples','publication','visibility'}
 unplaced=sorted(k for k in s if k not in direct and s[k])
 review=['actual_editor_and_picture','free_entitlement_and_association','complete_source_conservation',
         'variant_and_opening_placement','scenario_and_example_temporality','classification_and_public_fields',
         'actual_trigger_behavior_and_prompt_budget']
 if any(not e.startswith('{{char}}: ') for e in fields['example_messages']) or r.get('mes_example','').strip():
  review.append('example_format_review')
 if unplaced or any(r.values()):review.append('unplaced_source_review')
 markers=req.get('private_markers',[])
 if not isinstance(markers,list):raise ValueError('Expected explicit private marker list')
 for m in markers:_cs_nonblank(m)
 private=[]
 def visit(v,path):
  if isinstance(v,str):
   if any(m.casefold() in v.casefold() for m in markers):private.append(path)
  elif isinstance(v,list):
   for j,x in enumerate(v):visit(x,path+'/'+str(j))
  elif isinstance(v,dict):
   for k,x in v.items():visit(x,path+'/'+k)
 for k,v in fields.items():visit(v,k)
 for j,v in enumerate(openings):
  if j!=i:visit(v,'alternative_openings/'+str(j))
 for k in books:
  if k not in assigned:continue
  b=books[k];visit(b['name'],'books/'+k+'/name')
  for j,e in enumerate(b['entries']):visit(e,f'books/{k}/{j}')
 def book_volume(ids):
  return _cs_volume(e['description'] for k in ids for e in books[k]['entries'])
 unused=[k for k in books if k not in assigned]
 permanent=[fields['description'],fields['personality']]
 temporary=[fields['scenario'],fields['first_message'],*fields['example_messages']]
 inventory={'stored_books':book_volume(books),'creator':book_volume(creator),
            'optional_player':book_volume([player] if player is not None else []),
            'unassigned':book_volume(unused),'permanent':_cs_volume(permanent),
            'selected_temporary':_cs_volume(temporary),
            'opening_volumes':[_cs_volume([v]) for v in openings],
            'selected':None,'documented_simultaneous_entry_limit':25,
            'scope':'Original body lengths and declared attachment scope only; no native selection, order, matching or token measurement'}
 return {'editor_fields':fields,'source_draft':d,'alternative_openings':[v for j,v in enumerate(openings) if j!=i],
         'creator_books':list(creator),'player_book':player,'unassigned_books':unused,
         'source_books':deepcopy(books),'unplaced_sections':unplaced,'review_only':deepcopy(r),
         'source_findings':source_findings,'delivery_blockers':blockers,'private_marker_fields':private,
         'publication_blocked_by_markers':bool(private),'review_required':review,
         'context_inventory':inventory,'native_verified':False,'native_free_fit':None,'complete_prompt_budget':False,
         'scope':'Manual field and attachment proposal; source-only books and alternate openings are not deployed; all findings require review before delivery'}
