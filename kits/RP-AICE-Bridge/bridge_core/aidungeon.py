"""Reviewed static Story Card candidates; no scripts, upload, or scenario export."""
from .aid_contract import validate_cards, MAX_STORY_CARDS
from .lore_profiles import literal_keys
from .static_targets import check_review,result,plan_result,pointer
from copy import deepcopy

def plan_aid_cards(request):
    if not isinstance(request,dict):raise ValueError('Expected request object')
    source=request.get('source');mapping=[];review=[]
    if isinstance(source,list):
        draft=validate_cards(source);kind='aidungeon_story_cards'
        mapping=[{'source':'/'+str(i),'target':'/'+str(i)} for i in range(len(draft))]
    elif isinstance(source,dict) and set(source)=={'entries'} and isinstance(source['entries'],dict):
        if len(source['entries'])>MAX_STORY_CARDS:raise ValueError(f'Story Card collection exceeds {MAX_STORY_CARDS}; preserve source and revise complete collection')
        kind='sillytavern_world_info_minimal';draft=[]
        for uid,e in source['entries'].items():
            if not isinstance(e,dict) or set(e)-{'key','content','comment','constant','disable'} or e.get('constant',False) is not False or e.get('disable',False) is not False:raise ValueError('Only minimal enabled keyword entries; resolve all controls before conversion')
            keys=e.get('key');body=e.get('content');title=e.get('comment','')
            if not keys or not literal_keys(keys,forbidden=(',',)):raise ValueError('Expected unambiguous literal trigger list')
            if not isinstance(body,str) or not isinstance(title,str) or any(x.lstrip().startswith('@@') for x in body.splitlines()):raise ValueError('Expected static text; decorators require review')
            path='/entries/'+pointer(uid);idx=len(draft)
            draft.append({'keys':','.join(keys),'value':body,'title':title,'useForCharacterCreation':False})
            mapping.append({'source':path,'target':'/'+str(idx)})
            review.append({'path':path,'reason':'Check trigger matching, entry identity, visibility and context; no runtime equivalence. Select a type in editor if needed.'})
        draft=validate_cards(draft)
    else:raise ValueError('Expected Story Card array or minimal unwrapped World Info')
    review.append({'path':'@aidungeon/replacement','reason':'Import replaces all existing cards (maximum 5000). Back up first; verify complete intended collection, exact trigger behavior, notes and character creator settings.'})
    return plan_result(source,kind,'aidungeon-story-cards',draft,mapping,review)

def build_aid_cards(request):
    try:
        p=plan_aid_cards(request);errors=[];check_review(request,p,errors)
        if request.get('replacement_acknowledged') is not True:errors.append('Explicit replacement acknowledgement required')
        cards=validate_cards(request.get('cards'))
        if cards!=p['draft']:errors.append('Preserve exact mapped content; revise source and replan for edits')
        return result(errors,cards)
    except (ValueError,TypeError,UnicodeError) as e:return result([str(e)])
