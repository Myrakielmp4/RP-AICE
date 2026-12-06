"""Inspection and same-format revision of three user-witnessed Agnai JSON forms.
No claim of universal schema or native import success. Never run card contents.
"""
from copy import deepcopy
import json
NATIVE={'name':'name','creator_notes':'description','scenario':'scenario','appearance_prompt':'appearance','greeting':'greeting','example_dialogue':'sampleChat','system_prompt':'systemPrompt','post_history':'postHistoryInstructions','prefill':'prefill','depth_prompt':'insert','alternate_greetings':'alternateGreetings','tags':'tags','creator':'creator','character_version':'characterVersion'}
LEGACY={'name':'char_name','character_core':'char_persona','scenario':'world_scenario','greeting':'char_greeting','example_dialogue':'example_dialogue'}
V2={'name':'name','character_core':'description','personality_extra':'personality','scenario':'scenario','greeting':'first_mes','example_dialogue':'mes_example','creator_notes':'creator_notes','system_prompt':'system_prompt','post_history':'post_history_instructions','alternate_greetings':'alternate_greetings','tags':'tags','creator':'creator','character_version':'character_version'}
MIRRORS=('name','first_mes','scenario','description','personality','mes_example')

def req(ok,msg):
 if not ok: raise ValueError(msg)

def _get(obj,path):
 for key in path:
  if not isinstance(obj,dict) or key not in obj:return False,None
  obj=obj[key]
 return True,obj

def _set(obj,path,value):
 for key in path[:-1]:obj=obj[key]
 obj[path[-1]]=deepcopy(value)

def _ptr(path):return '/'+ '/'.join(path)

def _validate(k,v):
 if k in ('alternate_greetings','tags'):
  req(type(v) is list and all(type(x) is str for x in v),k+': expected string list')
 elif k=='depth_prompt':
  req(type(v) is dict and type(v.get('prompt')) is str and type(v.get('depth')) is int and v['depth']>=0,k+': expected prompt and nonnegative integer depth')
 else:req(type(v) is str,k+': expected text')

def _persona_path(c,p):
 found,persona=_get(c,p)
 if not found:return None
 req(type(persona) is dict,'persona must be an object')
 if persona.get('kind')!='text':return None
 found,lines=_get(persona,('attributes','text'))
 req(found and type(lines) is list and all(type(x) is str for x in lines),'Unsupported text persona shape')
 # Multiple strings may have unknown joining semantics; preserve rather than flatten.
 return p+('attributes','text') if len(lines)==1 else None

def _profile(c):
 req(type(c) is dict,'Expected card object');req(len(json.dumps(c,ensure_ascii=False,allow_nan=False).encode())<=8*1024*1024,'Local input bound 8 MiB')
 markers=[c.get('kind')=='character','char_name' in c,c.get('spec')=='chara_card_v2']
 req(sum(markers)==1,'Unknown or ambiguous card format')
 conflicts=[];warnings=[];paths={}
 if markers[0]:
  kind='agnai-native';paths={k:[(v,)] for k,v in NATIVE.items() if v in c};p=_persona_path(c,('persona',))
  if p: paths['character_core']=[p]
  else:warnings.append('Persona not witnessed single-string text schema; inspect separately; no flattening.')
 elif markers[1]:
  kind='agnai-legacy';paths={k:[(v,)] for k,v in LEGACY.items() if v in c}
 else:
  req(c.get('spec_version')=='2.0' and type(c.get('data')) is dict,'Expected V2 envelope');d=c['data'];ext=d.get('extensions',{});req(type(ext) is dict,'Extensions must be an object');a=ext.get('agnai');req(a is None or type(a) is dict,'Agnai extension must be an object')
  kind='agnai-v2' if a is not None or any(k in c for k in MIRRORS) else 'portable-v2'
  paths={k:[('data',v)] for k,v in V2.items() if v in d}
  for k in MIRRORS:
   if k in c:
    if k not in d or c[k]!=d[k]:conflicts.append({'code':'mirror-disagreement','paths':['/'+k,'/data/'+k]})
    elif k in V2.values(): paths[next(x for x,v in V2.items() if v==k)].append((k,))
  if 'depth_prompt' in ext:paths['depth_prompt']=[('data','extensions','depth_prompt')]
  if a is not None:
   if 'appearance' in a:paths['appearance_prompt']=[('data','extensions','agnai','appearance')]
   p=_persona_path(c,('data','extensions','agnai','persona'))
   if p:
    core=_get(c,p)[1][0]
    if d.get('description')!=core:conflicts.append({'code':'persona-description-disagreement','paths':['/data/description',_ptr(p)]})
    if type(d.get('personality','')) is not str:raise ValueError('personality must be text')
    if d.get('personality','').strip():warnings.append('Nonempty V2 personality alongside Agnai persona: review actual precedence; do not merge automatically.')
    if 'character_core' in paths:paths['character_core'].append(p)
   elif 'persona' in a:
    paths.pop('character_core',None);warnings.append('Opaque or multi-string Agnai persona; preserve all representations; review manually.')
  if kind=='portable-v2':warnings.append('Standard V2 is not evidence of Agnai-native persona precedence.')
 req('name' in paths,'Missing name')
 fields={}
 for k,ps in paths.items():
  v=_get(c,ps[0])[1]
  if ps[0][-2:]==('attributes','text'):v=v[0]
  _validate(k,v);fields[k]=deepcopy(v)
 return kind,fields,paths,conflicts,warnings

def inspect_character(c):
 kind,fields,paths,conflicts,warnings=_profile(c)
 return {'format':kind,'fields':fields,'locations':{k:[_ptr(p) for p in ps] for k,ps in paths.items()},'conflicts':conflicts,'warnings':warnings,'native_verified':False,'scope':'witnessed structure only; unmapped fields remain in source'}

def revise_character(c,changes):
 kind,fields,paths,conflicts,warnings=_profile(c)
 req(not conflicts,'Conflicting representations; resolve against original and readback before editing')
 req(type(changes) is dict and set(changes)<=set(paths),'Cannot insert absent or unsupported fields via same-format revision')
 for k,v in changes.items():_validate(k,v)
 if kind=='agnai-v2' and 'character_core' in changes and fields.get('personality_extra','').strip():raise ValueError('Nonempty personality and Agnai core require manual semantic resolution')
 if kind=='agnai-v2' and 'personality_extra' in changes and _get(c,('data','extensions','agnai','persona'))[0]:
  before=fields['personality_extra'];after=changes['personality_extra']
  req(before==after or not (before.strip() or after.strip()),'Changing nonempty V2 personality alongside Agnai persona requires manual semantic resolution')
 out=deepcopy(c)
 for k,v in changes.items():
  for p in paths[k]:
   if k=='depth_prompt':
    prior=_get(out,p)[1]
    for key in set(v)-{'prompt','depth'}:
     req(key in prior and json.dumps(v[key],sort_keys=True,allow_nan=False)==json.dumps(prior[key],sort_keys=True,allow_nan=False),'Cannot insert or edit unmapped depth prompt metadata: '+key)
    _set(out,p,{**prior,'prompt':v['prompt'],'depth':v['depth']})
   else:_set(out,p,[v] if p[-2:]==('attributes','text') else v)
 req(not inspect_character(out)['conflicts'],'Revision produced disagreement')
 return out

def review_profile(request):
 req(type(request) is dict and 'card' in request,'Expected card request');return inspect_character(request['card'])

def revise_profile(request):
 req(type(request) is dict and set(request)=={'card','changes'},'Expected card and explicit field changes');return revise_character(request['card'],request['changes'])
