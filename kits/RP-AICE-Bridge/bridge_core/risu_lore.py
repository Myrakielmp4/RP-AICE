"""Reviewed literal Character Book -> Risu native JSON. No runtime equivalence."""
from .risu_contract import build_lore, require, integer, bounded
from .lore_profiles import EMBEDDED_BOOKS, BINDING_REVIEW, STANDARD_BOOK_SOURCES, standard_book, literal_keys, prefix_source_paths, reviewed_lore_payload
from .reverse import digest

def plan_risu(request):
 require(isinstance(request,dict),'Expected request object')
 src=request.get('source_format');s=request.get('source');bounded(s);losses=[];mapping=[]
 def loss(path,reason):losses.append({'path':path,'reason':reason})
 if src=='risu-lore':
  candidate=build_lore(s)
  mapping=[{'source':f'/data/{i}','target':f'/data/{i}'} for i in range(len(candidate['data']))]
 elif src in STANDARD_BOOK_SOURCES:
  book,prefix=standard_book(s,src);require(not book['extensions'],'Opaque book extensions not supported')
  loss('@runtime','Native key matching, recursive selection, priority and insertion ordering differ; review scope and settings in RisuAI before use.')
  for k in ('name','description','scan_depth','token_budget','recursive_scanning'):
   if k in book:loss('/'+k,'Standalone Risu lore export has no equivalent book-level setting; retain source and configure target separately.')
  entries=[]
  for i,e in enumerate(book['entries']):
   path=f'/entries/{i}'
   require(e['enabled'] is True and not e['extensions'],path+': disabled entries or extensions need separate migration')
   require(not e.get('use_regex',False) and not e.get('case_sensitive',False),path+': regex or case-sensitive matching not supported')
   require('priority' not in e,path+': independent budget priority cannot be mapped to insertion order')
   require(integer(e['insertion_order'],-1000000,1000000),path+': integer insertion order required')
   for k in ('keys','secondary_keys'):
    require(literal_keys(e.get(k,[]), forbidden=(',', '@@')),path+': ambiguous or unsupported keywords')
   require('selective' in e or not e.get('secondary_keys'),path+': explicit selective flag required')
   label=e.get('comment') or e.get('name') or f'Entry {i+1}'
   if e.get('name') and e.get('comment') and e['name']!=e['comment']:loss(path+'/name','Separate name not representable alongside comment.')
   for k in ('position','id'):
    if k in e:loss(path+'/'+k,'Not mapped in literal profile; preserve source and configure target manually.')
   entries.append({'comment':label,'key':','.join(e['keys']),'content':e['content'],'mode':'normal','insertorder':e['insertion_order'],'alwaysActive':e.get('constant',False),'secondkey':','.join(e.get('secondary_keys',[])),'selective':e.get('selective',False)})
   mapping.append({'source':path,'target':f'/data/{i}'})
  candidate=build_lore({'type':'risu','ver':1,'data':entries})
  prefix_source_paths(losses,mapping,prefix)
 else:raise ValueError('Unsupported Risu source format')
 if src in EMBEDDED_BOOKS:loss('@binding',BINDING_REVIEW)
 return {'schema':'rp-aice-bridge.risu-lore-plan/v1','source_format':src,'source_sha256':digest(s),'candidate_sha256':digest(candidate),'candidate':candidate,'mapping':mapping,'losses':losses,'native_verified':False,'status':'editorial_review_required','warnings':['Risu import appends entries. Back up the current lore and review duplicates. No native runtime certification.']}

def build_risu(request):
 return reviewed_lore_payload(request,plan_risu(request))
