"""Universal Roleplay Engine starter, native-shaped candidate plus manual gates.
The script is authored, not executed here. No inferred native gate syntax.
"""
from copy import deepcopy
from .native import audit,is_uuid

NAME='Universal Roleplay Engine — Core'
BOOK='Universal Roleplay Engine — Narrative Reference'
COMMANDS={'[ure:ambient]':'ambient','[ure:quiet]':'quiet','[ure:event]':'event'}
CODE='''-- Explicit standalone OOC controls only; ignore ordinary prose and quotations.
if type(user_message) ~= "string" then return {} end
local msg = user_message
local modes = { ["[ure:ambient]"] = "ambient", ["[ure:quiet]"] = "quiet", ["[ure:event]"] = "event" }
if modes[msg] then return {event_mode = modes[msg]} end
local fields = {location = "scene_location", time = "time_anchor", goal = "scene_anchor"}
local key, value = string.match(msg, "^%\u005bure:([a-z]+)=([^%[%]\\r\\n]+)%\u005d$")
if key and fields[key] and value and #value <= 200 and string.find(value, "%S") then
    return {[fields[key]] = value}
end
return {}
'''
CORE='''Preserve established canon, location, time, objects and unresolved actions. The player owns their persona: do not invent their actions, speech, thoughts, feelings or decisions. Narrate NPCs and external consequences; allow a meaningful next action. A control marker is an OOC state instruction, not spoken dialogue or an in-world event. State anchors only supplement confirmed story facts; if unspecified use established history. Never reset facts merely because an anchor is absent. Quiet means no unsolicited disruptive event; ambient permits ordinary background activity; event permits a relevant opportunity, never forces one. Neither time nor relationships advance automatically per message. Keep explicit essential guidance in the Companion Core even when this lorebook is not retrieved.'''
CHAPTERS=[('core','Continuity and Player Agency',CORE),('scene','Scene Momentum and Consequences','Continue unfinished actions before introducing new ones. Respect travel duration, spatial layout, persistent objects and injuries. Use consequences grounded in established actions and setting rules. A quiet scene is valid; do not force closure, manufacture drama or skip a meaningful decision.'),('relationships','Character Initiative and Social Continuity','NPCs have distinct goals, voices and boundaries. Trust, familiarity, attraction and commitment are separate and develop from established interactions. Do not infer the player’s emotions, consent or intentions. Maintain conflicts and commitments when supported; a scene transition does not reset them.'),('events','Optional Context-Appropriate Events','When Event Mode is event, offer at most one fitting external opportunity as appropriate to the current scene. Do not interrupt an unresolved urgent action or manufacture danger. In ambient or quiet mode, do not treat this chapter as authorization for a new event. An event is an opportunity, not a predetermined outcome.'),('ambient','Ambient Detail','When appropriate, describe ordinary surroundings, background NPCs and local activity grounded in the setting. Keep background details subordinate to the active interaction. Do not impose a location change, relationship change or crisis. In quiet mode, minimize interruptions.')]

def make_ure(options):
    if not isinstance(options,dict):raise ValueError('Expected options object')
    if 'reviewed' in options and type(options['reviewed']) is not bool:raise ValueError('reviewed must be boolean')
    reviewed=options.get('reviewed',False)
    vars=[{'id':i,'name':n,'type':'text','default':d,'hide_from_status':False} for i,n,d in [('scene_location','Scene Location','Unspecified. Use the established location.'),('time_anchor','Time Anchor','Unspecified. Use the established story time.'),('scene_anchor','Scene Anchor','Unspecified. Continue the current activity.'),('event_mode','Event Mode','ambient')]]
    lore={'name':BOOK,'content':[{'title':t,'text':v} for _,t,v in CHAPTERS]}
    native={'name':NAME,'description':'Universal continuity and player-led narrative pacing. Explicit OOC state controls; no additional LLM calls.','short_description':'Continuity, scene anchors and optional events.','user_instructions':'Standalone OOC commands: [ure:ambient], [ure:quiet], [ure:event], [ure:location=TEXT], [ure:time=TEXT], [ure:goal=TEXT]. Use only when you intend to update an anchor.','fallback_user_instructions':'Use established story facts and preserve player agency.','definition':{'variables':deepcopy(vars),'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'type':'logic','id':'ure_control','label':'Explicit OOC state controls','condition':{'type':'always'},'actions':[{'type':'run_code','code':CODE}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    attached=options.get('attached_lorebook')
    if attached is not None:
        if not isinstance(attached,dict) or attached.get('name')!=BOOK or not is_uuid(attached.get('id')) or not isinstance(attached.get('access_level'),str) or not audit(attached)['structure_ok']:raise ValueError('Provide matching native lorebook backup with valid UUIDs')
        content=attached.get('content');expected={x['title']:x['text'] for x in lore['content']}
        if not isinstance(content,list) or len(content)!=len(expected) or any(not isinstance(x,dict) or not is_uuid(x.get('id')) or expected.get(x.get('title'))!=x.get('text') for x in content) or len({x['title'] for x in content})!=len(expected):raise ValueError('Lorebook content must match this URE edition exactly; attach edited books manually')
        bid=attached['id'];native['lorebook_ids']=[bid];native['lorebooks']=[{'id':bid,'name':BOOK,'access_level':attached['access_level'],'chapters':[{'id':c['id'],'title':c['title']} for c in content]}];native['definition']['starting_context']['lorebooks']=[{'lorebook_id':bid,'default_enabled':True,'chapters':[{'chapter_id':c['id']} for c in content]}]
    chapters=[]
    for key,title,_ in CHAPTERS:
        c={'key':key,'title':title,'default_enabled':key!='events'}
        if key=='events':c['condition']={'op':'eq','variable':'event_mode','value':'event'}
        if key=='ambient':c['condition']={'op':'eq','variable':'event_mode','value':'quiet'}
        chapters.append(c)
    plan={'schema':'spaice.editor-plan/v1','variables':deepcopy(vars),'rules':{'before':[{'id':'ure_control','kind':'script','condition':{'op':'always'},'code':CODE,'writes':[v['id'] for v in vars]}],'after':[]},'lorebooks':[{'key':'ure','default_enabled':True,'chapters':chapters}]}
    return {'native_verified':False,'scope':'Original URE starter; local native-shaped drafts and separate editor gate plan. No runtime or import certification.','playbook_request':{'draft':native,'metadata':{},'reviewed':reviewed},'lorebook_request':{'draft':lore,'metadata':{'short_description':'Continuity, agency, scene pacing and context-appropriate events.','tags':[],'fandom_tags':[],'nsfw':False,'very_nsfw':False},'reviewed':reviewed},'editor_plan':plan,'companion_core_addendum':CORE,'setup':['Review the two requests and build each independently. Import or create the lorebook first; obtain its actual exported IDs before binding. Do not treat locally generated IDs as remote references.','Attach the lorebook in the editor (or provide its matching backup to ure-pack). Verify actual IDs, ownership, and chapter selection.','Set Events initially disabled, Enabled when Event Mode equals event. Set Ambient Detail initially enabled, Disabled when Event Mode equals quiet. These gates are editor-only; the native candidate does not serialize them.','Add the essential Core addendum to the Companion Core and attach the Playbook. Run Logic Tester for exact controls, ordinary prose, unknown command, oversized input and mode transitions. Verify that status is actually exposed and that retrieval respects gates.'],'runtime_cases':[{'input':'[ure:quiet]','expected_updates':{'event_mode':'quiet'}},{'input':'[ure:location=Harbor]','expected_updates':{'scene_location':'Harbor'}},{'input':'She says "[ure:event]".','expected_updates':{}},{'input':'[ure:unknown=X]','expected_updates':{}},{'input':'[ure:goal='+('x'*201)+']','expected_updates':{}},{'input':'[ure:ambient]','expected_updates':{'event_mode':'ambient'}}]}
