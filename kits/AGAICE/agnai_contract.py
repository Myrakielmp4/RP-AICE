"""Bounded Agnai memory-entry profile and V2 embedded-book contract. No native import certification."""
from copy import deepcopy
import json,re
MAX_BYTES=8*1024*1024
MAX_ENTRIES=2048
TEXT=('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
FIELDS=set(TEXT)|{'alternate_greetings','tags','extensions'}
def require(ok,message):
 if not ok:raise ValueError(message)
def exact(obj,required,optional=()):
 require(type(obj) is dict and set(required)<=set(obj)<=set(required)|set(optional),'Unsupported or missing fields')
def text(v,nonblank=False):
 require(type(v) is str and (not nonblank or bool(v.strip())),'Expected text');v.encode('utf-8');return v
def integer(v,lo=0,hi=2**31-1):
 require(type(v) is int and lo<=v<=hi,'Integer outside local bounds');return v
def strings(v):
 require(type(v) is list,'Expected string array')
 for x in v:text(x,True)
 return v
def bounded(obj):
 require(len(json.dumps(obj,ensure_ascii=False,allow_nan=False).encode())<=MAX_BYTES,'Local 8 MiB limit')
def keyword(k):
 text(k,True)
 # Deliberately restrict to a safe glob subset. Source strips many punctuation characters.
 require(len(k)<=128 and k==k.strip() and re.fullmatch(r"[A-Za-z0-9 *?'-]+",k) and k.count('*')<=2 and '**' not in k and all(part.count('*')<=1 for part in re.split(r"[ '-]",k)),'Unsupported keyword; use bounded ASCII literal/glob subset')
 require(k=='*' or any(c.isalnum() for c in k),'Ambiguous wildcard-only keyword')
 return k
def validate_memory(book):
 bounded(book);exact(book,{'kind','name','description','entries'});require(book['kind']=='memory','Expected memory book');text(book['name'],True);text(book['description']);es=book['entries'];require(type(es) is list and 0<len(es)<=MAX_ENTRIES,'Expected 1–2048 entries (local bound)')
 for e in es:
  exact(e,{'name','entry','keywords','priority','weight','enabled'},{'comment'})
  text(e['name'],True);text(e['entry'],True);require(not any(l.lstrip().startswith('@@') for l in e['entry'].splitlines()),'Decorators require manual review');integer(e['priority'],-1000000,1000000);integer(e['weight'],-1000000,1000000);require(type(e['enabled']) is bool,'Expected enabled boolean')
  ks=strings(e['keywords']);require(0<len(ks)<=128,'Expected 1–128 keywords (local bound)')
  for k in ks:keyword(k)
  require(len(set(k.lower() for k in ks))==len(ks),'Duplicate keywords')
  if 'comment' in e:text(e['comment'])
 return deepcopy(book)
def memory_to_book(book):
 b=validate_memory(book);es=[]
 for e in b['entries']:
  x={'name':e['name'],'keys':e['keywords'],'content':e['entry'],'priority':e['priority'],'insertion_order':e['weight'],'enabled':e['enabled'],'extensions':{}}
  if 'comment' in e:x['comment']=e['comment']
  es.append(x)
 return {'name':b['name'],'description':b['description'],'extensions':{},'entries':es}
def book_to_memory(b):
 bounded(b);exact(b,{'extensions','entries'},{'name','description'});require(b['extensions']=={},'Opaque extensions not supported');require(type(b['entries']) is list,'Expected entries')
 es=[]
 for e in b['entries']:
  exact(e,{'keys','content','enabled','insertion_order','extensions'},{'name','priority','comment','constant','selective','secondary_keys','case_sensitive','use_regex'})
  require(e['extensions']=={} and all(e.get(k,False) is False for k in ('constant','selective','case_sensitive','use_regex')) and e.get('secondary_keys',[])==[],'Unsupported active controls: constant, selective, secondary keys, case sensitivity, regex or extensions')
  x={'name':e.get('name','Unnamed'),'entry':e['content'],'keywords':e['keys'],'priority':e.get('priority',100),'weight':e['insertion_order'],'enabled':e['enabled']}
  if 'comment' in e:x['comment']=e['comment']
  es.append(x)
 return validate_memory({'kind':'memory','name':b.get('name','Character book'),'description':b.get('description',''),'entries':es})
def validate_card_book(card):
 bounded(card);exact(card,{'spec','spec_version','data'});require(card['spec']=='chara_card_v2' and card['spec_version']=='2.0','Expected V2 card');d=card['data'];exact(d,FIELDS,{'character_book'})
 for k in TEXT:text(d[k])
 for k in ('alternate_greetings','tags'):strings(d[k])
 require(d['extensions']=={} and d['name'].strip() and d['first_mes'].strip() and (d['description'].strip() or d['personality'].strip()),'Invalid core or opaque extensions')
 if 'character_book' in d:book_to_memory(d['character_book'])
 return deepcopy(card)
def create_character_book(card,book):
 c=validate_card_book(card);require('character_book' not in c['data'],'Existing embedded book: review before replacement');c['data']['character_book']=memory_to_book(book);return validate_card_book(c)
