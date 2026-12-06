"""Bounded mechanical encounter memory, co-owned with equipment, not inferred narrative."""
import re
from .portable_dungeon import PortableBreaker, script, export_parts
from .chat_runtime import normalize, wrap_script
from .chat_adapter import adapter
from .chat_save import pack
from .game_save import digest, check_values
from .catalog_lua import lua

CAP=6
CODES={'resolve':'r','avoid':'a','disarm':'d','parley':'p','claim':'c'}
GUIDE=(' /memory displays the last six mechanically cleared encounters, oldest first, as ID:outcome. '
       'r=resolved, a=avoided, d=disarmed, p=parley action, c=reward claimed, f=integrity depleted during resolution or claim. '
       'This is bounded mechanical history, not inferred feelings, dialogue, relationships or consent. Older outcomes expire, but visited IDs remain. '
       'The gear variable packs equipment and history separated by ~; use /gear for equipment only. The complete history is included in the same chat-only RPS1.')

class RememberedBreaker(PortableBreaker):
    def __init__(self,maker,equipment_policy):
        super().__init__(maker,tactics=True,navigation=True,equipment_policy=equipment_policy)
        self.inner=PortableBreaker(maker,tactics=True,navigation=True,equipment_policy=equipment_policy)
    def initial(self):return dict(self.inner.initial(),gear=self.inner.initial()['gear']+'~-')
    def profile(self):
        p=self.inner.profile();p['ruleset']='memory_v1_'+digest(p)[:35];p['domains']['breaker']['gear']['max_bytes']=110;return p
    def history(self,s):
        gear,sep,row=s['gear'].partition('~')
        if not sep or (row!='-' and not re.fullmatch(r'[1-9][0-9]{0,3}:[radpcf](?:,[1-9][0-9]{0,3}:[radpcf])*',row)):raise ValueError('Invalid outcome history')
        records=[] if row=='-' else [(int(x.split(':')[0]),x.split(':')[1]) for x in row.split(',')]
        seen=set();visited=self.base.unmask(s['visited'])
        if len(records)>CAP:raise ValueError('History overflow')
        for i,c in records:
            if i in seen or i not in visited or i not in self.base.items:raise ValueError('Invalid history ID')
            e=self.base.items[i]
            if (c=='d' and e['kind']!='trap') or (c=='p' and e['kind'] not in ('staff','encounter')) or (c=='c' and i not in self.equipment):raise ValueError('Invalid history outcome')
            seen.add(i)
        if len(records)!=min(CAP,len(visited)):raise ValueError('Missing outcomes')
        failures=[n for n,(_,c) in enumerate(records) if c=='f']
        if failures!=([len(records)-1] if s['integrity']==0 else []):raise ValueError('Invalid terminal outcome')
        return records
    def unpack_state(self,s):return dict(s,gear=s['gear'].split('~',1)[0])
    def valid(self,s):
        try:
            check_values(self.profile()['domains']['breaker'],s);self.history(s)
            return self.inner.valid(self.unpack_state(s))
        except (ValueError,TypeError,KeyError,AttributeError):return False
    def step(self,s,message):
        if not self.valid(s) or not isinstance(message,str):return s
        msg=normalize(message)
        if msg.startswith('/load\n'):
            try:return self.load(msg)
            except ValueError:pass
        if msg.startswith(('/load\n','/test\n')):
            if s['dungeon']:return s
            try:self.maker.load('maker','/load\n'+msg.split('\n',1)[1])
            except ValueError:return s
        inner=self.unpack_state(s);t=self.inner.step(inner,msg)
        if t==inner:return s
        records=self.history(s);i=s['event']
        if i and i in self.base.unmask(t['visited']) and i not in self.base.unmask(s['visited']):
            verb=msg.split()[2];c='f' if t['integrity']==0 else CODES[verb];records=(records+[(i,c)])[-CAP:]
        result=dict(t,gear=t['gear']+'~'+(','.join(f'{i}:{c}' for i,c in records) or '-'))
        return result if self.valid(result) else s
    def status(self,s):
        if not self.valid(s):raise ValueError('Invalid expedition state')
        return dict(self.inner.status(self.unpack_state(s)),history=self.history(s))
    def turn(self,s,message):
        out=super().turn(s,message)
        state={k:s.get(k) for k in self.initial()}
        if self.valid(state):
            if message=='/gear':out['report']='gear='+self.unpack_state(state)['gear']
            elif message=='/memory':out['report']='history='+(','.join(f'{i}:{c}' for i,c in self.history(state)) or 'none')
        return out
    def history_script(self):
        return wrap_script(adapter({'profile':self.profile(),'domain':'breaker'})['code']+'\nlocal function inner_run(state,user_message)\n'+script(self.inner)+'\nend\n'+''.join('local '+k+'='+lua(v)+'\n' for k,v in {'initial':self.initial(),'ids':self.base.ids,'kinds':{i:e['kind'] for i,e in self.base.items.items()},'gear_policy':self.equipment,'maker_prefix':self.origin_header[:-len('origin')]}.items())+LUA)

LUA=r'''
local function history_validate(s)
 if not rp_chat_row(s,"check") then return nil end
 local gear,body=s.gear:match("^([^~]*)~([^~]+)$");if not gear then return nil end
 local inner={};for k in pairs(initial) do inner[k]=s[k] end;inner.gear=gear
 local checked=inner_run(inner,"/save check");if not checked.save_row or checked.save_row=="" then return nil end
 local visited={};local count=0
 for n,i in ipairs(ids) do
  local pos=math.floor((n-1)/4)+1;local bit=2^((n-1)%4)
  if math.floor(tonumber(s.visited:sub(pos,pos),16)/bit)%2==1 then visited[i]=true;count=count+1 end
 end
 local rows,seen={},{};local failure=0
 if body~="-" then
  for part in (body..","):gmatch("(.-),") do
   local raw,c=part:match("^([1-9]%d*):([radpcf])$");if not raw or #raw>4 then return nil end
   local i=tonumber(raw);if seen[i] or not visited[i] or (c=="d" and kinds[i]~="trap") or (c=="p" and kinds[i]~="staff" and kinds[i]~="encounter") or (c=="c" and not gear_policy[i]) then return nil end
   seen[i]=true;rows[#rows+1]=part;if #rows>6 then return nil end
   if c=="f" then if failure~=0 then return nil end;failure=#rows end
  end
  if table.concat(rows,",")~=body then return nil end
 end
 if #rows~=math.min(6,count) or (s.integrity==0 and #rows==0) or failure~=(s.integrity==0 and #rows or 0) then return nil end
 return inner,rows
end
local function run()
 local s={};for k in pairs(initial) do s[k]=state[k] end
 local msg=user_message;local inner,rows=history_validate(s)
 if not inner or type(msg)~="string" then
  if type(msg)=="string" and (msg:sub(1,4)=="/dc " or msg:sub(1,6)=="/load\n" or msg:sub(1,6)=="/test\n") then return {report="Rejected; no gameplay change."} end
  return {}
 end
 if msg=="/memory" then return {report="history="..(#rows>0 and table.concat(rows,",") or "none")} end
 if msg:sub(1,5)=="/save" then
  local cp=msg:match("^/save ([a-z][a-z0-9_]*)$")
  if not cp or #cp>12 then return {save_header="!invalid_checkpoint",save_row="",save_tail=""} end
  local h="/load\n"..rp_head..cp;local row=rp_chat_row(s,cp)
  if #h>200 or not row or #row>400 then return {save_header="!overflow",save_row="",save_tail=""} end
  return {save_header=h,save_row=row:sub(1,200),save_tail=row:sub(201)}
 end
 if msg:sub(1,6)=="/load\n" or msg:sub(1,6)=="/test\n" then
  local t=rp_chat_load(msg);local lines=rp_split(msg,"\n")
  if t and #msg<=601 and #lines[2]+6<=200 and #lines[3]<=400 and #lines[2]-#rp_head<=12 then
   local unpacked=history_validate(t)
   if unpacked then
    local report=inner_run(unpacked,"/scout").report
    for k,v in pairs(t) do if v~=s[k] then t.report=report;return t end end
    return {report=report}
   end
  end
  local canonical="/load\n"..msg:sub(7)
  if s.dungeon~="" or canonical:sub(1,#maker_prefix)~=maker_prefix then return {report="Rejected; no gameplay change."} end
 end
 local out=inner_run(inner,msg)
 if out.seq~=nil then
  local i=s.event
  if i~=0 and out.event==0 and out.visited~=s.visited then
   local verb=msg:match("^/dc %d+ ([a-z]+)");local c=({resolve="r",avoid="a",disarm="d",parley="p",claim="c"})[verb]
   if not c then return {report="Rejected; no gameplay change."} end
   if out.integrity==0 then c="f" end
   rows[#rows+1]=string.format("%d:%s",i,c);if #rows>6 then table.remove(rows,1) end
  end
  out.gear=out.gear.."~"..(#rows>0 and table.concat(rows,",") or "-")
  if not history_validate(out) then return {report="Rejected; no gameplay change."} end
 end
 return out
end
local result=run()
for _,k in ipairs({"save_header","save_row","save_tail","report"}) do if result[k]==nil and type(state[k])=="string" and state[k]~="" then result[k]="" end end
return result
'''
