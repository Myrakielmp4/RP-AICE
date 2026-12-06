"""Conservative documented World Card v1.0 subset. No runtime or publication."""
from copy import deepcopy
CATEGORIES=('characters','locations','organizations','events','rules','items')
FIELDS={'name','description','trigger_mode','key_words','priority_level'}
def text(v):
 if not isinstance(v,str) or not v.strip():raise ValueError('Nonblank text required')
 v.encode('utf-8');return v

def validate_world(d):
 if not isinstance(d,dict) or set(d)!={'spec','spec_version','name','introduction','notes'} or d['spec']!='crushon_world_card' or d['spec_version']!='1.0':raise ValueError('Expected CrushOn World Card v1.0 subset')
 text(d['name']);text(d['introduction']);groups=d['notes'];seen=set()
 if not isinstance(groups,list) or not groups:raise ValueError('Nonempty notes required by local profile')
 for g in groups:
  if not isinstance(g,dict) or set(g)!={'note_type','items'} or g['note_type'] not in CATEGORIES or g['note_type'] in seen:raise ValueError('Invalid or duplicate note category')
  c=g['note_type'];seen.add(c)
  if not isinstance(g['items'],list) or not g['items']:raise ValueError('Nonempty category required')
  names=set()
  for n in g['items']:
   if not isinstance(n,dict) or not FIELDS<=set(n) or set(n)-FIELDS-({'age','gender'} if c=='characters' else set()):raise ValueError('Unsupported or missing note fields')
   name=text(n['name']);text(n['description'])
   if name.casefold() in names:raise ValueError('Duplicate note name in category')
   names.add(name.casefold())
   mode=n['trigger_mode'];keys=n['key_words'];p=n['priority_level']
   if mode not in ('keyword','always_on') or not isinstance(keys,list) or (mode=='keyword' and not keys):raise ValueError('Invalid trigger')
   for k in keys:text(k)
   if len(set(keys))!=len(keys):raise ValueError('Duplicate keyword')
   if type(p) is not int or not 1<=p<=5:raise ValueError('Priority must be integer 1–5')
   if 'age' in n and (type(n['age']) is not int or n['age']<18):raise ValueError('Character age must be integer >=18')
   if 'gender' in n:text(n['gender']) # no documented exhaustive enum; verify editor
 return deepcopy(d)
