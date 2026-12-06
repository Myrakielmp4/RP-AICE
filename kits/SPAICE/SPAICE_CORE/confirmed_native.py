"""One-owner native-shaped Luau recurrence/action candidate; local Lua tests only."""
import json,re
from advanced_state import digest
from dynamic_state import simulate
from .editor_plan import audit_editor_plan


def _token(p):return digest(['saucepan-packed/v1',{k:v for k,v in p.items() if k!='events'}])[:24]

def _dice(p):
    return any(s['op']=='roll' for a in p['actions'].values() for s in a['steps'])

def _validate(p):
    if p.get('events')!=[]:raise ValueError('Fresh baseline required')
    simulate(p)
    i=p['initial'];d=p['dynamics']
    if len(i['resources']) not in range(1,7) or len(d['recurring'])>8:raise ValueError('Packed owner capacity: 1–6 resources, up to 8 recurrences')
    if any([p['links'],p['quests'],p['effects'],i['flags'],i['quests'],i['effects'],i['deadlines'],i['cooldowns'],d['modifiers'],d['grids'],d['positions'],d['objectives'],d['failed']]) or len(p['places'])!=1:raise ValueError('Unsupported domain; no silent degradation')
    for a in p['actions'].values():
        if a['cooldown'] or any(a['requires'].values()) or any(s['op'] not in {'advance','resource','transfer','produce','roll'} for s in a['steps']):raise ValueError('Unsupported action')
        draws=[s['id'] for s in a['steps'] if s['op']=='roll']
        if len(set(draws))!=len(draws):raise ValueError('Duplicate draw ID within action')


def _encode(p,attempt,rev,minute,status,values,seed=None,last=0):
    if _dice(p):
        return '|'.join(['v2',_token(p),str(attempt),str(rev),str(minute),status,','.join(str(values[k]) for k in sorted(values)),str(seed),str(last)])
    return '|'.join(['v1',_token(p),str(attempt),str(rev),str(minute),status,','.join(str(values[k]) for k in sorted(values))])


def decode(p,s):
    _validate(p)
    if not isinstance(s,str) or len(s)>200:raise ValueError('Invalid packed state')
    dice=_dice(p);seed=last=None;raw_state=s
    if dice:
        parts=s.rsplit('|',2)
        if len(parts)!=3 or not parts[0].startswith('v2|') or not all(re.fullmatch(r'0|[1-9][0-9]{0,9}',x) for x in parts[1:]):raise ValueError('Invalid random state')
        seed,last=map(int,parts[1:]);s='v1'+parts[0][2:]
        if not 1<=seed<2147483647 or not 0<=last<=1000 or (last==0 and seed!=p['initial']['seed']):raise ValueError('Invalid random state')
    m=re.fullmatch(r'v1\|([0-9a-f]{24})\|(0|[1-9][0-9]?)\|(0|[1-9][0-9]?)\|(0|[1-9][0-9]{0,6})\|([icb])\|([0-9,]+)',s)
    if not m or m[1]!=_token(p):raise ValueError('Invalid scope/state')
    n,r,t=map(int,m.group(2,3,4));keys=sorted(p['initial']['resources']);raw=m[6].split(',')
    if len(raw)!=len(keys) or any(not re.fullmatch(r'0|[1-9][0-9]{0,6}',v) for v in raw):raise ValueError('Invalid balances')
    v=dict(zip(keys,map(int,raw)));initial=p['initial'];status=m[5]
    if not 0<=r<=n<=64 or not initial['minute']<=t<=1000000 or any(not 0<=v[k]<=initial['resources'][k]['capacity'] for k in keys) or (n==0)!=(status=='i') or (status=='c' and r==0) or (status=='b' and r==n):raise ValueError('Invalid state')
    if r==0 and (t!=initial['minute'] or any(v[k]!=initial['resources'][k]['value'] for k in keys)):raise ValueError('Invalid baseline')
    result=dict(attempt=n,revision=r,minute=t,status={'i':'initialized','c':'committed','b':'blocked'}[status],resources=v)
    if dice:
        if (r==0 and (seed!=initial['seed'] or last!=0)) or _encode(p,n,r,t,status,v,seed,last)!=raw_state:raise ValueError('Invalid random baseline')
        result.update(seed=seed,last_draw=last or None)
    return result


def _lua(v):
    if type(v) is int:return str(v)
    if type(v) is str:return json.dumps(v,ensure_ascii=True)
    if type(v) is list:return '{'+','.join(map(_lua,v))+'}'
    if type(v) is dict:return '{'+','.join('['+_lua(k)+']='+_lua(x) for k,x in sorted(v.items()))+'}'
    raise ValueError('Unsupported Lua literal')


def pack(p,*,public_only=False):
    if public_only is not True:raise ValueError('Review all state and rules as model-visible')
    _validate(p);i=p['initial'];keys=sorted(i['resources']);tag=_token(p)
    initial=_encode(p,0,0,i['minute'],'i',{k:i['resources'][k]['value'] for k in keys},i['seed'])
    payload={'tag':tag,'keys':keys,'caps':{k:i['resources'][k]['capacity'] for k in keys},'initial':initial,'minute':i['minute'],'actions':{k:a['steps'] for k,a in p['actions'].items()},'rules':[v for _,v in sorted(p['dynamics']['recurring'].items())]}
    code=LUA.replace('PAYLOAD',_lua(payload),1)
    if _dice(p):
        payload.update(seed=i['seed'])
        code=DICE_LUA.replace('PAYLOAD',_lua(payload),1)
    var={'id':'rpa_state','name':'Confirmed resource state','type':'text','default':initial,'hide_from_status':True}
    rule={'id':'rpa_confirmed','kind':'script','condition':{'op':'always'},'writes':['rpa_state'],'code':code}
    plan={'schema':'spaice.editor-plan/v1','variables':[var],'rules':{'before':[rule],'after':[]},'lorebooks':[]}
    draft={'name':'Confirmed resource owner','description':'Reviewed numbered actions, time, resource changes and recurrences.','short_description':'Standalone resource owner.','user_instructions':'Use only confirmed numbered actions.','fallback_user_instructions':'Keep state conditional; do not infer time or player intent.','definition':{'variables':[var],'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'type':'logic','id':rule['id'],'label':'Confirmed resource owner','condition':{'type':'always'},'actions':[{'type':'run_code','code':code}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    return {'token':tag,'native_verified':False,'ready':audit_editor_plan(plan)['ready'],'initial_state':{'rpa_state':initial},'portfolio_row':{'id':'rpa_confirmed','purpose':'Single owner for reviewed resource plan','state_ownership':{'rpa_state':'rpa_confirmed.rpa_state'},'requires_playbooks':[],'plan':plan},'playbook_request':{'draft':draft,'metadata':{},'reviewed':False}}

LUA=r'''local p=PAYLOAD
if type(state)~="table" or type(state.rpa_state)~="string" or #state.rpa_state>200 or type(user_message)~="string" or #user_message>100 then return {} end
local function encode(n,r,t,status,v)
 local vals={}
 for _,k in ipairs(p.keys) do vals[#vals+1]=string.format("%d",v[k]) end
 return "v1|"..p.tag.."|"..string.format("%d|%d|%d|",n,r,t)..status.."|"..table.concat(vals,",")
end
local tag,n,r,t,status,raw=state.rpa_state:match("^v1|([0-9a-f]+)|([0-9]+)|([0-9]+)|([0-9]+)|([icb])|([0-9,]+)$")
if tag~=p.tag or not n or #n>2 or #r>2 or #t>7 then return {} end
n,r,t=tonumber(n),tonumber(r),tonumber(t)
if n>64 or r>n or t<p.minute or t>1000000 or (n==0)~=(status=="i") or (status=="c" and r==0) or (status=="b" and r==n) then return {} end
local v={};local count=0
for value in raw:gmatch("[^,]+") do
 count=count+1;local k=p.keys[count]
 if not k or #value>7 then return {} end
 local z=tonumber(value);if not z or z<0 or z>p.caps[k] then return {} end;v[k]=z
end
if count~=#p.keys or encode(n,r,t,status,v)~=state.rpa_state or (r==0 and encode(0,0,t,"i",v)~=p.initial) then return {} end
local seq,rev,action=user_message:match("^%[rpa:"..p.tag..":([1-9][0-9]*):([0-9]+):([a-z][a-z0-9_]*)%]$")
if not seq or #seq>2 or #rev>2 or #action>32 then return {} end
seq,rev=tonumber(seq),tonumber(rev)
if seq~=n+1 or seq>64 or rev>64 or not p.actions[action] or user_message~=("[rpa:"..p.tag..":"..seq..":"..rev..":"..action.."]") then return {} end
local old={};for _,k in ipairs(p.keys) do old[k]=v[k] end;local oldt=t
local function change(k,delta)
 local x=v[k]+delta;if x<0 or x>p.caps[k] then return false end;v[k]=x;return true
end
local function advance(minutes)
 local target=t+minutes;if target>1000000 then return false end
 local nextdue={};local ticks=0
 for j,q in ipairs(p.rules) do
  local elapsed=math.min(t,q.last);local done=elapsed<q.first and 0 or math.floor((elapsed-q.first)/q.interval)+1
  ticks=ticks+done;nextdue[j]=q.first+done*q.interval
 end
 while true do
  local index=nil;local due=target+1
  for j,q in ipairs(p.rules) do if nextdue[j]<=q.last and nextdue[j]<due then due=nextdue[j];index=j end end
  if not index then break end
  ticks=ticks+1;if ticks>4096 then return false end
  local q=p.rules[index];local active=not q.when or v[q.when.resource]>=q.when.minimum
  local x=v[q.resource]+(active and q.delta or 0)
  if q.policy=="block" and (x<0 or x>p.caps[q.resource]) then return false end
  v[q.resource]=math.max(0,math.min(p.caps[q.resource],x));nextdue[index]=due+q.interval
 end
 t=target;return true
end
local ok=rev==r
if ok then for _,a in ipairs(p.actions[action]) do
 if a.op=="advance" then ok=advance(a.minutes)
 elseif a.op=="resource" then ok=change(a.id,a.delta)
 elseif a.op=="transfer" then ok=change(a.source,-a.amount) and change(a.target,a.amount)
 elseif a.op=="produce" then
  for k,x in pairs(a.inputs) do if not change(k,-x) then ok=false;break end end
  if ok then for k,x in pairs(a.outputs) do if not change(k,x) then ok=false;break end end end
 else ok=false end
 if not ok then break end
end end
local result=ok and encode(seq,r+1,t,"c",v) or encode(seq,r,oldt,"b",old)
if #result>200 then return {} end
return {rpa_state=result}
'''

# Preserve the v1 state wire format; specialize a fixed local source template.
# Reject stale patch anchors at development time instead of silently emitting a broken variant.
def _dice_source(source):
    patches = (
        ('local function encode(n,r,t,status,v)', 'local function encode(n,r,t,status,v,seed,last)'),
        ('return "v1|"..p.tag.."|"..string.format("%d|%d|%d|",n,r,t)..status.."|"..table.concat(vals,",")', 'return "v2|"..p.tag.."|"..string.format("%d|%d|%d|",n,r,t)..status.."|"..table.concat(vals,",")..string.format("|%d|%d",seed,last)'),
        ('local tag,n,r,t,status,raw=state.rpa_state:match("^v1|([0-9a-f]+)|([0-9]+)|([0-9]+)|([0-9]+)|([icb])|([0-9,]+)$")', 'local tag,n,r,t,status,raw,seed,last=state.rpa_state:match("^v2|([0-9a-f]+)|([0-9]+)|([0-9]+)|([0-9]+)|([icb])|([0-9,]+)|([0-9]+)|([0-9]+)$")\nif not seed or #seed>10 or #last>4 then return {} end\nseed,last=tonumber(seed),tonumber(last)\nif seed<1 or seed>=2147483647 or last>1000 or (last==0 and seed~=p.seed) then return {} end'),
        ('encode(n,r,t,status,v)~=state.rpa_state', 'encode(n,r,t,status,v,seed,last)~=state.rpa_state or (r==0 and (seed~=p.seed or last~=0))'),
        ('encode(0,0,t,"i",v)~=p.initial', 'encode(0,0,t,"i",v,seed,last)~=p.initial'),
        ('local oldt=t', 'local oldt=t;local oldseed,oldlast=seed,last'),
        (' elseif a.op=="produce" then', ' elseif a.op=="roll" then\n  local bound=math.floor(2147483646/a.sides)*a.sides;local raw=-1\n  for j=1,64 do seed=(seed*48271)%2147483647;raw=seed-1;if raw<bound then break end end\n  ok=raw>=0 and raw<bound;if ok then last=raw%a.sides+1 end\n elseif a.op=="produce" then'),
        ('encode(seq,r+1,t,"c",v) or encode(seq,r,oldt,"b",old)', 'encode(seq,r+1,t,"c",v,seed,last) or encode(seq,r,oldt,"b",old,oldseed,oldlast)'),
    )
    for old,new in patches:
        if source.count(old)!=1: raise RuntimeError('Packed dice template anchor mismatch')
        source=source.replace(old,new,1)
    return source

DICE_LUA=_dice_source(LUA)
