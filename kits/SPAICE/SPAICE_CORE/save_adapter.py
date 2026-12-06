import json
from .game_save import exact,validate_profile,prefix,digest

def adapter(r):
    platform="saucepan"
    exact(r,('profile','domain'));p=validate_profile(r['profile']);d=r['domain'];f=p['domains'].get(d)
    if f is None:raise ValueError('Unknown domain')
    if platform=='saucepan' and len(f)>15:raise ValueError('15-variable Playbook budget exceeded')
    pre=prefix(p,d)
    if platform=='saucepan':code=lua_adapter(pre,f)
    else:raise ValueError('Unknown platform')
    return {'domain':d,'profile_sha256':digest(p),'code':code,'native_verified':False,'integration':'Inline in the owning engine. Call decode/encode only at explicit OOC checkpoint operations. Do not add independent state or assume external storage. Review current state and preserve rollback checkpoint.'}

def lua_adapter(pre,f):
    specs=[]
    for k,s in sorted(f.items()):
        extra=(', min=%d,max=%d'%(s['min'],s['max'])) if s['type']=='integer' else (', max_bytes=%d'%s['max_bytes']) if s['type']=='text' else ''
        specs.append('{key="'+k+'",kind="'+s['type']+'"'+extra+'}')
    return '-- RP-AICE v1 — inline in owning rule; no cross-Playbook state.\nlocal rp_prefix = '+json.dumps(pre)+'\nlocal rp_fields = {'+','.join(specs)+'}\n'+'''local function rp_utf8_ok(s)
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
local function rp_save_encode(current)
  if type(current)~="table" then return nil end
  local parts={}
  for i,s in ipairs(rp_fields) do
    local v=current[s.key]
    if s.kind=="integer" and type(v)=="number" and v%1==0 and v>=s.min and v<=s.max then parts[i]=string.format("%.0f",v==0 and 0 or v)
    elseif s.kind=="boolean" and type(v)=="boolean" then parts[i]=v and "1" or "0"
    elseif s.kind=="text" and type(v)=="string" and #v<=s.max_bytes and rp_utf8_ok(v) then
      parts[i]=#v==0 and "-" or string.gsub(v,".",function(c) return string.format("%02x",string.byte(c)) end)
    else return nil end
  end
  return rp_prefix..table.concat(parts,"|").."]"
end
local function rp_save_decode(message)
  if type(message)~="string" or string.sub(message,1,#rp_prefix)~=rp_prefix or string.sub(message,-1)~="]" then return nil end
  local raw=string.sub(message,#rp_prefix+1,-2)
  local parts={}
  for v in string.gmatch(raw.."|","([^|]*)|") do parts[#parts+1]=v end
  if #parts~=#rp_fields then return nil end
  local out={}
  for i,s in ipairs(rp_fields) do
    local v=parts[i]
    if s.kind=="integer" then
      if #v>11 or not string.match(v,"^%-?%d+$") then return nil end
      out[s.key]=tonumber(v)
    elseif s.kind=="boolean" then
      if v~="1" and v~="0" then return nil end
      out[s.key]=v=="1"
    elseif v=="-" then out[s.key]=""
    else
      if #v==0 or #v%2~=0 or #v>s.max_bytes*2 or string.find(v,"[^0-9a-f]") then return nil end
      out[s.key]=string.gsub(v,"..",function(h) return string.char(tonumber(h,16)) end)
    end
  end
  if rp_save_encode(out)~=message then return nil end
  return out
end
-- Owner integration before ordinary mutations: local restored=rp_save_decode(user_message)
-- if restored then return restored end -- after owner-specific invariant checks
-- Encode observed state with rp_save_encode(state); output visibility is not assumed.
'''
