"""Reviewed portable V2 routes, with explicit destination and no native verification."""
from copy import deepcopy
from .portable_contract import validate
from .portable_limits import check_target
from .static_targets import plan_st_character, build_st_character, check_review, result
from .reverse import digest
TARGETS={'chub','agnai','rinchat','hammerai','character_tavern','animegf','risuai','chatterui','charactervault','talemate','tavernai','scyllachat','tavernstudio','airevival','chartale','errata','character_agent'}
TARGET_REVIEW={
    'character_agent':'Review launcher greeting, persona, attached lorebooks and memory scope, app tools and MCP permissions; use the dedicated card/book route for embedded lore or V3.',
    'tavernstudio':'Review duplicate-name resolution (rename/skip rather than implicit overwrite), world book bindings, presets, local or remote model and encrypted card handling.',
    'airevival':'Review persona compilation, macro substitutions and preview truncation; source text budget is conservative, not the compiled prompt length. Lorebooks, group-only greetings and extra assets are not imported.',
    'chartale':'Review private import, separate scenario variants and world/lorebook attachment, translations, creator rights and file size; no world activation equivalence asserted.',
    'errata':'Review conversion to character, guideline, knowledge and opening prose fragments; alternate openings must not become sequential events. Check generated fragment names and prompt placement.', 
    'risuai':'Review RisuAI module, scripts, lore activation and prompt settings separately; only text-only V2 is relayed here.',
    'chatterui':'Review mobile context capacity, local versus remote model settings, prompt formatting and alternate greetings.',
    'talemate':'Review detected cast and player selection, episodes, shared world and generated attributes; book activation metadata is not executed by Talemate.',
    'tavernai':'Review legacy v1 versus TavernAI 2 import, prompt settings and rooms; no TAI pack export or behavior equivalence claimed.',
    'scyllachat':'Review Lua and JavaScript trigger permissions, lore timing, presets and embedded assets separately; no scripts are executed by Bridge.',
    'charactervault':'Review visibility, creator rights, vault/library metadata and separate lorebook export before sharing.'
}
def plan_portable(request):
    if not isinstance(request,dict) or not isinstance(request.get('target'),str) or request['target'] not in TARGETS:raise ValueError('Unsupported portable destination')
    target=request['target'];source=request.get('source')
    if not isinstance(source,dict):raise ValueError('Expected source object')
    if source.get('spec')=='chara_card_v2':
        draft=check_target(target,validate(source))['data'];kind='chara_card_v2';mapping=[{'source':'/data/'+k,'target':k} for k in draft];review=[]
    else:
        p=plan_st_character(source);draft=p['draft'];kind=p['source_kind'];mapping=p['mapping'];review=p['review']
        check_target(target, {'spec':'chara_card_v2','spec_version':'2.0','data':draft})
    review=deepcopy(review)+[{'path':'@destination/'+target,'reason':('Review target editor, visibility, content warnings, prompt interpretation and alternate openings; no native equivalence claimed. '+TARGET_REVIEW.get(target,'')).strip()}]
    return {'schema':'rp-aice-bridge.portable-character-plan/v1','target':target,'source_kind':kind,'source_sha256':digest(source),'draft':draft,'mapping':mapping,'review':review,'native_verified':False,'free_release_status':'PROVISIONAL','status':'editorial_review_required'}
def build_portable(request):
    try:
        p=plan_portable(request);errors=[];check_review(request,p,errors)
        if p['source_kind']=='chara_card_v2':
            if 'data' in request and request['data']!=p['draft']:errors.append('V2 relay preserves source exactly; author changes in native tool before new plan')
            payload=validate(request['source'])
        else:
            base=plan_st_character(request['source']);res=request.get('resolutions',{})
            if errors:return result(errors)
            sub=dict(request,resolutions={x['path']:res[x['path']] for x in base['review']})
            b=build_st_character(sub)
            if not b['ready']:return b
            payload=validate(b['payload'])
        check_target(p['target'],payload)
        r=result(errors,payload);r['target']=p['target'];return r
    except (ValueError,TypeError,UnicodeError) as e:return result([str(e)])
