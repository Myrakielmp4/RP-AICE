"""World Card v1.0 candidate, reviewed mapping only."""
from .crushon_contract import validate_world,CATEGORIES
from .static_targets import check_review,result,plan_result,pointer

def maintenance_only(report):
 # Static conversion remains available for preserving or inspecting existing files.
 # No claim of entitlement: the guide has inconsistent Ultra/select Pro wording.
 report.update(delivery_scope='archive_or_maintenance_only', free_attachment_verified=False,
               free_release_status='BLOCKED' if report.get('ready') is False else 'PROVISIONAL',
               free_release_reason='No verified free World Card attachment route. Preserve the source; route essential lore to an autonomous OC via COAICE. Recheck current model eligibility before any deployment.')
 return report

def plan_world(request):
 if not isinstance(request,dict):raise ValueError('Expected request object')
 source=request.get('source');review=[];mapping=[]
 if isinstance(source,dict) and source.get('spec')=='crushon_world_card':
  draft=validate_world(source);kind='crushon_world_card';mapping=[{'source':'/'+k,'target':'/'+k} for k in source]
 elif isinstance(source,dict) and set(source)=={'entries'} and isinstance(source['entries'],dict):
  kind='sillytavern_world_info_minimal';entries=source['entries'];placements=request.get('placements')
  if not isinstance(placements,dict) or set(placements)!=set(entries):raise ValueError('Explicit category and priority per entry required')
  groups={}
  for uid,e in entries.items():
   p=placements[uid]
   if not isinstance(p,dict) or set(p)!={'note_type','priority_level'} or p['note_type'] not in CATEGORIES:raise ValueError('Explicit valid placement required')
   if not isinstance(e,dict) or set(e)-{'key','content','comment','constant','disable'} or e.get('disable',False) is not False or type(e.get('constant',False)) is not bool:raise ValueError('Unsupported entry controls; resolve before conversion')
   keys=e.get('key');body=e.get('content');name=e.get('comment')
   if not isinstance(keys,list) or any(not isinstance(k,str) or not k.strip() or k!=k.strip() or k.startswith('/') for k in keys) or not isinstance(body,str) or any(x.lstrip().startswith('@@') for x in body.splitlines()):raise ValueError('Only literal keywords and static text; no decorators or regex')
   c=p['note_type'];items=groups.setdefault(c,[]);path='/entries/'+pointer(uid)
   items.append({'name':name,'description':body,'trigger_mode':'always_on' if e.get('constant',False) else 'keyword','key_words':keys,'priority_level':p['priority_level']})
   mapping.append({'source':path,'target':'/notes/'+str(list(groups).index(c))+'/items/'+str(len(items)-1)})
   review.append({'path':path,'reason':'Verify chosen category, stars, activation behavior, and note visibility; no inferred character demographics.'})
  draft=validate_world({'spec':'crushon_world_card','spec_version':'1.0','name':request.get('name'),'introduction':request.get('introduction'),'notes':[{'note_type':c,'items':items} for c,items in groups.items()]})
 else:raise ValueError('Expected CrushOn World Card or minimal unwrapped World Info')
 review.append({'path':'@crushon/world','reason':'Verify public introduction, classification, visibility, attachment, model eligibility, and active note retrieval in a private chat. Native import not tested.'})
 return maintenance_only(plan_result(source,kind,'crushon-world-card',draft,mapping,review))

def build_world(request):
 try:
  p=plan_world(request);errors=[];check_review(request,p,errors);d=validate_world(request.get('world'))
  if d!=p['draft']:errors.append('World draft mismatch; revise source or placement and replan')
  return maintenance_only(result(errors,d))
 except (ValueError,TypeError,UnicodeError) as e:return maintenance_only(result([str(e)]))
