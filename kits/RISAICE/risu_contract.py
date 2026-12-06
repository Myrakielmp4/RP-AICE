"""Bounded RisuAI literal lore profile. No imported code or macros are executed."""
from copy import deepcopy
from collections import defaultdict
import json, re

BASE={'comment','key','content','mode','insertorder','alwaysActive','secondkey','selective'}
MAX_ENTRIES=1024
MAX_BYTES=4*1024*1024

def require(ok, message):
 if not ok: raise ValueError(message)
def integer(x, low, high):return type(x) is int and low<=x<=high
def bounded(x):
 try:raw=json.dumps(x,ensure_ascii=False,allow_nan=False).encode('utf-8')
 except (ValueError,TypeError,UnicodeError,RecursionError) as e:raise ValueError('Invalid JSON payload') from e
 require(len(raw)<=MAX_BYTES,'Local 4 MiB payload limit')
def keys(text):return [k.strip() for k in text.split(',') if k.strip()]
def norm(text, full=False):
 text=text.lower()
 return text if full else text.replace(' ','')
def literal(text):return '{{' not in text and '}}' not in text and '@@' not in text

def build_lore(book):
 bounded(book)
 require(isinstance(book,dict) and set(book)=={'type','ver','data'} and book['type']=='risu' and type(book['ver']) is int and book['ver']==1,'Expected Risu lorebook v1 envelope')
 entries=book['data'];require(isinstance(entries,list) and len(entries)<=MAX_ENTRIES,'Expected bounded entry list')
 for e in entries:
  require(isinstance(e,dict) and BASE<=set(e)<=BASE|{'useRegex'},'Unsupported entry fields (folders, IDs and extended modes require separate review)')
  require(all(isinstance(e[k],str) for k in ('comment','key','content','mode','secondkey')),'Expected text fields')
  require(e['mode']=='normal' and e['comment'].strip() and e['content'].strip(),'Normal named nonempty entry required')
  require(integer(e['insertorder'],-1000000,1000000),'Invalid insertion order')
  require(all(type(e[k]) is bool for k in ('alwaysActive','selective')) and type(e.get('useRegex',False)) is bool,'Expected boolean flags')
  require(e['alwaysActive'] or keys(e['key']),'Missing activation keys')
  require(not e['selective'] or keys(e['secondkey']),'Missing secondary keys')
  require(not e['alwaysActive'] or not e['selective'],'Permanent plus selective activation requires separate review')
  require(e['selective'] or not e['secondkey'].strip(),'Unused secondary keys require review')
  require(not e.get('useRegex',False) and all(literal(e[k]) for k in ('key','secondkey','content')),'Regex, decorators and macros outside literal build profile')
 return deepcopy(book)

def build_module(req):
 bounded(req)
 require(isinstance(req,dict) and set(req)=={'name','id','description','lorebook'},'Lore-only module request expected')
 require(all(isinstance(req[k],str) for k in ('name','id','description')) and req['name'].strip() and req['id'].strip(),'Invalid module identity')
 return {'type':'risuModule','name':req['name'],'id':req['id'],'description':req['description'],'lorebook':build_lore(req['lorebook'])['data'],'lowLevelAccess':False}

def audit_module(module):
 bounded(module);require(isinstance(module,dict),'Expected module object')
 require(all(isinstance(module.get(k),str) and module[k].strip() for k in ('name','id')),'Module identity required')
 supported={'type','name','id','description','lorebook','lowLevelAccess'}
 review=sorted(set(module)-supported)
 # This audit covers the bounded lore-only JSON delivery profile, not every
 # internal RisuModule object. Do not equate missing lore with explicit empty lore.
 if module.get('type')!='risuModule':review.append('type')
 if not isinstance(module.get('description'),str):review.append('description')
 if module.get('lowLevelAccess',False) is not False:review.append('lowLevelAccess')
 lore_ok=False
 try:build_lore({'type':'risu','ver':1,'data':module.get('lorebook')});lore_ok=True
 except ValueError:review.append('lorebook')
 return {'native_verified':False,'review_fields':sorted(set(review)),'literal_lore_supported':lore_ok,'code_executed':False,'ready_for_literal_simulation':lore_ok and not review}

