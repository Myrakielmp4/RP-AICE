"""Generate standalone original Luau for a reviewed multi-entity owner."""
from .roster import Roster, EXPORTS
from .catalog_lua import lua
from .chat_adapter import adapter
from .builder import build

BODY=r'''
local function bounded(v,lo,hi) return type(v)=="number" and v>=lo and v<=hi and v%1==0 end
local function write_rows(rows)
 local ids,out={},{}
 for i in pairs(rows) do ids[#ids+1]=i end
 table.sort(ids)
 for _,i in ipairs(ids) do
  local v={string.format("%d",i)}
  for _,x in ipairs(rows[i]) do v[#v+1]=string.format("%d",x) end
  out[#out+1]=table.concat(v,":")
 end
 return table.concat(out,",")
end
local function read_rows(s,width,digits)
 if type(s)~="string" or #s>200 then return nil end
 local rows,previous={},0
 for _,row in ipairs(s=="" and {} or rp_split(s,",")) do
  local v=rp_split(row,":")
  if #v~=width then return nil end
  for j,x in ipairs(v) do
   if #x>(j==1 and 3 or digits or 3) or not (x=="0" or x:match("^[1-9][0-9]*$")) then return nil end
   v[j]=tonumber(x)
  end
  local i=table.remove(v,1)
  if i<=previous or i>99 then return nil end
  previous=i;rows[i]=v
 end
 if write_rows(rows)~=s then return nil end
 return rows
end
local function decode_xp(value)
 if advanced then return math.floor(value/10),value%10 end
 return value,0
end
local function encode_xp(xp,stage) if advanced then return xp*10+stage end return xp end
local function valid_progress(i,value)
 local xp,stage=decode_xp(value)
 if xp>xp_cap then return false end
 if stage==0 then return true end
 local e=evolutions[i] and evolutions[i][stage]
 return e~=nil and xp>=e.threshold
end
local function valid(s)
 if type(s)~="table" or not bounded(s.seq,0,999999) or not bounded(s.funds,0,budget) or not bounded(s.maintenance,0,budget) then return false end
 local p,g=read_rows(s.people,4),read_rows(s.gear,2)
 if not p or not g then return false end
 if xp_cap then
  if type(s.xp)~="string" or #s.xp>(advanced and 95 or 83) then return false end
  local x=read_rows(s.xp,2,advanced and 4 or 3);if not x then return false end
  for i,v in pairs(x) do if not p[i] or not valid_progress(i,v[1]) then return false end end
  for i in pairs(p) do if not x[i] then return false end end
 end
 local used,counts,spent={},{},s.maintenance
 for i,v in pairs(g) do
  if not equipment[i] or v[1]>equipment[i].durability then return false end
  spent=spent+equipment[i].cost
 end
 for i,v in pairs(p) do
  local hp,station,gear=v[1],v[2],v[3]
  if not members[i] or hp>members[i].max_hp then return false end
  spent=spent+members[i].cost
  if station~=0 then
   if hp==0 or not stations[station] then return false end
   counts[station]=(counts[station] or 0)+1
   if counts[station]>stations[station].capacity then return false end
  end
  if gear~=0 then
   if not g[gear] or used[gear] then return false end
   used[gear]=true
  end
 end
 return s.funds==budget-spent
end
local function step(s,m)
 if not valid(s) or #m>240 then return {} end
 local batchseq,body=m:match("^/ro "..domain.." ([1-9][0-9]*) batch ([a-z0-9:,]+)$")
 if batchseq then
  if #batchseq>6 or tonumber(batchseq)~=s.seq+1 then return {} end
  local parts=rp_split(body,",");if #parts<1 or #parts>8 then return {} end
  local t={seq=s.seq,funds=s.funds,maintenance=s.maintenance,people=s.people,gear=s.gear}
  if xp_cap then t.xp=s.xp end
  for _,part in ipairs(parts) do
   local op,i,a=part:match("^([a-z]+):([1-9][0-9]*):([0-9]+)$")
   if not op or #i>2 or #a>3 or (#a>1 and a:sub(1,1)=="0") then return {} end
   t.seq=s.seq
   local u=step(t,"/ro "..domain.." "..batchseq.." "..op.." "..i.." "..a)
   if next(u)==nil then return {} end
   for k,v in pairs(u) do t[k]=v end
  end
  if not valid(t) then return {} end
  local updates={};for k,v in pairs(t) do if s[k]~=v then updates[k]=v end end
  return updates
 end
 if #m>100 then return {} end
 local seq,op,i,a=m:match("^/ro "..domain.." ([1-9][0-9]*) ([a-z]+) ([1-9][0-9]*) ([0-9]+)$")
 if not seq or #seq>6 or #i>2 or #a>3 or (#a>1 and a:sub(1,1)=="0") then return {} end
 seq,i,a=tonumber(seq),tonumber(i),tonumber(a)
 if seq~=s.seq+1 then return {} end
 local p,g=read_rows(s.people,4),read_rows(s.gear,2)
 local t={seq=seq,funds=s.funds,maintenance=s.maintenance}
 local x=xp_cap and read_rows(s.xp,2,advanced and 4 or 3) or nil
 if op=="hire" and a==0 and members[i] and not p[i] then
  local e=members[i];p[i]={e.max_hp,0,0};t.funds=t.funds-e.cost
  if x then x[i]={0} end
 elseif op=="buy" and a==0 and equipment[i] and not g[i] then
  local e=equipment[i];g[i]={e.durability};t.funds=t.funds-e.cost
 elseif op=="repair" and a==0 and g[i] and g[i][1]<equipment[i].durability then
  local e=equipment[i];g[i]={e.durability};t.funds=t.funds-e.repair_cost;t.maintenance=t.maintenance+e.repair_cost
 elseif op=="wear" and a>0 and g[i] and g[i][1]>0 then g[i][1]=math.max(0,g[i][1]-a)
 elseif p[i] then
  local hp,station,gear=p[i][1],p[i][2],p[i][3]
  if op=="xp" and x and a>0 then
   local xp,stage=decode_xp(x[i][1]);if xp>=xp_cap then return {} end
   x[i][1]=encode_xp(math.min(xp_cap,xp+a),stage)
  elseif op=="evolve" and advanced and evolutions[i][a] then
   local xp,stage=decode_xp(x[i][1]);local e=evolutions[i][a]
   if e.parent~=stage or xp<e.threshold then return {} end
   x[i][1]=encode_xp(xp,a)
  elseif op=="assign" and station~=a and (a==0 or hp>0 and stations[a]) then p[i][2]=a
  elseif op=="equip" and gear~=a and (a==0 or hp>0 and g[a] and g[a][1]>0) then p[i][3]=a
  elseif op=="damage" and a>0 and hp>0 then
   p[i][1]=math.max(0,hp-a);if p[i][1]==0 then p[i][2]=0 end
  elseif op=="heal" and a>0 and hp<members[i].max_hp then p[i][1]=math.min(members[i].max_hp,hp+a)
  else return {} end
 else return {} end
 t.people=write_rows(p);t.gear=write_rows(g)
 if x then t.xp=write_rows(x) end
 if not valid(t) then return {} end
 local updates={};for k,v in pairs(t) do if s[k]~=v then updates[k]=v end end
 return updates
end
if type(state)~="table" or type(user_message)~="string" then return {} end
local m=user_message
local result={}
if #m<=600 then
 if m:sub(1,6)=="/load\n" then
  local loaded=rp_chat_load(m);if valid(loaded) then result=loaded end
 else
  local checkpoint=m:match("^/save ([a-z][a-z0-9_]*)$")
  if checkpoint and rp_checkpoint(checkpoint) and valid(state) then
   local row=rp_chat_row(state,checkpoint)
   if row then
    local save="/load\n"..rp_head..checkpoint.."\n"..row
    if #save<=600 then result={save_a=save:sub(1,200),save_b=save:sub(201,400),save_c=save:sub(401,600)} end
   end
  else result=step(state,m) end
 end
end
for _,k in ipairs({"save_a","save_b","save_c"}) do
 if result[k]==nil and type(state[k])=="string" and state[k]~="" then result[k]="" end
end
return result
'''

# Apply only to team-enabled profiles; historical scripts remain byte-identical.
TEAM_PATCHES=(
    (''' return rows
end
local function decode_xp(value)
 if advanced then return math.floor(value/10),value%10 end
''',
     ''' return rows
end
local function read_people(s)
 if not teamed then return read_rows(s,4) end
 if type(s)~="string" or #s>132 or #s%11~=0 or s:find("[^0-9]") then return nil end
 local rows,previous={},0
 for pos=1,#s,11 do
  local i=tonumber(s:sub(pos,pos+1))
  if i<=previous then return nil end
  previous=i;rows[i]={tonumber(s:sub(pos+2,pos+4)),tonumber(s:sub(pos+5,pos+6)),tonumber(s:sub(pos+7,pos+8)),tonumber(s:sub(pos+9,pos+10))}
 end
 return rows
end
local function write_people(rows)
 if not teamed then return write_rows(rows) end
 local ids,out={},{}
 for i in pairs(rows) do ids[#ids+1]=i end
 table.sort(ids)
 for _,i in ipairs(ids) do local v=rows[i];out[#out+1]=string.format("%02d%03d%02d%02d%02d",i,v[1],v[2],v[3],v[4]) end
 return table.concat(out)
end
local function decode_xp(value)
 if advanced then return math.floor(value/10),value%10 end
'''),
    ('''local function valid(s)
 if type(s)~="table" or not bounded(s.seq,0,999999) or not bounded(s.funds,0,budget) or not bounded(s.maintenance,0,budget) then return false end
 local p,g=read_rows(s.people,4),read_rows(s.gear,2)
 if not p or not g then return false end
 if xp_cap then
''',
     '''local function valid(s)
 if type(s)~="table" or not bounded(s.seq,0,999999) or not bounded(s.funds,0,budget) or not bounded(s.maintenance,0,budget) then return false end
 local p,g=read_people(s.people),read_rows(s.gear,2)
 if not p or not g then return false end
 if xp_cap then
'''),
    ('''  for i in pairs(p) do if not x[i] then return false end end
 end
 local used,counts,spent={},{},s.maintenance
 for i,v in pairs(g) do
  if not equipment[i] or v[1]>equipment[i].durability then return false end
''',
     '''  for i in pairs(p) do if not x[i] then return false end end
 end
 local used,occupied,counts,spent={},{},{},s.maintenance
 for i,v in pairs(g) do
  if not equipment[i] or v[1]>equipment[i].durability then return false end
'''),
    ('''  local hp,station,gear=v[1],v[2],v[3]
  if not members[i] or hp>members[i].max_hp then return false end
  spent=spent+members[i].cost
  if station~=0 then
''',
     '''  local hp,station,gear=v[1],v[2],v[3]
  if not members[i] or hp>members[i].max_hp then return false end
  if teamed and v[4]~=0 then
   local slot=v[4];if hp==0 or not slots[slot] or occupied[slot] then return false end
   occupied[slot]=true
  end
  spent=spent+members[i].cost
  if station~=0 then
'''),
    (''' seq,i,a=tonumber(seq),tonumber(i),tonumber(a)
 if seq~=s.seq+1 then return {} end
 local p,g=read_rows(s.people,4),read_rows(s.gear,2)
 local t={seq=seq,funds=s.funds,maintenance=s.maintenance}
 local x=xp_cap and read_rows(s.xp,2,advanced and 4 or 3) or nil
 if op=="hire" and a==0 and members[i] and not p[i] then
  local e=members[i];p[i]={e.max_hp,0,0};t.funds=t.funds-e.cost
  if x then x[i]={0} end
 elseif op=="buy" and a==0 and equipment[i] and not g[i] then
''',
     ''' seq,i,a=tonumber(seq),tonumber(i),tonumber(a)
 if seq~=s.seq+1 then return {} end
 local p,g=read_people(s.people),read_rows(s.gear,2)
 local t={seq=seq,funds=s.funds,maintenance=s.maintenance}
 local x=xp_cap and read_rows(s.xp,2,advanced and 4 or 3) or nil
 if op=="hire" and a==0 and members[i] and not p[i] then
  local e=members[i];p[i]={e.max_hp,0,0};if teamed then p[i][4]=0 end;t.funds=t.funds-e.cost
  if x then x[i]={0} end
 elseif op=="buy" and a==0 and equipment[i] and not g[i] then
'''),
    ('''   if e.parent~=stage or xp<e.threshold then return {} end
   x[i][1]=encode_xp(xp,a)
  elseif op=="assign" and station~=a and (a==0 or hp>0 and stations[a]) then p[i][2]=a
  elseif op=="equip" and gear~=a and (a==0 or hp>0 and g[a] and g[a][1]>0) then p[i][3]=a
  elseif op=="damage" and a>0 and hp>0 then
   p[i][1]=math.max(0,hp-a);if p[i][1]==0 then p[i][2]=0 end
  elseif op=="heal" and a>0 and hp<members[i].max_hp then p[i][1]=math.min(members[i].max_hp,hp+a)
  else return {} end
 else return {} end
 t.people=write_rows(p);t.gear=write_rows(g)
 if x then t.xp=write_rows(x) end
 if not valid(t) then return {} end
''',
     '''   if e.parent~=stage or xp<e.threshold then return {} end
   x[i][1]=encode_xp(xp,a)
  elseif op=="team" and teamed and p[i][4]~=a and (a==0 or hp>0 and slots[a]) then p[i][4]=a
  elseif op=="assign" and station~=a and (a==0 or hp>0 and stations[a]) then p[i][2]=a
  elseif op=="equip" and gear~=a and (a==0 or hp>0 and g[a] and g[a][1]>0) then p[i][3]=a
  elseif op=="damage" and a>0 and hp>0 then
   p[i][1]=math.max(0,hp-a);if p[i][1]==0 then p[i][2]=0;if teamed then p[i][4]=0 end end
  elseif op=="heal" and a>0 and hp<members[i].max_hp then p[i][1]=math.min(members[i].max_hp,hp+a)
  else return {} end
 else return {} end
 t.people=write_people(p);t.gear=write_rows(g)
 if x then t.xp=write_rows(x) end
 if not valid(t) then return {} end
'''),
)

def team_body():
    body=BODY
    for before,after in TEAM_PATCHES:
        assert body.count(before)==1
        body=body.replace(before,after,1)
    return body


GUIDE='Only explicit standalone /ro DOMAIN N OP ID ARG commands update the roster. N is the next sequence. /ro DOMAIN N batch OP:ID:ARG,OP:ID:ARG accepts 1-8 ordered operations, all or nothing, consuming one sequence. hire member 0; buy equipment 0; assign member station (0 unassign); equip member equipment (0 unequip); damage/heal member amount; wear equipment amount; repair equipment 0. IDs and costs come from the reviewed catalog. No consent, loyalty, player choice or death inferred from numerical state. Zero HP releases an assignment but does not establish death. Damage/heal/wear record already confirmed outcomes, not automatic combat. A broken equipped item stays owned, with zero durability, until repaired or unequipped. /save NAME: concatenate save_a, save_b, save_c exactly, adding no separator, and reproduce in one code block. /load: paste the entire block. Never fabricate a missing export. Exports expire on the next turn. Do not emit player commands or assume shared state.'


def script(r):
    if not isinstance(r,Roster):r=Roster(r)
    fields={'domain':r.domain,'budget':r.budget,**{k:{i:{a:v for a,v in e.items() if a not in ('id','name')} for i,e in getattr(r,k).items()} for k in ('members','stations','equipment')}}
    return adapter({'profile':r.profile(),'domain':r.domain})['code']+'\n'+''.join('local '+k+'='+lua(v)+'\n' for k,v in fields.items())+'local xp_cap='+str(r.progression[-1] if r.progression else 'nil')+('\nlocal teamed=true\nlocal slots='+lua({i:True for i in r.slots}) if r.teamed else '')+'\nlocal advanced='+str(r.advanced).lower()+'\nlocal evolutions='+lua({i:{j:{'parent':e['parent'],'threshold':r.progression[e['level']-1]} for j,e in es.items()} for i,es in r.evolutions.items()})+'\n'+(team_body() if r.teamed else BODY)


def native_candidate(r):
    if not isinstance(r,Roster):r=Roster(r)
    variables=[]
    for k,s in r.profile()['domains'][r.domain].items():
        v={'id':k,'name':k,'default':r.initial()[k],'hide_from_status':False}
        if s['type']=='integer':v.update(type='number',integer=True,min=s['min'],max=s['max'])
        else:v.update(type='text')
        variables.append(v)
    for k in EXPORTS: variables.append({'id':k,'name':k,'type':'text','default':'','hide_from_status':False})
    d={'name':'Roster - '+r.domain,'description':'Independent personnel, assignments, equipment and maintenance owner.','very_nsfw':False,'hide_on_owner_profile':True,'user_instructions':GUIDE.replace('DOMAIN',r.domain),'definition':{'variables':variables,'rules':{'phase_1':[{'type':'logic','id':'roster_turn','label':'Roster turn','condition':{'type':'always'},'actions':[{'type':'run_code','code':script(r)}]}],'phase_2':[]},'starting_context':{'lorebooks':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None}}
    if r.progression:
        d['user_instructions']+=' Progression: xp MEMBER AMOUNT (1–999) records confirmed XP, capped at the final threshold; level 1 starts at 0. Thresholds in level order: '+', '.join(map(str,r.progression))+'. The xp field contains member:total pairs. Derive level from the highest reached threshold; no automatic HP, combat, evolution or rewards. Do not invent XP.'
    if r.advanced:
        d['user_instructions']=d['user_instructions'].replace('member:total pairs','member:packed pairs (packed = 10 * XP + stage; stage 0 is the base form)').replace('no automatic HP, combat, evolution or rewards','no automatic HP, combat, evolution or rewards')
        d['user_instructions']+=' Evolution: evolve MEMBER STAGE records an explicit choice of a direct child stage after its minimum level. Never choose for the player. Skills unlock by level and current or ancestor stage; stage 0 applies to all. No automatic skill effects. Catalog (member, stage/skill ID, parent/required stage, minimum level, name): '
        d['user_instructions']+='; '.join(f"{kind} {i}/{j}/{e[field]}/{e['level']}: {e['name']}" for kind,field,table in [('stage','parent',r.evolutions),('skill','stage',r.skills)] for i,entries in sorted(table.items()) for j,e in sorted(entries.items()))
    if r.teamed:
        d['user_instructions']+=' Teams: team MEMBER SLOT assigns a living member to one vacant catalog slot; 0 releases it. Station assignment is independent. Zero HP releases both station and team slot; healing does not restore either. Swap occupied slots by explicit release then reassignment in one batch. No automatic deployment, bonuses, combat or player decisions. The people field is concatenated fixed-width decimal records: IIHHHSSGGTT (member 2 digits, HP 3, station 2, gear 2, team slot 2; 00 means none for station/gear/slot). Read exactly 11 characters per record in ascending member ID. Team slots (team/slot ID and label): '
        d['user_instructions']+='; '.join(f"{i} {e['name']}: "+', '.join(f"{slot['id']} {slot['name']}" for slot in e['slots']) for i,e in sorted(r.teams.items()))
    b=build({'draft':d,'metadata':{},'reviewed':True});b.update(native_verified=False,initial_state=r.initial(),profile=r.profile(),catalog_sha256=r.hash,companion_instruction=d['user_instructions'])
    return b
