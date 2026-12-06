"""Optional fictional clock and needs pack; no elapsed time inferred from turns."""
import re
from copy import deepcopy
from .editor_plan import audit_editor_plan
DEFAULT={'hunger':2,'thirst':3,'fatigue':1}
MAX_HOUR=1000000
MAX_STEP=168

def rates_for(options):
    if not isinstance(options,dict):raise ValueError('Expected options object')
    r=options.get('rates',{})
    if not isinstance(r,dict) or any(k not in DEFAULT or type(v) is not int or not 0<=v<=100 for k,v in r.items()):raise ValueError('Rates must be integer 0–100 for known needs')
    return {**DEFAULT,**r}

def advance(state,message,rates=None):
    r=rates_for({'rates':rates} if rates is not None else {})
    if not isinstance(state,dict) or any(type(state.get(k)) is not int or not 0<=state[k]<=limit for k,limit in [('story_hour',MAX_HOUR)]+[(k,100) for k in DEFAULT]):return {}
    if not isinstance(message,str):return {}
    m=re.fullmatch(r'\[ure:(hour|hunger|thirst|fatigue)=([0-9]{1,7})\]',message)
    if not m:return {}
    k,v=m[1],int(m[2])
    if k!='hour':return {k:v} if 0<=v<=100 and v!=state[k] else {}
    elapsed=v-state['story_hour']
    if not 0<elapsed<=MAX_STEP or v>MAX_HOUR:return {}
    return {'story_hour':v,**{k:min(100,state[k]+elapsed*r[k]) for k in DEFAULT}}

def clock_pack(options):
    r=rates_for(options)
    vs=[{'id':'story_hour','name':'Story Hour','type':'number','default':0,'min':0,'max':MAX_HOUR,'integer':True}]+[{'id':k,'name':k.title()+' Index','type':'number','default':0,'min':0,'max':100,'integer':True} for k in DEFAULT]
    code='''-- SPAICE: explicit absolute fictional clock; no message-count inference.
if type(state) ~= "table" or type(user_message) ~= "string" then return {} end
local function valid(v, max)
    return type(v) == "number" and v >= 0 and v <= max and v % 1 == 0
end
if not valid(state.story_hour, 1000000) or not valid(state.hunger, 100) or not valid(state.thirst, 100) or not valid(state.fatigue, 100) then return {} end
local key, raw = string.match(user_message, "^%[ure:([a-z_]+)=(%d+)%]$")
if not key or #raw > 7 then return {} end
local n = tonumber(raw)
if key == "hour" then
    local elapsed = n - state.story_hour
    if n > 1000000 or elapsed <= 0 or elapsed > 168 then return {} end
    return {story_hour=n, hunger=math.min(100, state.hunger+elapsed*HUNGER), thirst=math.min(100, state.thirst+elapsed*THIRST), fatigue=math.min(100, state.fatigue+elapsed*FATIGUE)}
end
if n > 100 then return {} end
if key == "hunger" and n ~= state.hunger then return {hunger=n} end
if key == "thirst" and n ~= state.thirst then return {thirst=n} end
if key == "fatigue" and n ~= state.fatigue then return {fatigue=n} end
return {}
'''
    for k,v in r.items():code=code.replace(k.upper(),str(v))
    chapters=[{'key':'baseline','title':'Clock and needs — explicit game abstraction','text':'Story Hour is an absolute fictional elapsed-hour counter. Hunger, thirst and fatigue are optional abstract game indices, not medical measurements. Apply elapsed time only after an explicit agreed OOC update. Eating, drinking and rest require established events and explicit relief updates. Do not invent player symptoms or actions.','default_enabled':True},{'key':'needs_high','title':'Clock and needs — high needs','text':'When any tracked need reaches 80 or more, make plausible relief options available without forcing the player to consume, rest, or accept an outcome. Interpret the indices in the established setting and species.','default_enabled':False,'condition':{'op':'any','conditions':[{'op':'gte','variable':k,'value':80} for k in DEFAULT]}}]
    plan={'schema':'spaice.editor-plan/v1','variables':vs,'rules':{'before':[{'id':'clock_control','kind':'script','condition':{'op':'always'},'writes':[v['id'] for v in vs],'code':code}],'after':[]},'lorebooks':[{'key':'clock','default_enabled':True,'chapters':[{k:v for k,v in c.items() if k!='text'} for c in chapters]}]}
    draft={'name':'URE — Clock and Needs','description':'Optional explicit elapsed-time simulation with bounded fictional needs.','short_description':'Confirmed story time and abstract needs.','user_instructions':'Use standalone [ure:hour=N] to set absolute elapsed hours, or [ure:hunger=N], [ure:thirst=N], [ure:fatigue=N] for confirmed relief or correction.','fallback_user_instructions':chapters[0]['text'],'definition':{'variables':deepcopy(vs),'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'type':'logic','id':'clock_control','label':'Confirmed clock and needs','condition':{'type':'always'},'actions':[{'type':'run_code','code':code}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    return {'ready':audit_editor_plan(plan)['ready'],'plan':plan,'rates':r,'native_verified':False,'playbook_request':{'draft':draft,'metadata':{},'reviewed':False},'lorebook_request':{'draft':{'name':draft['name'],'content':[{'title':c['title'],'text':c['text']} for c in chapters]},'metadata':{'short_description':'Clock and needs reference.','tags':[],'fandom_tags':[],'nsfw':False,'very_nsfw':False},'reviewed':False},'setup':['Choose fictional rates and initial state; defaults are optional game choices.','Create lorebook, attach actual IDs, configure high-needs Enable if gate in editor.','Standalone pack: do not stack with overlapping URE needs variables; integrate deliberately into one Playbook.','Test absolute hour replay, boundary and relief in Logic Tester. No native execution certified.']}
