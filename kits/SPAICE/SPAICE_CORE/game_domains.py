"""Independent deterministic game domains; no paid LLM, external state or host RNG.
RPS1 primitive field fragments are provided for owner integration, not a complete save adapter.
"""
import re
from .editor_plan import audit_editor_plan

MAX_SEQ=1000000
MOD=2147483647
SPECS={
 'calendar':({'day':(1,1,99999),'minute':(480,0,1439)},'Explicit elapsed minutes, day and time. Weekday derived from day 1 = Monday if desired. No implicit turn duration.'),
 'dice':({'rng':(1,1,MOD-1),'result':(0,-1000,3000)},'Seeded non-cryptographic dice, 1–20 dice, 1–100 sides, optional signed modifier up to 1000. Only the last total is retained.'),
 'inventory':({'items':('',None,200)},'Canonical sorted compact item_id:quantity records. Fictional inventory, quantities 1–999, at most 200 ASCII bytes. Confirm item identity and acquisition before applying commands.')}

def spec(key):
    if not isinstance(key,str) or key not in SPECS:raise ValueError('Unknown game domain')
    fields,guide=SPECS[key];return {**fields,'seq':(0,0,MAX_SEQ)},guide

def items_read(text):
    if not isinstance(text,str) or len(text)>200:return None
    if not text:return {}
    out={}
    for part in text.split(','):
        m=re.fullmatch(r'([a-z][a-z0-9_]{0,15}):([1-9][0-9]{0,2})',part)
        if not m or m[1] in out:return None
        out[m[1]]=int(m[2])
    return out if items_write(out)==text else None

def items_write(items):return ','.join(f'{k}:{items[k]}' for k in sorted(items))

def step(key,state,message):
    fields,_=spec(key)
    if not isinstance(state,dict) or not isinstance(message,str) or len(message)>100:return {}
    for k,(default,lo,hi) in fields.items():
        v=state.get(k)
        if lo is None:
            if items_read(v) is None:return {}
        elif type(v) is not int or not lo<=v<=hi:return {}
    m=re.fullmatch(r'\[gd:'+key+r'=([1-9][0-9]{0,6}):([a-z]+):([^\r\n\[\]]+)\]',message)
    if not m or int(m[1])!=state['seq']+1 or int(m[1])>MAX_SEQ:return {}
    seq,op,raw=int(m[1]),m[2],m[3]
    if key=='calendar':
        if op!='advance' or not re.fullmatch(r'[1-9][0-9]{0,4}',raw) or int(raw)>10080:return {}
        days,minute=divmod(state['minute']+int(raw),1440);day=state['day']+days
        if day>99999:return {}
        return {'seq':seq,'day':day,'minute':minute}
    if key=='dice':
        m=re.fullmatch(r'([1-9][0-9]?)d([1-9][0-9]{0,2})(?:([+-])([1-9][0-9]{0,3}))?',raw)
        if op!='roll' or not m:return {}
        n,sides,modifier=int(m[1]),int(m[2]),int(m[4] or 0)
        if n>20 or sides>100 or modifier>1000:return {}
        rng=state['rng'];total=modifier*(-1 if m[3]=='-' else 1);limit=(MOD-1)//sides*sides
        for _ in range(n):
            for _ in range(32):
                rng=rng*48271%MOD
                if rng-1<limit:total+=(rng-1)%sides+1;break
            else:return {}
        return {'seq':seq,'rng':rng,'result':total}
    m=re.fullmatch(r'([a-z][a-z0-9_]{0,15}):([1-9][0-9]{0,2})',raw)
    if op not in ('add','take') or not m:return {}
    items=items_read(state['items']);v=items.get(m[1],0)+int(m[2])*(1 if op=='add' else -1)
    if not 0<=v<=999:return {}
    if v:items[m[1]]=v
    else:items.pop(m[1],None)
    text=items_write(items)
    return {'seq':seq,'items':text} if len(text)<=200 else {}

COMMON='''if type(state)~="table" or type(user_message)~="string" or #user_message>100 then return {} end
local function bounded(v,lo,hi) return type(v)=="number" and v>=lo and v<=hi and v%1==0 end
if not bounded(state.seq,0,1000000) then return {} end
'''
BODIES={
'calendar':'''if not bounded(state.day,1,99999) or not bounded(state.minute,0,1439) then return {} end
if op~="advance" or not raw:match("^[1-9][0-9]*$") or #raw>5 then return {} end
local n=tonumber(raw)
if n>10080 then return {} end
local t=state.minute+n
local day=state.day+math.floor(t/1440)
if day>99999 then return {} end
return {seq=seq,day=day,minute=t%1440}
''',
'dice':'''if not bounded(state.rng,1,2147483646) or not bounded(state.result,-1000,3000) or op~="roll" then return {} end
local n,sides,sign,mod=raw:match("^([1-9][0-9]*)d([1-9][0-9]*)([+-])([1-9][0-9]*)$")
if not n then n,sides=raw:match("^([1-9][0-9]*)d([1-9][0-9]*)$"); mod="0" end
if not n or #n>2 or #sides>3 or #mod>4 then return {} end
n,sides,mod=tonumber(n),tonumber(sides),tonumber(mod)
if n>20 or sides>100 or mod>1000 then return {} end
local rng=state.rng
local total=sign=="-" and -mod or mod
local limit=math.floor(2147483646/sides)*sides
for i=1,n do
 local accepted=false
 for j=1,32 do
  rng=(rng*48271)%2147483647
  if rng-1<limit then total=total+(rng-1)%sides+1; accepted=true; break end
 end
 if not accepted then return {} end
end
return {seq=seq,rng=rng,result=total}
''',
'inventory':'''if type(state.items)~="string" or #state.items>200 then return {} end
local function parse(s)
 local k,v=s:match("^([a-z][a-z0-9_]*):([1-9][0-9]*)$")
 if not k or #k>16 or #v>3 then return nil end
 return k,tonumber(v)
end
local function encode(t)
 local keys,rows={},{}
 for k in pairs(t) do keys[#keys+1]=k end
 table.sort(keys)
 for _,k in ipairs(keys) do rows[#rows+1]=k..":"..t[k] end
 return table.concat(rows,",")
end
local items={}
for row in state.items:gmatch("[^,]+") do
 local k,v=parse(row)
 if not k or items[k] then return {} end
 items[k]=v
end
if encode(items)~=state.items or (op~="add" and op~="take") then return {} end
local k,n=parse(raw)
if not k then return {} end
local v=(items[k] or 0)+(op=="add" and n or -n)
if v<0 or v>999 then return {} end
if v==0 then items[k]=nil else items[k]=v end
local text=encode(items)
if #text>200 then return {} end
return {seq=seq,items=text}
'''}

def lua_code(key):
    spec(key)
    return COMMON+f'local seq,op,raw=user_message:match("^%[gd:{key}=([1-9][0-9]*):([a-z]+):([^%[%]\\r\\n]+)%]$")\n'+'''if not seq or #seq>7 then return {} end
seq=tonumber(seq)
if seq~=state.seq+1 or seq>1000000 then return {} end
'''+BODIES[key]

def pack(key):
    fields,guide=spec(key)
    variables=[{'id':k,'name':k.title(),'type':'text','default':v} if lo is None else {'id':k,'name':k.title(),'type':'number','default':v,'min':lo,'max':hi,'integer':True} for k,(v,lo,hi) in fields.items()]
    save_fields={k:({'type':'text','max_bytes':hi} if lo is None else {'type':'integer','min':lo,'max':hi}) for k,(_,lo,hi) in fields.items()}
    code=lua_code(key);name='Game Domain — '+key.title()
    rule={'id':key+'_step','kind':'script','condition':{'op':'always'},'writes':list(fields),'code':code}
    plan={'schema':'spaice.editor-plan/v1','variables':variables,'rules':{'before':[rule],'after':[]},'lorebooks':[]}
    draft={'name':name,'description':guide,'short_description':'Independent deterministic game domain.','user_instructions':'Use confirmed standalone numbered commands.','fallback_user_instructions':guide,'definition':{'variables':variables,'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'type':'logic','id':rule['id'],'label':name,'condition':{'type':'always'},'actions':[{'type':'run_code','code':code}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    commands={'calendar':'[gd:calendar=N:advance:MINUTES]','dice':'[gd:dice=N:roll:2d6+3]','inventory':'[gd:inventory=N:add:ITEM:QTY] or [gd:inventory=N:take:ITEM:QTY]'}
    return {'native_verified':False,'ready':audit_editor_plan(plan)['ready'],'initial_state':{k:v for k,(v,_,_) in fields.items()},'save_fields':save_fields,'commands':commands[key],'portfolio_row':{'id':key,'purpose':guide,'state_ownership':{k:key+'.'+k for k in fields},'requires_playbooks':[],'plan':plan},'playbook_request':{'draft':draft,'metadata':{},'reviewed':False},'setup':['Review and adapt the standalone owner. Do not stack with overlapping URE domains.','RPS1 field fragment only: integrate capture/load rules into owner, validate canonical inventory payload before restoration. No cross-Playbook atomic commit or visibility guaranteed.','No paid LLM rules. Test native scheduling and rollback.']}

# Canonical inventory semantics are additional to the generic primitive RPS1 schema.
# Verify them in *every* owner before accepting the full block.
INVENTORY_VALIDATOR='''local function gd_inventory_ok(text)
 if type(text)~="string" or #text>200 then return false end
 local previous,rows="",{}
 for row in text:gmatch("[^,]+") do
  local k,v=row:match("^([a-z][a-z0-9_]*):([1-9][0-9]*)$")
  if not k or #k>16 or #v>3 or k<=previous then return false end
  previous=k;rows[#rows+1]=row
 end
 return table.concat(rows,",")==text
end
'''

def save_portfolio():
    from .term_controls import load_rule,save_capture_rule
    from .chat_save import pack as chat_pack
    from .portfolio import audit_portfolio
    packs={k:pack(k) for k in SPECS}
    profile={'game':'game_domains_demo','ruleset':'v1','domains':{k:b['save_fields'] for k,b in packs.items()}}
    state={k:dict(b['initial_state']) for k,b in packs.items()}
    for k,b in packs.items():
        request={'profile':profile,'domain':k};load=load_rule(request);capture=save_capture_rule(request)
        action=load['rule']['actions'][0];marker='    if rp_chat_make_row(d.name,d.fields,out,lines[2])~=line then return nil end'
        if action['code'].count(marker)!=1:raise ValueError('RPS1 codec contract changed; review semantic validator integration')
        action['code']=INVENTORY_VALIDATOR+action['code'].replace(marker,marker+'\n    if d.name=="inventory" and not gd_inventory_ok(out.items) then return nil end')
        if k=='inventory':
            action=capture['rule']['actions'][0];marker='local line=rp_chat_row(state,checkpoint)'
            if action['code'].count(marker)!=1:raise ValueError('RPS1 capture contract changed')
            action['code']=INVENTORY_VALIDATOR+action['code'].replace(marker,'if type(state)~="table" or not gd_inventory_ok(state.items) then return {rps1_export="!invalid_state"} end\n'+marker)
        draft=b['playbook_request']['draft']['definition'];plan=b['portfolio_row']['plan'];draft['variables']=draft['variables']+[capture['variable'].copy()];plan['variables']=plan['variables']+[capture['variable'].copy()];b['portfolio_row']['state_ownership']['rps1_export']=k+'.rps1_export'
        for item,term in [(load,'/load'),(capture,'/save')]:
            r=item['rule'];draft['rules']['phase_1'].append(r);plan['rules']['before'].append({'id':r['id'],'kind':'script','condition':{'op':'message','source':'user','comparison':'contains','value':term},'code':r['actions'][0]['code'],'writes':item['writes']})
        b['ready']=audit_editor_plan(plan)['ready']
        b['setup'].append('This demonstration owner has integrated RPS1 capture/load. All owners check canonical inventory semantics; capture may overflow the 200-byte export field. Read/copy all exact lines; no automatic display or cross-owner atomicity verified.')
    return {'native_verified':False,'profile':profile,'packs':packs,'example_savestate':chat_pack(profile,state,'demo'),'audit':audit_portfolio({'playbooks':[b['portfolio_row'] for b in packs.values()]})}
