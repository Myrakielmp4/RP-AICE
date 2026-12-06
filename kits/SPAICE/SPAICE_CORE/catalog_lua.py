"""Generate a self-contained Lua/Luau script from a validated catalog.
Uses only bounded primitive persistent state; no external library at runtime.
"""
import json
from .catalog_engine import Catalog
from .chat_adapter import adapter
from .builder import build
from .catalog_operations import Operations, GUIDE as OPS_GUIDE
from .catalog_economy import OperatingEconomy, GUIDE as ECON_GUIDE

def lua(v):
 if isinstance(v,bool):return 'true' if v else 'false'
 if isinstance(v,int):return str(v)
 if isinstance(v,str):
  # Only internal ASCII strings emitted by this generator.
  if not v.isascii():raise ValueError('Non-ASCII runtime literal')
  return json.dumps(v)
 if isinstance(v,list):return '{'+','.join(lua(x) for x in v)+'}'
 if isinstance(v,dict):return '{'+','.join('['+lua(k)+']='+lua(x) for k,x in v.items())+'}'
 raise ValueError('Unsupported literal')

COMMON=r'''
local function masks(m)
 if type(m)~="string" or #m~=width or not m:match("^[0-9a-f]+$") then return nil end
 local a={}
 for k,i in ipairs(ids) do if math.floor(tonumber(m:sub(math.floor((k-1)/4)+1,math.floor((k-1)/4)+1),16)/2^((k-1)%4))%2==1 then a[i]=true end end
 if #ids%4~=0 and tonumber(m:sub(-1),16)>=2^(#ids%4) then return nil end
 return a
end
local function mask(a)
 local out={}
 for k=1,#ids,4 do local n=0;for j=0,3 do if a[ids[k+j]] then n=n+2^j end end;out[#out+1]=string.format("%x",n) end
 return table.concat(out)
end
local function eligible(e,a)
 if e.review_required then return false end
 for _,i in ipairs(e.requires) do if not a[i] then return false end end
 for _,g in ipairs(e.groups) do local n=0;for _,i in ipairs(g.ids) do if a[i] then n=n+1 end end;if n<g.min then return false end end
 return true
end
local function budget_ok(b) for _,v in ipairs(budgets) do if b==v then return true end end;return false end
local function build_valid(s)
 if not budget_ok(s.budget) then return false end
 local a,r=masks(s.active),masks(s.reserve);if not a or not r then return false end
 local spent,counts,maj,n=0,{},{},0
 for _,i in ipairs(ids) do
  local e=items[i]
  if a[i] and r[i] then return false end
  if a[i] or r[i] then if e.review_required then return false end;spent=spent+e.cost end
  if a[i] then
   n=n+1;local k=e.sector;counts[k]=(counts[k] or 0)+1;maj[k]=(maj[k] or 0)+(e.major and 1 or 0)
   if counts[k]>caps[k] or maj[k]>1 then return false end
  end
 end
 if spent>s.budget then return false end
 local reached,count={},0
 for _=1,#ids do
  local changed=false
  for _,i in ipairs(ids) do if a[i] and not reached[i] and eligible(items[i],reached) then reached[i]=true;count=count+1;changed=true end end
  if not changed then break end
 end
 return count==n
end
local function operational(s)
 local a=masks(s.active)
 if not ops_mode then return a end
 local d=masks(s.damage);local reached={}
 for _=1,#ids do
  local changed=false
  for _,i in ipairs(ids) do if a[i] and not d[i] and not reached[i] and eligible(items[i],reached) then reached[i]=true;changed=true end end
  if not changed then break end
 end
 return reached
end
local function extra_valid(s)
 if not ops_mode then return true end
 local a,r,d=masks(s.active),masks(s.reserve),masks(s.damage);if not d then return false end
 local spent=s.maintenance_spent;if spent%repair_cost~=0 then return false end
 for _,i in ipairs(ids) do
  if d[i] and not a[i] and not r[i] then return false end
  if a[i] or r[i] then spent=spent+items[i].cost end
 end
 if econ_mode then
  if s.cycles>s.seq or (s.cycles>0 and not next(a) and not next(r)) then return false end
  local maxincome,maxupkeep=0,0
  for _,i in ipairs(ids) do if (a[i] or r[i]) and rates[i] then maxincome=maxincome+rates[i].income;maxupkeep=maxupkeep+rates[i].upkeep end end
  if s.income>s.cycles*maxincome or s.upkeep_spent>s.cycles*maxupkeep then return false end
  spent=spent+s.upkeep_spent-s.income
 end
 return spent<=s.budget
end
local function valid(s)
 if not rp_chat_row(s,"check") or not build_valid(s) or not extra_valid(s) then return false end
 if role=="maker" then
  if layout_mode and (type(s.layout)~="string" or #s.layout~=#caps or not s.layout:match("^[012]+$")) then return false end
  if #staff_ids>0 then
   if type(s.staffing)~="string" or #s.staffing~=#staff_ids or not s.staffing:match("^[0123]+$") then return false end
   local a=masks(s.active);for k,id in ipairs(staff_ids) do if s.staffing:sub(k,k)~="0" and not a[id] then return false end end
  end
  return true
 end
 if not s.loaded then for k,v in pairs(initial) do if s[k]~=v then return false end end;return true end
 local a,v=masks(s.active),masks(s.visited);if not v then return false end
 for _,i in ipairs(ids) do
  local e=items[i]
  if v[i] and (not a[i] or e.sector>s.ring) then return false end
  if a[i] and not v[i] and e.sector<s.ring then return false end
 end
 return s.event==0 or (s.integrity>0 and a[s.event] and not v[s.event] and items[s.event].sector==s.ring)
end
local function checksum(s)
 local a,b=1,0;for k=1,#s do a=(a+s:byte(k))%65521;b=(b+a)%65521 end
 return string.format("%08x",b*65536+a)
end
local function blueprint(s)
 local am,rm=s.active,s.reserve
 if ops_mode then
  local a,r,op=masks(s.active),masks(s.reserve),operational(s)
  for _,i in ipairs(ids) do if a[i] and not op[i] then r[i]=true end end
  am,rm=mask(op),mask(r)
 end
 local b=table.concat({"DBP1",catalog_hash,string.format("%d",s.budget),am,rm},"|")
 return "/blueprint "..b.."|"..checksum(b)
end
local function blueprint_read(msg)
 if msg:sub(1,11)~="/blueprint " then return nil end
 local p=rp_split(msg:sub(12),"|")
 if #p~=6 or p[1]~="DBP1" or p[2]~=catalog_hash or #p[3]>5 or not p[3]:match("^[1-9][0-9]*$") or p[6]~=checksum(table.concat(p,"|",1,5)) then return nil end
 local s={budget=tonumber(p[3]),active=p[4],reserve=p[5]};if not build_valid(s) then return nil end;return s
end
local function copy(s) local t={};for k,v in pairs(s) do t[k]=v end;return t end
local function projected(s)
 local a,r,op=masks(s.active),masks(s.reserve),operational(s);local income,upkeep,cash=0,0,s.budget+s.income-s.upkeep_spent-s.maintenance_spent
 for _,id in ipairs(ids) do
  local rate=rates[id];if a[id] or r[id] then cash=cash-items[id].cost end
  if rate then if op[id] then income=income+rate.income end;if a[id] or r[id] then upkeep=upkeep+rate.upkeep end end
 end
 return income,upkeep,cash
end
local function cycle_report(s)
 local income,upkeep,cash=projected(s);local t=copy(s);t.seq=s.seq+1;t.cycles=s.cycles+1;t.income=s.income+income;t.upkeep_spent=s.upkeep_spent+upkeep
 local allowed=(next(masks(s.active)) or next(masks(s.reserve))) and valid(t)
 return string.format("cycles=%d; income=%d; upkeep=%d; net=%d; cash_after=%d; allowed=%s",s.cycles,income,upkeep,income-upkeep,cash+income-upkeep,allowed and "yes" or "no")
end
local function maker_report(s)
 local a,r,op=masks(s.active),masks(s.reserve),operational(s);local dp,d,w,ac,oc,rc=s.budget,0,0,0,0,0
 if ops_mode then dp=dp-s.maintenance_spent end
 if econ_mode then dp=dp+s.income-s.upkeep_spent end
 for _,i in ipairs(ids) do local e=items[i];if a[i] or r[i] then dp=dp-e.cost end;if a[i] then ac=ac+1 end;if r[i] then rc=rc+1 end;if op[i] then oc=oc+1;d=d+e.danger;w=w+e.worth end end
 return string.format("seq=%d; cash=%d; active=%d; operational=%d; reserve=%d; danger=%d; worth=%d",s.seq,dp,ac,oc,rc,d,w)
end
local function effective_room(s,id)
 local k=staff_index[id];if k then local n=tonumber(s.staffing:sub(k,k));if n>0 then return n end end;return room_assignments[id]
end
local function staff_report(s)
 local parts={};for k,id in ipairs(staff_ids) do parts[#parts+1]=string.format("%d:%s",id,s.staffing:sub(k,k)) end
 return "staff id:assigned-room="..table.concat(parts,",").."; 0=default"
end
local function inspect_report(s,id)
 local e=items[id];if not e then return "Unknown installation." end
 local a,r,op=masks(s.active),masks(s.reserve),operational(s)
 local damage=ops_mode and masks(s.damage) or {}
 local status=damage[id] and (a[id] and "damaged" or "reserve_damaged") or op[id] and "operational" or a[id] and "offline" or r[id] and "reserve" or "unowned"
 local allowed=eligible(e,a) and "yes" or "no"
 return string.format("id=%d; state=%s; cost=%d; sector=%d; danger=%d; worth=%d; prerequisites=%s; blocked=%s",id,status,e.cost,e.sector,e.danger,e.worth,allowed,e.review_required and "yes" or "no")..(layout_mode and string.format("; room=%d",effective_room(s,id)) or "")
end
local function updates(s)
 s.save_header="";s.save_row=""
 if role=="maker" then
  if chat_mode then s.report=maker_report(s) else s.blueprint_export="" end;local a,r=masks(s.active),masks(s.reserve);local dp,d,w,ac,rc=s.budget,0,0,0,0;local op=operational(s);if ops_mode then dp=dp-s.maintenance_spent end
  for _,i in ipairs(ids) do local e=items[i];if a[i] or r[i] then dp=dp-e.cost end;if a[i] then ac=ac+1 end;if op[i] then d=d+e.danger;w=w+e.worth end;if r[i] then rc=rc+1 end end
  if econ_mode then
   if #staff_ids==0 then s.dp_remaining=dp+s.income-s.upkeep_spent end;if not layout_mode then s.active_count=ac end
  else s.dp_remaining=dp;s.danger_total=d;s.worth_total=w;s.active_count=ac;s.reserve_count=rc end
 end
 return s
end
local s={};for k in pairs(initial) do s[k]=state[k] end
if not valid(s) then return {} end
local msg=user_message or ""
if type(msg)~="string" then return {} end
if chat_mode then
 if msg=="/status" then return {report=maker_report(s)} end
 if econ_mode and msg=="/cycleinfo" then return {report=cycle_report(s)} end
 if #staff_ids>0 and msg=="/staff" then return {report=staff_report(s)} end
 if layout_mode and msg=="/layout" then return {report="layout="..s.layout.."; 0=open; 1=linear; 2=fork"} end
 local inspected=msg:match("^/inspect ([1-9][0-9]*)$")
 if inspected and #inspected<=4 then return {report=inspect_report(s,tonumber(inspected))} end
end
if msg:sub(1,6)=="/load\n" then
 local t=rp_chat_load(msg);if not t or not valid(t) then return {} end
 local lines=rp_split(msg,"\n");if #lines[2]>190 or #lines[3]>200 then return {} end
 local cp=lines[2]:sub(#rp_head+1);if #cp>12 then return {} end
 return updates(t)
end
if msg:sub(1,5)=="/save" then
 local cp=msg:match("^/save ([a-z][a-z0-9_]*)$")
 if not cp or #cp>12 then return {save_header="!invalid_checkpoint",save_row=""} end
 local header="/load\n"..rp_head..cp;local row=rp_chat_row(s,cp)
 if not row or #header>200 or #row>200 then return {save_header="!overflow",save_row=""} end
 return {save_header=header,save_row=row}
end
if role=="maker" and not chat_mode and msg=="/blueprint" then return {blueprint_export=blueprint(s)} end
if role=="breaker" and not s.loaded then
 local b=blueprint_read(msg);if not b then return {} end
 local t=copy(s);for k,v in pairs(b) do t[k]=v end;t.loaded=true
 if valid(t) then return updates(t) end;return {}
end
if raid_mode and role=="maker" then
 local n,sec,level=msg:match("^/dc ([1-9][0-9]*) raid ([0-9]) ([123])$")
 if n then
  sec=tonumber(sec);level=tonumber(level)
  if #n>6 or tonumber(n)~=s.seq+1 or sec>#caps then return {} end
  local t=copy(s);t.seq=tonumber(n);local tested,d={},masks(s.damage);local before=operational(s);local attempts,damaged=0,0
  for _=1,raid_rounds do
   local op=operational(t);local targets={}
   for _,id in ipairs(ids) do if op[id] and not tested[id] and not staff_index[id] and (sec==0 or items[id].sector==sec) then targets[#targets+1]=id end end
   if #targets==0 then break end
   t.raid_rng=t.raid_rng*48271%2147483647;local id=targets[t.raid_rng%#targets+1];tested[id]=true;attempts=attempts+1
   local support=0;for _,j in ipairs(staff_ids) do if op[j] and items[j].sector==items[id].sector and effective_room(t,j)==effective_room(t,id) then support=support+1 end end
   local threshold=math.max(0,25*level-math.min(30,support*raid_bonus))
   t.raid_rng=t.raid_rng*48271%2147483647
   if t.raid_rng%100<threshold then d[id]=true;t.damage=mask(d);damaged=damaged+1 end
  end
  if attempts==0 or not valid(t) then return {} end
  local after=operational(t);local unavailable=0;for id in pairs(before) do if not after[id] then unavailable=unavailable+1 end end
  local result=updates(t);if chat_mode then result.report=result.report..string.format("; raid damaged=%d; unavailable=%d",damaged,unavailable) end;return result
 end
end
if #staff_ids>0 and role=="maker" then
 local n,id,r=msg:match("^/dc ([1-9][0-9]*) assign ([1-9][0-9]*) ([0123])$")
 if n then
  if #n>6 or #id>4 or tonumber(n)~=s.seq+1 then return {} end
  id=tonumber(id);local k=staff_index[id];local a=masks(s.active)
  if not k or not a[id] or s.staffing:sub(k,k)==r then return {} end
  local t=copy(s);t.seq=tonumber(n);t.staffing=s.staffing:sub(1,k-1)..r..s.staffing:sub(k+1);if valid(t) then return updates(t) end;return {}
 end
end
if layout_mode and role=="maker" then
 local n,sec,mode=msg:match("^/dc ([1-9][0-9]*) layout ([1-9]) ([012])$")
 if n then
  sec=tonumber(sec);if #n>6 or tonumber(n)~=s.seq+1 or sec>#caps or s.layout:sub(sec,sec)==mode then return {} end
  local t=copy(s);t.seq=tonumber(n);t.layout=s.layout:sub(1,sec-1)..mode..s.layout:sub(sec+1)
  if valid(t) then return updates(t) end;return {}
 end
end
if role=="maker" and msg:find(" batch ",1,true) then
 if #msg>640 then return {} end
 local seq,body=msg:match("^/dc ([1-9][0-9]*) batch ([a-z0-9:,]+)$")
 if not seq or #seq>6 or tonumber(seq)~=s.seq+1 then return {} end
 local parts=rp_split(body,",");if #parts<1 or #parts>32 then return {} end
 local a,r=masks(s.active),masks(s.reserve);local seen={}
 for _,part in ipairs(parts) do
  local op,id=part:match("^([a-z]+):([1-9][0-9]*)$")
  if not id or #id>4 then return {} end
  id=tonumber(id);if not items[id] or seen[id] then return {} end;seen[id]=true
  if op=="buy" and not a[id] and not r[id] then a[id]=true
  elseif op=="reserve" and not a[id] and not r[id] then r[id]=true
  elseif op=="store" and a[id] then a[id]=nil;r[id]=true
  elseif op=="activate" and r[id] then r[id]=nil;a[id]=true
  else return {} end
 end
 local t=copy(s);t.seq=tonumber(seq);t.active=mask(a);t.reserve=mask(r)
 if not valid(t) then return {} end;return updates(t)
end
local n,op,i=msg:match("^/dc ([1-9][0-9]*) ([a-z]+) ([1-9][0-9]*)$")
if not n then n,op=msg:match("^/dc ([1-9][0-9]*) ([a-z]+)$") end
if not n or #n>6 or tonumber(n)~=s.seq+1 or (i and #i>5) then return {} end
i=tonumber(i);local t=copy(s);t.seq=tonumber(n);local a,r=masks(s.active),masks(s.reserve)
if role=="maker" then
 if econ_mode and op=="cycle" and not i then
  if not next(a) and not next(r) then return {} end
  local income,upkeep=projected(s)
  t.cycles=s.cycles+1;t.income=s.income+income;t.upkeep_spent=s.upkeep_spent+upkeep
 elseif ops_mode and op=="raid" and not i then
  local op_set=operational(s);local targets={};for _,id in ipairs(ids) do if op_set[id] then targets[#targets+1]=id end end
  if #targets==0 then return {} end
  t.raid_rng=s.raid_rng*48271%2147483647
  local d=masks(s.damage);d[targets[t.raid_rng%#targets+1]]=true;t.damage=mask(d)
 elseif ops_mode and op=="repair" and i then
  local d=masks(s.damage);if not d[i] then return {} end
  d[i]=nil;t.damage=mask(d);t.maintenance_spent=t.maintenance_spent+repair_cost
 elseif op=="budget" and not next(a) and not next(r) and s.seq==0 and budget_ok(i) then t.budget=i
 elseif not items[i] then return {}
 elseif op=="buy" and not a[i] and not r[i] then a[i]=true
 elseif op=="reserve" and not a[i] and not r[i] then r[i]=true
 elseif op=="store" and a[i] then a[i]=nil;r[i]=true
 elseif op=="activate" and r[i] then r[i]=nil;a[i]=true
 else return {} end
 t.active=mask(a);t.reserve=mask(r)
else
 if i or s.integrity==0 then return {} end
 local v=masks(s.visited);local available={}
 for _,id in ipairs(ids) do if a[id] and not v[id] and items[id].sector==s.ring then available[#available+1]=id end end
 if op=="explore" and s.event==0 and #available>0 then t.rng=(s.rng*48271)%2147483647;t.event=available[t.rng%#available+1]
 elseif op=="next" and s.event==0 and #available==0 and s.ring<=#caps then t.ring=s.ring+1
 elseif (op=="resolve" or op=="avoid") and s.event~=0 then
  local e=items[s.event];v[s.event]=true;t.visited=mask(v);t.event=0
  if op=="resolve" then t.integrity=math.max(0,s.integrity-math.max(0,e.danger));if t.integrity>0 then t.loot=math.min(99999,s.loot+math.max(0,e.worth)) end
  else t.alertness=math.max(0,s.alertness-1) end
 elseif op=="heal" and s.event==0 and s.supplies>0 and s.integrity<5 then t.supplies=s.supplies-1;t.integrity=s.integrity+1
 else return {} end
end
if not valid(t) then return {} end
return updates(t)
'''

def script(c,role,chat_only=False):
 if not isinstance(c,Catalog):c=Catalog(c)
 initial=c.initial(role);p=c.profile(role)
 data={i:{k:v for k,v in e.items() if k not in ('id','name','kind')} for i,e in c.items.items()}
 locals_={'ids':c.ids,'items':data,'caps':c.spec['caps'],'budgets':c.spec['budgets'],'width':c.width,'role':role,'catalog_hash':c.hash,'initial':initial,'ops_mode':isinstance(c,Operations),'repair_cost':c.policy['repair_cost'] if isinstance(c,Operations) else 0,'econ_mode':isinstance(c,OperatingEconomy),'rates':c.rates if isinstance(c,OperatingEconomy) else {},'chat_mode':chat_only and role=='maker','layout_mode':hasattr(c,'layout_policy'),'room_assignments':getattr(c,'rooms',{}),'raid_mode':hasattr(c,'raid_policy'),'raid_rounds':getattr(c,'raid_policy',{}).get('rounds',0),'raid_bonus':getattr(c,'raid_policy',{}).get('staff_bonus',0),'staff_ids':getattr(c,'staff_ids',[]),'staff_index':{i:k+1 for i,k in getattr(c,'staff_index',{}).items()}}
 code=adapter({'profile':p,'domain':role})['code']+'\n'+''.join('local '+k+'='+lua(v)+'\n' for k,v in locals_.items())+'local function rp_catalog_turn()\n'+COMMON+'\nend\n'+r'''local result=rp_catalog_turn()
-- Transport outputs are one-turn snapshots; never offer an old packet as a new export.
if chat_mode and type(user_message)=="string" and result.report==nil and (user_message:sub(1,4)=="/dc " or user_message:sub(1,6)=="/load\n" or user_message:sub(1,6)=="/test\n") then result.report="Rejected; no gameplay change." end
for _,k in ipairs(chat_mode and {"save_header","save_row","report"} or {"save_header","save_row","blueprint_export"}) do
 if result[k]==nil and type(state[k])=="string" and state[k]~="" then result[k]="" end
end
return result
'''
 if chat_only:
  from .chat_runtime import wrap_script
  code=wrap_script(code)
 return code

GUIDE={
'maker':'Use exact /dc N buy ID, reserve ID, store ID, activate ID. /dc 1 budget B selects an allowed starting budget before any purchase. N is the next sequence. /dc N batch buy:ID,store:ID,reserve:ID,activate:ID supports 1–32 distinct IDs, all-or-nothing against the final build; no spaces between operations. All prices are catalog-owned. /blueprint emits the portable construction plan. Reserve is paid but inactive. Caps are hard in this prototype. Invalid commands do nothing.',
'breaker':'Paste a complete /blueprint DBP1 block in a fresh chat before playing. Use exact /dc N explore, resolve, avoid, next, heal. Explore chooses an unvisited installed option in the current sector. Resolve applies neutral technical encounter damage and reward; avoid spends alertness. Advance only when the sector is exhausted. Empty sectors stay empty. No further actions after zero integrity.'}
SAVE=' On /save NAME reproduce save_header then newline then save_row, exactly, in one closed code block. On /load restore from the pasted block. Do not fabricate exports or numeric state. On /blueprint (Maker) reproduce blueprint_export verbatim. Exports are valid only on the matching explicit command; never copy previous or stale outputs. The model must not issue commands for the player. If an export is unavailable, report unavailable.'

def native_candidate(c,role,chat_only=False):
 if not isinstance(c,Catalog):c=Catalog(c)
 if hasattr(c,'layout_policy') and not chat_only:raise ValueError('Layout requires chat-only RPS1; DBP1 loses topology')
 vs=[]
 for k,s in c.profile(role)['domains'][role].items():
  v={'id':k,'name':k,'default':c.initial(role)[k],'hide_from_status':False}
  if s['type']=='integer':v.update(type='number',integer=True,min=s['min'],max=s['max'])
  elif s['type']=='boolean':v.update(type='boolean',true_description='Plan loaded',false_description='Awaiting plan')
  else:v.update(type='text')
  vs.append(v)
 for k in ('save_header','save_row')+ ((('report',) if chat_only else ('blueprint_export',)) if role=='maker' else ()):
  vs.append({'id':k,'name':k,'type':'text','default':'','hide_from_status':False})
 if role=='maker':
  for k,default,lo,hi in [('dp_remaining',c.spec['default_budget'],0,99999),('danger_total',0,-16000,16000),('worth_total',0,-16000,16000),('active_count',0,0,160),('reserve_count',0,0,160)]:
   if isinstance(c,OperatingEconomy) and k not in ('dp_remaining','active_count'):continue
   if hasattr(c,'layout_policy') and k=='active_count':continue
   if hasattr(c,'staffing_policy') and k=='dp_remaining':continue
   if isinstance(c,OperatingEconomy) and k=='dp_remaining':hi=1099998
   vs.append({'id':k,'name':k,'type':'number','integer':True,'default':default,'min':lo,'max':hi,'hide_from_status':False})
 rules=[{'id':'catalog_control','type':'logic','label':'Validate commands and save state','condition':{'type':'always'},'actions':[{'type':'run_code','code':script(c,role,chat_only)}]}]
 guide=GUIDE[role]+(OPS_GUIDE+' Fixed repair cost: '+str(c.policy['repair_cost'])+' DP.' if isinstance(c,Operations) else '')+(ECON_GUIDE if isinstance(c,OperatingEconomy) else '')+SAVE
 d={'name':c.spec['game']+' Catalog '+role.title()+(' Economy' if isinstance(c,OperatingEconomy) else ' Operations' if isinstance(c,Operations) else ''),'description':guide,'very_nsfw':False,'hide_on_owner_profile':True,'user_instructions':guide,'definition':{'variables':vs,'rules':{'phase_1':rules,'phase_2':[]},'starting_context':{'lorebooks':[]},'starting_scenarios':[],'prompt_template':None,'status_template':None}}
 if chat_only:
  from .chat_runtime import GUIDE as CHAT_GUIDE
  if role=='maker':
   guide=guide.replace('/blueprint emits the portable construction plan.','').replace('/blueprint exports an operational DBP1 snapshot (offline installations moved to reserve in the snapshot); /save preserves full maintenance state.','/save preserves full maintenance state.').replace('On /blueprint (Maker) reproduce blueprint_export verbatim.','')
   if isinstance(c,OperatingEconomy):guide+=' /cycleinfo previews the next settlement without changing state; allowed=no means it cannot commit.'
   guide+=' /status and /inspect ID are read-only. Read report for confirmed results; prerequisites=yes is not a purchase authorization. /save is the sole portable dungeon export; no DBP1 command.'
  d['description']=guide+' '+CHAT_GUIDE;d['user_instructions']=d['description']
 if hasattr(c,'layout_policy'):
  from .room_layout import GUIDE as LAYOUT_GUIDE
  d['description']+=LAYOUT_GUIDE;d['user_instructions']=d['description']
 if hasattr(c,'staffing_policy'):
  from .staffing import GUIDE as STAFF_GUIDE
  d['description']+=STAFF_GUIDE;d['user_instructions']=d['description']
 if hasattr(c,'raid_policy'):
  from .raid_simulation import GUIDE as RAID_GUIDE
  d['description']+=RAID_GUIDE;d['user_instructions']=d['description']
 return build({'draft':d,'metadata':{},'reviewed':True})
