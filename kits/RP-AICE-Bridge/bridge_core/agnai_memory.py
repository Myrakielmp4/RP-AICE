"""Reviewed Agnai Memory Book editor candidate; no native import certification."""
from copy import deepcopy
from .agnai_contract import bounded, require, validate_memory, validate_card_book, book_to_memory
from .lore_profiles import EMBEDDED_BOOKS, BINDING_REVIEW, STANDARD_BOOK_SOURCES, standard_book, literal_keys, prefix_source_paths, reviewed_lore_payload
from .reverse import digest

def plan_agnai(r):
 require(type(r) is dict,'Expected request object');src=r.get('source_format');s=r.get('source');bounded(s);losses=[];mapping=[]
 def loss(path,reason):losses.append({'path':path,'reason':reason})
 if src=='agnai-memory':
  candidate=validate_memory(s);mapping=[{'source':f'/entries/{i}','target':f'/entries/{i}'} for i in range(len(candidate['entries']))]
 elif src=='ccv2-card':
  candidate=validate_card_book(s);loss('@runtime','Review actual card import, embedded book handling, macro and speaker binding. V2 card remains unchanged.');mapping=[{'source':'/data','target':'/data'}]
 elif src in STANDARD_BOOK_SOURCES:
  book,prefix=standard_book(s,src);require(not book['extensions'],'Opaque book extensions not supported');require(not book.get('recursive_scanning',False),'Recursive scanning has no equivalent in bounded Agnai profile')
  loss('@runtime','Agnai uses whole-word glob matching, depth at generation settings and priority/weight separately. No activation equivalence claimed. Review all triggers and settings.')
  clean=deepcopy(book)
  for k in ('scan_depth','token_budget','recursive_scanning'):
   if k in clean:loss('/'+k,'Not mapped to standalone editor payload; retain source and review generation settings.');clean.pop(k)
  for i,e in enumerate(clean['entries']):
   path=f'/entries/{i}'
   require(literal_keys(e['keys'], forbidden=('*', '?')),path+': foreign wildcard, dynamic or ambiguous keys require separate review')
   for k in ('id','position'):
    if k in e:loss(path+'/'+k,'Not mapped to editor candidate; preserve source and review placement/identity.');e.pop(k)
   mapping.append({'source':path,'target':path})
  candidate=book_to_memory(clean)
  prefix_source_paths(losses,mapping,prefix)
 else:raise ValueError('Unsupported Agnai source format')
 if src in EMBEDDED_BOOKS:loss('@binding',BINDING_REVIEW)
 return {'schema':'rp-aice-bridge.agnai-memory-plan/v1','source_format':src,'source_sha256':digest(s),'candidate_sha256':digest(candidate),'candidate':candidate,'mapping':mapping,'losses':losses,'native_verified':False,'status':'editorial_review_required','warnings':['Memory candidate follows public source fields but is not a certified import or backup. Enter/review it in the editor or build a bounded V2 character book with AGAICE. No account IDs, publication or native execution.']}

def build_agnai(r):
 return reviewed_lore_payload(r,plan_agnai(r))
