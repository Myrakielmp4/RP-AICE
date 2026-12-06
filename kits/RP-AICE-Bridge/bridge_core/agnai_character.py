"""Reviewed conversion across witnessed Agnai JSON forms and bounded portable V2."""
from copy import deepcopy
from .agnai_character_profiles import inspect_character, req, NATIVE, LEGACY, V2, MIRRORS
from .portable_contract import create,validate
from .reverse import digest
TARGETS={'agnai-native','agnai-legacy','agnai-v2','portable-v2'}
def esc(s):return str(s).replace('~','~0').replace('/','~1')
def leaves(x,p=''):
 if isinstance(x,dict) and x:
  for k,v in x.items():yield from leaves(v,p+'/'+esc(k))
 elif isinstance(x,list) and x:
  for i,v in enumerate(x):yield from leaves(v,p+'/'+str(i))
 else:yield p

def plan_character(r):
 req(type(r) is dict and type(r.get('source')) is dict,'Expected source object');s=r['source'];t=r.get('target');req(type(t) is str and t in TARGETS,'Unsupported target');p=inspect_character(s);f=p['fields'];kind=p['format'];req(not p['conflicts'],'Conflicting source representations; resolve before conversion')
 mapping=[];covered=set();losses=[{'path':'@runtime','reason':'Review destination field interpretation, audience, model/preset and actual import. Native behavior unverified.'}]
 def cover(src,dst):covered.add(src);mapping.append({'source':src,'target':dst})
 def assign(k,dst):
  for src in p['locations'][k]:cover(src,dst)
  return deepcopy(f[k])
 if t==kind:
  c=deepcopy(s);cover('','')
  if t=='portable-v2':validate(c)
 else:
  req('character_core' in f,'Unsupported or unresolved persona; author a reviewed representation first')
  if t in ('agnai-native','agnai-legacy','agnai-v2') and f.get('personality_extra','').strip():
   # Agnai-specific V2 may have two distinct model-facing representations; never merge automatically.
   req(False,'Nonempty separate V2 personality: reconcile into a reviewed Agnai persona first')
  if t=='agnai-native':
   c={'kind':'character'}
   for k,v in NATIVE.items():
    if k in f:c[v]=assign(k,'/'+v)
   c['persona']={'kind':'text','attributes':{'text':[assign('character_core','/persona/attributes/text')]}}
   if kind=='agnai-v2':
    a=s['data'].get('extensions',{}).get('agnai',{})
    for k in ('voice','sprite','json'):
     if k in a:c[k]=deepcopy(a[k]);cover('/data/extensions/agnai/'+k,'/'+k)
  elif t=='agnai-legacy':
   c={v:assign(k,'/'+v) if k in f else '' for k,v in LEGACY.items()}
  else:
   data={}
   for k,v in V2.items():
    if k in f:data[v]=assign(k,'/data/'+v)
   if t=='portable-v2':c=create(data)
   else:
    # Use exact witnessed mirrors and extension shape; no account or timestamps invented.
    d={k:'' for k in V2.values() if k not in ('alternate_greetings','tags')};d.update(alternate_greetings=[],tags=[]);d.update(data)
    a={'persona':{'kind':'text','attributes':{'text':[f['character_core']]}}}
    ext={'agnai':a}
    if 'depth_prompt' in f:ext['depth_prompt']=assign('depth_prompt','/data/extensions/depth_prompt')
    if 'appearance_prompt' in f:a['appearance']=assign('appearance_prompt','/data/extensions/agnai/appearance')
    if kind=='agnai-native':
     for k in ('voice','sprite','json'):
      if k in s:a[k]=deepcopy(s[k]);cover('/'+k,'/data/extensions/agnai/'+k)
    d['extensions']=ext;c={**{k:d[k] for k in MIRRORS},'spec':'chara_card_v2','spec_version':'2.0','data':d}
  # Structural markers aren't content. Record all remaining leaves, including opaque and private metadata, without echoing their values.
  for key in ('/kind','/spec','/spec_version'):
   if key[1:] in s:cover(key,'@format')
  if kind=='agnai-native' and 'persona' in s:cover('/persona/kind','@persona-representation')
  if kind=='agnai-v2' and '/data/extensions/agnai/persona/attributes/text' in covered:cover('/data/extensions/agnai/persona/kind','@persona-representation')
  for leaf in leaves(s):
   if not any(leaf==x or leaf.startswith(x+'/') for x in covered):losses.append({'path':leaf,'reason':'Not represented in selected target profile; preserve original and review material loss. No automatic flattening.'})
  req(not inspect_character(c)['conflicts'],'Candidate representations conflict')
 return {'schema':'rp-aice-bridge.agnai-character-plan/v1','source_format':kind,'target':t,'source_sha256':digest(s),'candidate_sha256':digest(c),'candidate':c,'mapping':mapping,'losses':losses,'native_verified':False,'status':'editorial_review_required','warnings':p['warnings']+['Native candidate omits unproven required/default/server-owned metadata; use editor and readback to validate. No auto-publication.']}

def build_character(r):
 p=plan_character(r);req(r.get('reviewed') is True and r.get('classification_reviewed') is True,'Explicit review required');req(all(r.get(k)==p[k] for k in ('source_sha256','candidate_sha256')),'Fingerprint mismatch; replan');a=r.get('accepted_losses');req(type(a) is list and all(type(x) is str for x in a) and sorted(a)==sorted(x['path'] for x in p['losses']),'Exact loss acceptance required');return {'ready':True,'payload':p['candidate'],'losses':p['losses'],'warnings':p['warnings'],'native_verified':False}
