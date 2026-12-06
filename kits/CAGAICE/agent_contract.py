"""Bounded Character Agent standard card / simple character-book authoring profile.
No native runtime simulation, network, or extension execution. Shared verbatim with Bridge.
"""
import json, math, re
from copy import deepcopy
MAX_BYTES=8*1024*1024
MAX_ENTRIES=4096
TEXT=('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
FIELDS=set(TEXT)|{'alternate_greetings','tags','extensions'}
def strict_load(raw):
 def pairs(xs):
  d={}
  for k,v in xs:
   if k in d: raise ValueError('Duplicate key: '+k)
   d[k]=v
  return d
 def invalid(x): raise ValueError('Nonfinite JSON: '+x)
 def num(x):
  v=float(x)
  if not math.isfinite(v):raise ValueError('Nonfinite JSON number')
  return v
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid,parse_float=num)
def size_check(obj):
 try:
  if len(json.dumps(obj,ensure_ascii=False,allow_nan=False).encode())>MAX_BYTES:raise ValueError('Local JSON limit: 8 MiB')
 except (TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid JSON') from e
def exact(obj,required,optional=()):
 if type(obj) is not dict or set(required)-set(obj) or set(obj)-set(required)-set(optional):raise ValueError('Unsupported or missing fields')
def text(v,nonblank=False):
 if type(v) is not str or (nonblank and not v.strip()):raise ValueError('Expected text')
 v.encode('utf-8');return v
def strings(v):
 if type(v) is not list:raise ValueError('Expected text list')
 for x in v:text(x,True)
 return v
def number(v):
 if type(v) is not int or not 0<=v<=2**31-1:raise ValueError('Expected nonnegative integer')
 return v
def literal_keys(v):
 strings(v)
 if any(k!=k.strip() or ',' in k or (k.startswith('/') and '/' in k[1:]) for k in v):raise ValueError('Ambiguous literal key')
 if len({k.casefold() for k in v})!=len(v):raise ValueError('Duplicate keys')
 return v
def validate_book(book,version='v2'):
 size_check(book)
 if version not in ('v2','v3'):raise ValueError('Unknown version')
 exact(book,{'extensions','entries'},{'name','description'})
 if book['extensions']!={}:raise ValueError('Book extensions require separate review')
 for k in ('name','description'):
  if k in book:text(book[k])
 es=book['entries']
 if type(es) is not list or not 1<=len(es)<=MAX_ENTRIES:raise ValueError('Expected 1–4096 entries (local bound)')
 ids=set()
 for e in es:
  req={'id','keys','content','extensions','enabled','insertion_order','constant'}
  if version=='v3':req.add('use_regex')
  exact(e,req,{'name','comment','selective','secondary_keys','position'})
  if e['extensions']!={} or e.get('selective',False) is not False or e.get('secondary_keys',[])!=[] or e.get('use_regex',False) is not False:raise ValueError('Unsupported active lore controls')
  if e.get('position','before_char') not in ('before_char','after_char'):raise ValueError('Unknown position')
  if e['enabled'] is not True:raise ValueError('Disabled entries require separate manual review; never activate automatically')
  if type(e['constant']) is not bool:raise ValueError('Expected constant boolean')
  id=number(e['id']);number(e['insertion_order'])
  if id in ids:raise ValueError('Duplicate entry ID')
  ids.add(id);keys=literal_keys(e['keys'])
  if not keys and not e['constant']:raise ValueError('Normal entry needs keys')
  text(e['content'],True)
  if any(l.lstrip().startswith('@@') for l in e['content'].splitlines()):raise ValueError('Decorators require manual migration')
  for k in ('name','comment'):
   if k in e:text(e[k])
 return deepcopy(book)
def create_book(fields,version='v2'):
 exact(fields,{'name','entries'},{'description'});text(fields['name'],True)
 if type(fields['entries']) is not list:raise ValueError('Expected entries list')
 es=[]
 for i,e in enumerate(fields['entries']):
  exact(e,{'id','keys','content','strategy'},{'name','comment'})
  if e['strategy'] not in ('normal','constant'):raise ValueError('Unknown strategy')
  out={k:deepcopy(v) for k,v in e.items() if k!='strategy'};out.update(extensions={},enabled=True,insertion_order=i,constant=e['strategy']=='constant')
  if version=='v3':out['use_regex']=False
  es.append(out)
 return validate_book({'name':fields['name'],'description':fields.get('description',''),'extensions':{},'entries':es},version)
def validate_card(card):
 size_check(card);exact(card,{'spec','spec_version','data'})
 v={'chara_card_v2':'v2','chara_card_v3':'v3'}.get(card['spec']) if type(card['spec']) is str else None
 if not v or card['spec_version']!=v[1:]+'.0':raise ValueError('Expected V2/V3 card')
 req=FIELDS|({'group_only_greetings'} if v=='v3' else set())
 d=card['data'];exact(d,req,{'character_book'})
 for k in TEXT:text(d[k])
 for k in ('alternate_greetings','tags'):strings(d[k])
 if d['extensions']!={} or d.get('group_only_greetings',[])!=[]:raise ValueError('Extensions or group-only openings require separate review')
 if not d['name'].strip() or not d['first_mes'].strip() or not (d['description'].strip() or d['personality'].strip()):raise ValueError('Authoring profile requires name, character core, greeting')
 if 'character_book' in d:validate_book(d['character_book'],v)
 return deepcopy(card)
def create_card(fields,version='v2',book=None):
 if version not in ('v2','v3'):raise ValueError('Unknown version')
 exact(fields,(),FIELDS);d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(deepcopy(fields))
 if version=='v3':d['group_only_greetings']=[]
 if book is not None:
  b=deepcopy(book)
  if type(b) is not dict or type(b.get('entries')) is not list or not b['entries'] or type(b['entries'][0]) is not dict:raise ValueError('Expected character book')
  validate_book(b,'v3' if 'use_regex' in b['entries'][0] else 'v2')
  for e in b['entries']:
   if version=='v3':e['use_regex']=False
   else:e.pop('use_regex',None)
  d['character_book']=b
 return validate_card({'spec':'chara_card_'+version,'spec_version':version[1:]+'.0','data':d})
def world_info_to_book(source,name):
 size_check(source);exact(source,{'entries'});text(name,True)
 if type(source['entries']) is not dict:raise ValueError('Expected World Info entry map')
 es=[]
 for uid,e in source['entries'].items():
  if type(uid) is not str or not re.fullmatch(r'0|[1-9][0-9]{0,9}',uid):raise ValueError('Expected numeric World Info ID')
  exact(e,{'key','content'},{'comment','constant','disable','uid'})
  if e.get('disable',False) is not False or type(e.get('constant',False)) is not bool or ('uid' in e and (type(e['uid']) is not int or e['uid']!=int(uid))):raise ValueError('Disabled or contradictory entry')
  es.append({'id':int(uid),'keys':e['key'],'content':e['content'],'strategy':'constant' if e.get('constant') else 'normal','comment':e.get('comment','')})
 return create_book({'name':name,'entries':es})
