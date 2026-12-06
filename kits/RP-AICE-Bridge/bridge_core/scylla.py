"""Reviewed ScyllaChat card and bounded ST World Info import candidates."""
from .scylla_contract import validate_world, validate_card
from .lore_profiles import book_to_wi
from .reverse import digest
from .static_targets import check_review

def plan_scylla(request):
 if type(request) is not dict:raise ValueError('Expected request object')
 kind=request.get('kind');s=request.get('source');losses=[];mapping=[]
 if kind=='card':candidate=validate_card(s)
 elif kind=='world_info':candidate=validate_world(s)
 elif kind in ('ccv2-book','ccv3-book','st-character-book'):
  if kind=='st-character-book' and type(s) is dict and type(s.get('entries')) is list and any(type(e) is dict and e.get('use_regex') is True for e in s['entries']):raise ValueError('Regex flag requires separate review; never reinterpret as literal')
  candidate=validate_world(book_to_wi(s,kind,losses,mapping))
 else:raise ValueError('Unsupported ScyllaChat route')
 return {'schema':'rp-aice-bridge.scylla-plan/v1','kind':kind,'target':'scyllachat','source_sha256':digest(s),'candidate_sha256':digest(candidate),'candidate':candidate,'losses':losses,'mapping':mapping,'review':[{'path':'@scyllachat/import','reason':'Verify import preview and supported controls; ST formats do not guarantee runtime equivalence. Preserve original and configure book-level settings independently.'},{'path':'@scyllachat/runtime','reason':'Review activation, timers, matching, probability, scope, budget, prompt placement and script permissions. Do not execute untrusted extensions.'}], 'status':'editorial_review_required','native_verified':False}

def build_scylla(request):
 p=plan_scylla(request);errors=[];check_review(request,p,errors)
 if request.get('candidate_sha256')!=p['candidate_sha256']:errors.append('Candidate fingerprint mismatch; replan')
 accepted=request.get('accepted_losses');expected=[x['path'] for x in p['losses']]
 if type(accepted) is not list or any(type(x) is not str for x in accepted) or sorted(accepted)!=sorted(expected):errors.append('Exact loss acceptance required')
 if errors:raise ValueError('; '.join(errors))
 return {'ready':True,'payload':p['candidate'],'losses':p['losses'],'native_verified':False}
