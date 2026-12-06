"""Bounded ScyllaChat World Info import candidate and standard text-card contract.
Shared verbatim with Bridge. No native engine or script execution.
"""
import json, re, math
from copy import deepcopy
MAX_BYTES=8*1024*1024
MAX_ENTRIES=512
TEXT=('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
FIELDS=set(TEXT)|{'alternate_greetings','tags','extensions'}

def require(ok,msg):
 if not ok: raise ValueError(msg)

def exact(obj,required,optional=()):
 require(type(obj) is dict and set(required)<=set(obj)<=set(required)|set(optional),'Unsupported or missing fields')

def bounded(obj):
 try:require(len(json.dumps(obj,ensure_ascii=False,allow_nan=False).encode())<=MAX_BYTES,'Local 8 MiB limit')
 except (TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid JSON') from e

def integer(v,lo=0,hi=2**31-1):return type(v) is int and lo<=v<=hi

def text(v,nonblank=False):return type(v) is str and (not nonblank or bool(v.strip()))

def strings(v):return type(v) is list and all(text(x,True) for x in v)

def keys(v):
 return strings(v) and all(x==x.strip() and len(x)<=256 and not x.startswith('/') and '{{' not in x and '}}' not in x for x in v) and len({x.casefold() for x in v})==len(v)

REQUIRED={'uid','key','content','order','position'}
BOOLEANS={'disable','constant','selective','useProbability','caseSensitive','matchWholeWords','excludeRecursion','preventRecursion','addMemo'}
TIMERS={'sticky','cooldown','delay'}
OPTIONAL=BOOLEANS|TIMERS|{'keysecondary','comment','selectiveLogic','probability','displayIndex'}

def validate_world(world):
 bounded(world);exact(world,{'entries'});es=world['entries'];require(type(es) is dict and 1<=len(es)<=MAX_ENTRIES,'Expected 1–512 entries (local bound)')
 for uid,r in es.items():
  exact(r,REQUIRED,OPTIONAL)
  require(integer(r['uid']) and uid==str(r['uid']), 'Entry map key must equal numeric uid')
  require(integer(r['order']) and integer(r['position'],0,1),'Unsupported order or position (only before/after character)')
  require(keys(r['key']) and keys(r.get('keysecondary',[])),'Only unique literal keys (no regex, macro, whitespace ambiguity)')
  require(text(r['content'],True) and text(r.get('comment','')),'Expected content and memo text')
  require(not any(l.lstrip().startswith('@@') for l in r['content'].splitlines()),'Decorators require separate review')
  require(all(type(r[k]) is bool for k in BOOLEANS if k in r),'Expected explicit boolean controls')
  require(all(integer(r[k],0,10000) for k in TIMERS if k in r),'Invalid timing control')
  require('displayIndex' not in r or integer(r['displayIndex']),'Invalid display index')
  require(r.get('constant',False) or r.get('disable',False) or bool(r['key']),'Normal enabled entry requires primary keys')
  require(r.get('selective',False)==bool(r.get('keysecondary',[])),'Secondary keys and selective flag must agree')
  require(integer(r.get('selectiveLogic',0),0,0),'Only primary OR and secondary AND-ANY supported')
  require(integer(r.get('probability',100),0,100),'Probability must be 0–100 integer')
  require(r.get('useProbability',True) or r.get('probability',100)==100,'Inactive non-neutral probability requires separate review')
 return deepcopy(world)

def validate_card(card):
 bounded(card);exact(card,{'spec','spec_version','data'})
 v=card['spec'];require(v in ('chara_card_v2','chara_card_v3') and card['spec_version']==('2.0' if v=='chara_card_v2' else '3.0'),'Expected V2/V3 card')
 d=card['data'];req=FIELDS|({'group_only_greetings'} if v.endswith('v3') else set());exact(d,req)
 require(all(text(d[k]) for k in TEXT) and all(strings(d[k]) for k in ('alternate_greetings','tags')),'Expected text and text arrays')
 if v.endswith('v3'):require(strings(d['group_only_greetings']),'Invalid group greetings')
 require(d['extensions']=={},'Opaque extensions require separate manual audit; never execute')
 require(bool(d['name'].strip() and d['first_mes'].strip() and (d['description'].strip() or d['personality'].strip())),'Name, core and greeting required')
 return deepcopy(card)

def create_card(fields,version='v3'):
 require(version in ('v2','v3'),'Expected V2/V3');allowed=FIELDS|({'group_only_greetings'} if version=='v3' else set());exact(fields,(),allowed)
 d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={})
 if version=='v3':d['group_only_greetings']=[]
 d.update(deepcopy(fields));return validate_card({'spec':'chara_card_'+version,'spec_version':version[-1]+'.0','data':d})
