"""Local lore simulation with documented key logic and explicit selection assumptions."""
from engine import require,fields,ident,text
from copy import deepcopy
import re

def validate_book(b):
 fields(b,{'schema','entries','scan_depth','budget','recursive'});require(b['schema']=='wyaice.lore/v1','Invalid lore schema');require(type(b['scan_depth']) is int and 1<=b['scan_depth']<=1000,'Invalid scan depth');require(type(b['budget']) is int and 0<=b['budget']<=1000000,'Invalid token budget');require(type(b['recursive']) is bool and isinstance(b['entries'],list) and len(b['entries'])<=512,'Invalid book');seen=set()
 for e in b['entries']:
  fields(e,{'id','keys','content','tokens'},{'secondary','logic','enabled','constant','case_sensitive','whole_words','scan_persona','priority','position'});i=ident(e['id']);require(i not in seen,'Duplicate entry');seen.add(i);text(e['content']);require(type(e['tokens']) is int and 0<e['tokens']<=1000000,'Provide measured positive token count');require(type(e.get('priority',0)) is int,'Invalid priority');require(e.get('position','after_character') in ('before_character','after_character','in_chat'),'Invalid position');require(e.get('logic','and_any') in ('and_any','and_all','not_any','not_all'),'Invalid key logic')
  for k in ('keys','secondary'):
   xs=e.get(k,[]);require(isinstance(xs,list) and len(xs)<=128 and all(isinstance(x,str) and x.strip() and len(x)<=512 for x in xs),'Invalid keys')
  for k in ('enabled','constant','case_sensitive','whole_words','scan_persona'):require(type(e.get(k,False)) is bool,'Invalid boolean')
  require(e['keys'] or e.get('constant',False) or not e.get('enabled',True),'Enabled entry requires primary keys')
 return deepcopy(b)
def match(e,sources,persona):
 if not e.get('enabled',True):return False
 if e.get('constant',False):return True
 if e.get('scan_persona',False):sources=[*sources,persona]
 def hit(k):
  pattern=re.escape(k)
  if e.get('whole_words',False):pattern=r'(?<!\w)'+pattern+r'(?!\w)'
  return any(re.search(pattern,s,0 if e.get('case_sensitive') else re.IGNORECASE) is not None for s in sources)
 if not any(map(hit,e['keys'])):return False
 sec=list(map(hit,e.get('secondary',[])))
 if not sec:return True
 return {'and_any':any(sec),'and_all':all(sec),'not_any':not any(sec),'not_all':not all(sec)}[e.get('logic','and_any')]
def simulate_lore(book,messages,persona='',context_window=None):
 b=validate_book(book);require(isinstance(messages,list) and len(messages)<=10000,'Invalid history');sources=[text(x) for x in messages[-b['scan_depth']:]];text(persona);budget=b['budget'];
 if not budget:require(type(context_window) is int and 0<context_window<=1000000,'Automatic budget needs context window');budget=context_window//5
 es=sorted(b['entries'],key=lambda x:x.get('priority',0));selected=[];candidate=set();used=0;trace=[]
 # Recompute after each admitted entry; admitted entries are not revoked by a later negative match.
 while True:
  eligible=[e for e in es if e['id'] not in selected and match(e,sources,persona)];candidate.update(e['id'] for e in eligible);fitting=next((e for e in eligible if e['tokens']<=budget-used),None)
  if fitting is None:break
  selected.append(fitting['id']);used+=fitting['tokens'];trace.append({'id':fitting['id'],'remaining':budget-used,'position':fitting.get('position','after_character')})
  if b['recursive']:sources.append(fitting['content'])
 return {'native_verified':False,'budget':budget,'used':used,'selected':selected,'candidates':[e['id'] for e in es if e['id'] in candidate],'excluded':[e['id'] for e in es if e['id'] in candidate and e['id'] not in selected],'trace':trace,'assumptions':['stable input order at equal priority','select next fitting entry; recalculate after each inclusion','recursive admissions not revoked','literal Unicode word matching; sources scanned separately']}
def compare_lore(before,after,messages,persona='',context_window=None):
 a=simulate_lore(before,messages,persona,context_window);b=simulate_lore(after,messages,persona,context_window);x={e['id']:e['content'] for e in before['entries']};y={e['id']:e['content'] for e in after['entries']};return {'before':a,'after':b,'added':sorted(set(b['selected'])-set(a['selected'])),'removed':sorted(set(a['selected'])-set(b['selected'])),'changed_content':sorted(k for k in x.keys()&y.keys() if x[k]!=y[k])}
def audit_lore(b):
 b=validate_book(b);seen={};keys={};findings=[]
 for e in b['entries']:
  norm=' '.join(e['content'].casefold().split());i=e['id']
  if norm in seen:findings.append({'code':'duplicate_content','entries':[seen[norm],i]})
  seen[norm]=i
  for k in set(x.casefold() for x in e['keys']):keys.setdefault(k,[]).append(i)
 for k,ids in keys.items():
  if len(ids)>1:findings.append({'code':'shared_primary_key','key':k,'entries':ids})
 return {'native_verified':False,'findings':findings,'constant_tokens':sum(e['tokens'] for e in b['entries'] if e.get('enabled',True) and e.get('constant',False))}
