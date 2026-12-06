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
def body_volume(entries):
 result={'entries':0,'body_chars':0,'body_utf8_bytes':0,'declared_tokens':0}
 for e in entries:
  result['entries']+=1;result['body_chars']+=len(e['content']);result['body_utf8_bytes']+=len(e['content'].encode('utf-8'));result['declared_tokens']+=e['tokens']
 return result

def source_volume(entries):
 return {'stored':body_volume(entries),'disabled':body_volume(e for e in entries if not e.get('enabled',True)),'enabled_constant':body_volume(e for e in entries if e.get('enabled',True) and e.get('constant',False)),'enabled_conditional':body_volume(e for e in entries if e.get('enabled',True) and not e.get('constant',False))}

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
 final_eligible={e['id'] for e in eligible};chosen=set(selected)
 volume=source_volume(es)
 volume.update(ever_eligible=body_volume(e for e in es if e['id'] in candidate),selected=body_volume(e for e in es if e['id'] in chosen),eligible_unselected=body_volume(e for e in es if e['id'] in candidate-chosen),enabled_never_eligible=body_volume(e for e in es if e.get('enabled',True) and e['id'] not in candidate))
 return {'context_volume':volume,'no_longer_eligible':[e['id'] for e in es if e['id'] in candidate-chosen-final_eligible],'final_eligible_unselected':[e['id'] for e in es if e['id'] in final_eligible],'native_verified':False,'budget':budget,'used':used,'selected':selected,'candidates':[e['id'] for e in es if e['id'] in candidate],'excluded':[e['id'] for e in es if e['id'] in candidate and e['id'] not in selected],'trace':trace,'assumptions':['stable input order at equal priority','select next fitting entry; recalculate after each inclusion','recursive admissions not revoked','literal Unicode word matching; sources scanned separately']}
def compare_lore(before,after,messages,persona='',context_window=None):
 a=simulate_lore(before,messages,persona,context_window);b=simulate_lore(after,messages,persona,context_window)
 x={e['id']:e for e in before['entries']};y={e['id']:e for e in after['entries']}
 common=sorted(x.keys()&y.keys())
 changed={k:sorted(f for f in x[k].keys()|y[k].keys() if f not in x[k] or f not in y[k] or x[k][f]!=y[k][f]) for k in common if x[k]!=y[k]}
 p={t['id']:t['position'] for t in a['trace']};q={t['id']:t['position'] for t in b['trace']}
 return {'native_verified':False,'before':a,'after':b,'added':sorted(set(b['selected'])-set(a['selected'])),'removed':sorted(set(a['selected'])-set(b['selected'])),'changed_content':[k for k in common if x[k]['content']!=y[k]['content']],'source_added':sorted(y.keys()-x.keys()),'source_removed':sorted(x.keys()-y.keys()),'source_changed':list(changed),'source_fields_changed':changed,'source_order_changed':list(x)!=list(y),'book_fields_changed':sorted(k for k in before if k!='entries' and before[k]!=after[k]),'cost_changed':[k for k in common if x[k]['tokens']!=y[k]['tokens']],'selection_order_changed':a['selected']!=b['selected'],'placement_changed':any(p[k]!=q[k] for k in p.keys()&q.keys()),'identity':'local entry IDs within one supplied book; reconcile renames and source attachments independently'}

def audit_lore(b):
 b=validate_book(b);exact={};normalized={};keys={};findings=[]
 for e in b['entries']:
  content=e['content'];i=e['id'];norm=' '.join(content.casefold().split())
  exact.setdefault(content,[]).append(i);normalized.setdefault(norm,[]).append((i,content))
  for k in sorted(set(x.casefold() for x in e['keys'])):keys.setdefault(k,[]).append(i)
 for ids in exact.values():
  if len(ids)>1:findings.append({'code':'duplicate_content','entries':ids})
 for group in normalized.values():
  if len({c for _,c in group})>1:findings.append({'code':'normalized_content_match','entries':[i for i,_ in group]})
 for k,ids in keys.items():
  if len(ids)>1:findings.append({'code':'shared_primary_key','key':k,'entries':ids})
 volume=source_volume(b['entries'])
 return {'native_verified':False,'findings':findings,'constant_tokens':volume['enabled_constant']['declared_tokens'],'volume':volume}
