"""Reviewed text-only V2 to manual editorial worksheets. No runtime equivalence."""
from .portable_contract import validate
from .editor_contract import new_draft,validate_draft
from .static_targets import check_review,plan_result,result,pointer
from .lore_profiles import literal_keys

def plan_editor(request):
 if not isinstance(request,dict):raise ValueError('Expected request object')
 target=request.get('target');source=request.get('source')
 if target not in ('wyvern','dreamgen','fictionlab','spicychat','moescape','crushon','animegf','charsnap','tipsy','aicharactercards','caveduck','xchar','muahai','harpy','clankworld'):raise ValueError('Unsupported editor target')
 if target in ('spicychat','moescape','caveduck') and isinstance(source,dict) and set(source)=={'entries'}:
  return plan_lore(request,target,source)
 d=validate(source)['data'];kind='scenario' if target in ('dreamgen','fictionlab') else 'character'
 s={'title':d['name'],'premise':d['scenario'],'openings':[d['first_mes']]+d['alternate_greetings']}
 m={'name':'sections/title','scenario':'sections/premise','first_mes':'sections/openings/0','alternate_greetings':'sections/openings/1+'}
 if kind=='character':
  s.update(character_name=d['name'],description=d['description'],personality=d['personality']);m.update(description='sections/description',personality='sections/personality')
 else:
  s['cast']=[d['name']+'\nDescription:\n'+d['description']+'\nPersonality:\n'+d['personality']];m.update(description='sections/cast/0',personality='sections/cast/0')
  if target=='dreamgen':s['mode']='roleplay'
  else:s['player_role']='character'
 r={k:d[k] for k in ('creator_notes','system_prompt','post_history_instructions','creator','character_version','tags','extensions','mes_example')}
 m.update({k:'review_only/'+k for k in r})
 review=[{'path':'@'+target+'/editor','reason':'Manual worksheet only. Verify each editor field, selected mode, opening variants, cast, macros, classification and native limits. No bulk import.'},{'path':'@'+target+'/review_only','reason':'Review-only material is not a prompt or public bio. Resolve instruction precedence, examples, creator metadata and tags separately; preserve originals.'}]
 if target=='tipsy':review.append({'path':'@tipsy/openings','reason':'Choose one opening in the editor; retain alternate openings in source. Verify background, character type and field limits; do not infer public description.'})
 if target=='charsnap':review.append({'path':'@charsnap/examples','reason':'Examples demonstrate style; do not treat as events that occurred. Confirm description/personality and opening mapping.'})
 if target=='animegf':review.append({'path':'@animegf/lore','reason':'Review lore, greeting variants, message examples and visibility; verify import mapping separately.'})
 if target=='aicharactercards':review.append({'path':'@aicharactercards/submission','reason':'Publication worksheet only. Prepare compatible PNG card separately, verify current upload requirements, rights and moderation; review before sharing any private metadata.'})
 if target=='caveduck':review.append({'path':'@caveduck/episodes','reason':'Map description and personality to combined character definition; verify world, episode secrets, three-episode maximum and production mode. Never expose private notes.'})
 if target=='xchar':review.append({'path':'@xchar/definition','reason':'Map stable character definition and OOC guidance; select first message explicitly; keep memories and persona separate, test in a new chat.'})
 if target=='muahai':review.append({'path':'@muahai/core_data','reason':'Review official card editor and Core Data versus Look Like; preserve all greeting variants for selection. Do not equate V2 extensions or metadata with runtime support.'})
 if target=='harpy':review.append({'path':'@harpy/lore-and-remix','reason':'Verify actual editor fields and greeting selection, lore attachment and activation, separate persona and group settings, and creator permission before remix; do not infer native import or publication rights.'})
 if target=='clankworld':review.append({'path':'@clankworld/scenes-and-rules','reason':'Verify actual Character Prompt, Scene Prompt, initial messages and dialogue fields against the current editor; review scene cast and participant roles. Prompt instructions are not executable mechanics. No native import assumed.'})
 draft=new_draft(target,kind,s,r)
 return plan_result(source,'chara_card_v2','editor-draft',draft,[{'source':'/data/'+k,'target':'/'+v} for k,v in m.items()],review)

def build_editor(request):
 try:
  p=plan_editor(request);errors=[];check_review(request,p,errors);d=validate_draft(request.get('draft'))
  if d!=p['draft']:errors.append('Draft mismatch; preserve mapping and replan before editorial adaptation')
  res=result(errors,d);res['scope']='Manual editor worksheet only; not a native import file or runtime equivalence';return res
 except (ValueError,TypeError,UnicodeError) as e:return result([str(e)])


def plan_lore(request,target,source):
 entries=source['entries'];out=[];mapping=[];review=[]
 if not isinstance(entries,dict) or not entries:raise ValueError('Expected nonempty minimal World Info entries')
 for uid,e in entries.items():
  if not isinstance(e,dict) or set(e)-{'key','content','comment','constant','disable'} or e.get('constant',False) is not False or e.get('disable',False) is not False:raise ValueError('Only enabled keyword entries; resolve additional controls before migration')
  keys=e.get('key');body=e.get('content')
  if not literal_keys(keys, forbidden=('*',)) or not isinstance(body,str) or any(x.lstrip().startswith('@@') for x in body.splitlines()):raise ValueError('Only literal keywords and static text; no decorators or wildcard translation')
  path='/entries/'+pointer(uid);mapping.append({'source':path,'target':'/sections/entries/'+str(len(out))});out.append({'name':e.get('comment'),'keywords':keys,'content':body});review.append({'path':path,'reason':'Check literal trigger behavior, visibility, content size and context competition in actual editor.'})
 if target=='caveduck':review.append({'path':'@caveduck/order','reason':'Preserve source registration order, verify pipe-separated literal triggers, untranslated keywords and maximum ten retrieved entries; 150 Basic entries, name 20, keyword 50, content 400 UTF-16 units per updated guide. Review actual activation in Prompt Watch.'})
 review.append({'path':'@'+target+'/lorebook','reason':'Manual worksheet only. Verify activation, attachment, privacy and actual editor limits; no native import.'})
 draft=new_draft(target,'lorebook',{'title':request.get('name'),'entries':out,'activation_plan':'Keyword activation; verify native matching and context budget before use.'})
 return plan_result(source,'sillytavern_world_info_minimal','editor-draft',draft,mapping,review)
