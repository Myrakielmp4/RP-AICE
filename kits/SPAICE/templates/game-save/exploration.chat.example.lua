-- RPS1 chat transport. Inline in owning engine, no shared state.
local rp_head = "RPS1|workshop_expedition|example_v1|138ca0a724b9c4c7a43897fb3ec3ca73e9c8032a3494e375f8a3b7e74df3f796|"
local rp_domains = {{name="combat",fields={{key="hp",kind="integer",min=0,max=99999},{key="max_hp",kind="integer",min=1,max=99999},{key="seq",kind="integer",min=0,max=1000000},{key="stamina",kind="integer",min=0,max=99999},{key="status_ids",kind="text",max_bytes=200}}},{name="exploration",fields={{key="elapsed_minutes",kind="integer",min=0,max=1000000},{key="floor",kind="integer",min=0,max=999},{key="room_id",kind="text",max_bytes=64},{key="seq",kind="integer",min=0,max=1000000},{key="visited_ids",kind="text",max_bytes=200}}},{name="inventory",fields={{key="credits",kind="integer",min=0,max=1000000},{key="equipment_ids",kind="text",max_bytes=200},{key="item_counts",kind="text",max_bytes=200},{key="seq",kind="integer",min=0,max=1000000}}},{name="memory",fields={{key="facts",kind="text",max_bytes=200},{key="open_threads",kind="text",max_bytes=200}}},{name="quests",fields={{key="active_ids",kind="text",max_bytes=200},{key="completed_ids",kind="text",max_bytes=200},{key="objective",kind="text",max_bytes=200},{key="seq",kind="integer",min=0,max=1000000}}},{name="session_rules",fields={{key="difficulty_id",kind="text",max_bytes=32},{key="seed",kind="integer",min=0,max=2147483647}}}}
local rp_owner = "exploration"
local function rp_utf8_ok(s)
  local i=1
  while i<=#s do
    local a,b,c,d=string.byte(s,i,i+3)
    local function cont(x) return x and x>=128 and x<=191 end
    if a==0 then return false
    elseif a<=127 then i=i+1
    elseif a>=194 and a<=223 and cont(b) then i=i+2
    elseif a>=224 and a<=239 and cont(b) and cont(c) and (a~=224 or b>=160) and (a~=237 or b<=159) then i=i+3
    elseif a>=240 and a<=244 and cont(b) and cont(c) and cont(d) and (a~=240 or b>=144) and (a~=244 or b<=143) then i=i+4
    else return false end
  end
  return true
end

local function rp_split(s,sep)
  local out,start={},1
  while true do
    local i=string.find(s,sep,start,true)
    if not i then out[#out+1]=string.sub(s,start); return out end
    out[#out+1]=string.sub(s,start,i-1);start=i+#sep
  end
end
local function rp_checkpoint(c)
  return type(c)=="string" and #c<=48 and string.match(c,"^[a-z][a-z0-9_]*$")~=nil
end
local function rp_chat_esc(s)
  return (string.gsub(s,".",function(c) local n=string.byte(c);if n<32 or n==127 or c=="%" or c=="|" then return string.format("%%%02X",n) end;return c end))
end
local function rp_chat_sum(h,b)
  local a,c=1,0;local s=h.."\n"..b
  for i=1,#s do a=(a+string.byte(s,i))%65521;c=(c+a)%65521 end
  return string.format("%08x",c*65536+a)
end
local function rp_chat_make_row(d,fields,state,h)
  local parts={d}
  for _,s in ipairs(fields) do
    local v=state[s.key];local t=nil
    if s.kind=="integer" and type(v)=="number" and v%1==0 and v>=s.min and v<=s.max then t=string.format("%.0f",v==0 and 0 or v)
    elseif s.kind=="boolean" and type(v)=="boolean" then t=v and "1" or "0"
    elseif s.kind=="text" and type(v)=="string" and #v<=s.max_bytes and rp_utf8_ok(v) then t=rp_chat_esc(v)
    else return nil end
    parts[#parts+1]=t
  end
  local b=table.concat(parts,"|");return b.."|"..rp_chat_sum(h,b)
end
local function rp_chat_row(state,checkpoint)
  if type(state)~="table" or not rp_checkpoint(checkpoint) then return nil end
  for _,d in ipairs(rp_domains) do if d.name==rp_owner then return rp_chat_make_row(d.name,d.fields,state,rp_head..checkpoint) end end
end
local function rp_chat_load(message)
  if type(message)~="string" then return nil end
  local lines=rp_split(message,"\n")
  if #lines~=#rp_domains+2 or lines[1]~="/load" or string.sub(lines[2],1,#rp_head)~=rp_head then return nil end
  local checkpoint=string.sub(lines[2],#rp_head+1);if not rp_checkpoint(checkpoint) then return nil end
  local owner=nil
  for i,d in ipairs(rp_domains) do
    local line=lines[i+2];local parts=rp_split(line,"|");local out={}
    if #parts~=#d.fields+2 or parts[1]~=d.name then return nil end
    for j,s in ipairs(d.fields) do
      local v=parts[j+1]
      if s.kind=="integer" then if #v>11 or not string.match(v,"^%-?%d+$") then return nil end;out[s.key]=tonumber(v)
      elseif s.kind=="boolean" then if v~="1" and v~="0" then return nil end;out[s.key]=v=="1"
      elseif s.kind=="text" then out[s.key]=string.gsub(v,"%%([0-9A-F][0-9A-F])",function(x)return string.char(tonumber(x,16))end)
      else return nil end
    end
    if rp_chat_make_row(d.name,d.fields,out,lines[2])~=line then return nil end
    if d.name==rp_owner then owner=out end
  end
  return owner
end
