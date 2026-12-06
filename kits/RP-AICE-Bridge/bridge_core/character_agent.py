"""Reviewed Character Agent route; standard JSON only; no native execution."""
from .agent_contract import validate_card,validate_book,world_info_to_book
from .reverse import digest
from .static_targets import check_review,result

def plan_agent(request):
 if not isinstance(request,dict):raise ValueError('Expected request object')
 kind=request.get('kind');s=request.get('source')
 if kind=='card':candidate=validate_card(s)
 elif kind=='book':candidate=validate_book(s)
 elif kind=='world_info':candidate=world_info_to_book(s,request.get('name'))
 else:raise ValueError('Expected card, book or world_info')
 return {'schema':'rp-aice-bridge.character-agent-plan/v1','kind':kind,'target':'character_agent','source_sha256':digest(s),'candidate_sha256':digest(candidate),'candidate':candidate,'review':[{'path':'@character_agent/'+kind,'reason':'Check native import preview, greeting and lore attachment; verify normal/constant matching and scope. No activation equivalence or native runtime guaranteed.'},{'path':'@character_agent/privacy','reason':'Review creator rights, private notes, memory scope and app/MCP permissions. No automated publishing.'}],'native_verified':False,'status':'editorial_review_required'}

def build_agent(request):
 try:
  p=plan_agent(request);errors=[];check_review(request,p,errors)
  if request.get('candidate_sha256')!=p['candidate_sha256']:errors.append('Candidate fingerprint mismatch; replan')
  return result(errors,p['candidate'])
 except (ValueError,TypeError,UnicodeError) as e:return result([str(e)])
