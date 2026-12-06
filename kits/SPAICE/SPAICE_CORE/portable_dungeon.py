"""A Maker RPS1 checkpoint is also the immutable origin of a fresh expedition.
Existing Maker profiles remain unchanged. The expedition keeps the complete
origin, not just its operational DBP1 projection. No cross-playbook writes.
"""
import re
from .catalog_engine import Catalog
from .catalog_economy import OperatingEconomy
from .catalog_operations import Operations
from .catalog_lua import script as catalog_script, lua
from .chat_adapter import adapter
from .chat_save import pack,unpack
from .game_save import digest,check_values
from .builder import build
from .chat_runtime import normalize,wrap_script,GUIDE as CHAT_GUIDE
from .catalog_engine import MOD
from . import breaker_equipment as equipment

CHECKPOINT=r'[a-z][a-z0-9_]{0,11}'
ORIGIN=r'maker(?:,[0-9a-f]+)+\Z'


def export_parts(text):
    cmd,h,row=text.split('\n')
    if cmd!='/load' or not text.isascii() or len(cmd+'\n'+h)>200 or len(row)>400:raise ValueError('Export overflow')
    return {'save_header':cmd+'\n'+h,'save_row':row[:200],'save_tail':row[200:]}


class PortableBreaker:
    def __init__(self,maker,tactics=False,navigation=False,equipment_policy=None):
        if not isinstance(maker,Operations):raise ValueError('Operational Maker required')
        if type(navigation) is not bool or (navigation and not tactics):raise ValueError("Navigation requires tactical mode")
        self.maker=maker;self.base=Catalog(maker.spec);self.tactics=tactics;self.navigation=navigation
        self.layout=hasattr(maker,'layout_policy')
        if self.layout and not navigation:raise ValueError('Room topology requires navigation')
        if equipment_policy is not None and not navigation:raise ValueError('Equipment requires navigation mode')
        self.equipment=equipment.policy_for(self.base,equipment_policy) if equipment_policy is not None else None
        self.keys=tuple(k for k in self.base.initial('breaker') if k not in ('budget','active','reserve','loaded'))
        self.origin_header=maker.save('maker',maker.initial('maker'),'origin').rsplit('\n',1)[0]
    def initial(self):
        s=dict({k:self.base.initial('breaker')[k] for k in self.keys},dungeon='')
        if self.equipment is not None:s['gear']=equipment.EMPTY
        return s
    def profile(self):
        fields=self.base.profile('breaker')['domains']['breaker']
        p={'game':self.base.spec['game'],'ruleset':('navigate_v1_' if self.navigation else 'tactical_v1_' if self.tactics else 'portable_v1_')+digest({'maker':self.maker.profile('maker'),'breaker':self.base.profile('breaker')})[:35],'domains':{'breaker':dict({k:fields[k] for k in self.keys},dungeon={'type':'text','max_bytes':200})}}
        if self.equipment is not None:
            p['ruleset']='equipped_v1_'+digest({'base':p,'equipment':self.equipment})[:35]
            p['domains']['breaker']['gear']={'type':'text','max_bytes':60}
        return p
    def encode_origin(self,s):
        row=self.maker.save('maker',s,'origin').split('\n')[2].replace('|',',')
        if not re.fullmatch(ORIGIN,row) or len(row)>200:raise ValueError('Unsupported origin row')
        return row
    def origin(self,s):
        v=s['dungeon']
        if not isinstance(v,str) or len(v)>200 or not re.fullmatch(ORIGIN,v):raise ValueError('Missing or invalid dungeon origin')
        return self.maker.load('maker',self.origin_header+'\n'+v.replace(',','|'))
    def projected(self,s):
        if not s['dungeon']:return self.base.initial('breaker')
        original=self.origin(s);build=self.base.decode_blueprint(self.maker.blueprint(original))
        return dict(build,loaded=True,**{k:s[k] for k in self.keys})
    def valid(self,s):
        try:
            check_values(self.profile()['domains']['breaker'],s)
            if not s['dungeon']:return s==self.initial()
            t=self.projected(s)
            if not self.base.valid('breaker',t):return False
            if self.layout and not self.maker.route_valid(self.origin(s),self.base.unmask(t['active']),self.base.unmask(s['visited']),s['ring'],s['event']):return False
            if self.equipment is not None:equipment.decode(s['gear'],self.equipment,self.base.unmask(s['visited']))
            return True
        except (ValueError,TypeError,KeyError):return False
    def save(self,s,checkpoint):
        if not self.valid(s) or not isinstance(checkpoint,str) or not re.fullmatch(CHECKPOINT,checkpoint):raise ValueError('Invalid expedition state or checkpoint')
        p=pack(self.profile(),{'breaker':s},checkpoint);export_parts(p);return p
    def load(self,text):
        export_parts(text);q=unpack(self.profile(),text);s=q['state']['breaker']
        if self.save(s,q['checkpoint'])!=text:raise ValueError('Invalid expedition checkpoint')
        return s
    def step(self,s,message):
        if not self.valid(s) or not isinstance(message,str):return s
        if self.tactics:message=normalize(message)
        if message.startswith(('/load\n','/test\n')) and len(message)>601:return s
        if message.startswith('/load\n'):
            try:return self.load(message)
            except ValueError:pass
        if not s['dungeon']:
            if message.startswith('/test\n'):message='/load\n'+message[6:]
            if not message.startswith('/load\n'):return s
            try:return dict(s,dungeon=self.encode_origin(self.maker.load('maker',message)))
            except ValueError:return s
        if not message.startswith('/dc '):return s
        if self.layout:
            explore=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) explore',message)
            if explore:
                routes=self.routes(s)
                if int(explore[1])!=s['seq']+1 or not routes:return s
                rng=s['rng']*48271%MOD;t=dict(s,seq=int(explore[1]),rng=rng,event=routes[rng%len(routes)])
                return t if self.valid(t) else s
        if self.equipment is not None:
            t=equipment.action(self,s,message)
            if t is not None:return t
        if self.navigation:
            enter=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) enter ([1-9][0-9]{0,3})',message)
            if enter and int(enter[1])==s['seq']+1 and not s['event'] and s['integrity']>0 and int(enter[2]) in self.routes(s):
                t=dict(s,seq=int(enter[1]),event=int(enter[2]))
                return t if self.valid(t) else s
        if self.tactics:
            seed=re.fullmatch(r'/dc 1 seed ([1-9][0-9]{0,9})',message)
            if seed and s['seq']==0 and int(seed[1])<MOD:return dict(s,seq=1,rng=int(seed[1]))
            move=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) (disarm|parley)',message)
            if move and int(move[1])==s['seq']+1 and s['event'] and s['supplies']>0 and s['integrity']>0:
                e=self.base.items[s['event']];allowed=e['kind']=='trap' if move[2]=='disarm' else e['kind'] in ('staff','encounter')
                if allowed:
                    t=dict(s,seq=int(move[1]),supplies=s['supplies']-1,event=0,visited=self.base.mask(self.base.unmask(s['visited'])|{s['event']}))
                    return t if self.valid(t) else s
        t=self.base.step('breaker',self.projected(s),message)
        return dict(s,**{k:t[k] for k in self.keys})
    def status(self,s):
        if not self.valid(s):raise ValueError('Invalid expedition state')
        if not s['dungeon']:return {'loaded':False,'native_verified':False}
        original=self.origin(s)
        out={'loaded':True,'maker_state':original,'maker_totals':self.maker.totals(original),'operational_ids':sorted(self.maker.operational(original)),'expedition':self.projected(s),'native_verified':False}
        if self.equipment is not None:
            equipped,items=equipment.decode(s['gear'],self.equipment,self.base.unmask(s['visited']))
            out['equipment']={'equipped':equipped,'items':[{'id':i,'durability':d,'max_durability':self.equipment[i]['durability'],'protection':self.equipment[i]['protection']} for i,d in items.items()]}
        return out
    def routes(self,s):
        if not self.valid(s):raise ValueError('Invalid expedition state')
        if not s['dungeon'] or s['event'] or not s['integrity']:return []
        t=self.projected(s)
        if self.layout:return sorted(self.maker.accessible(self.origin(s),self.base.unmask(t['active']),self.base.unmask(s['visited']),s['ring']))
        return sorted(i for i in self.base.unmask(t['active'])-self.base.unmask(s['visited']) if self.base.items[i]['sector']==s['ring'])
    def route_report(self,s,page):
        if not s['dungeon']:return 'No dungeon loaded.'
        ids=self.routes(s);pages=max(1,(len(ids)+19)//20)
        if type(page) is not int or not 1<=page<=pages:return 'No such route page.'
        return f"ring={s['ring']}; page={page}/{pages}; available="+(','.join(map(str,ids[(page-1)*20:page*20])) or 'none')
    def report(self,s):
        if not s['dungeon']:return 'No dungeon loaded.'
        t=self.projected(s);i=s['event'];e=self.base.items.get(i)
        remaining=sum(self.base.items[j]['sector']==s['ring'] for j in self.base.unmask(t['active'])-self.base.unmask(s['visited']))
        out=f"seq={s['seq']}; ring={s['ring']}; loot={s['loot']}; integrity={s['integrity']}; supplies={s['supplies']}; alertness={s['alertness']}; remaining={remaining}; event={i}"
        if e:out+=f"; kind={e['kind']}; danger={e['danger']}; worth={e['worth']}"
        return out
    def turn(self,s,message):
        """Native patch reference. Export fields are transient and cleared each turn."""
        state={k:s.get(k) for k in self.initial()};out={}
        if self.valid(state) and isinstance(message,str):
            if self.tactics:message=normalize(message)
            route=re.fullmatch(r'/routes(?: ([1-9][0-9]{0,2}))?',message) if self.navigation else None
            if self.layout and message=='/layout':out={'report':self.maker.layout_report(self.origin(state)) if state['dungeon'] else 'No dungeon loaded.'}
            elif self.equipment is not None and message=='/gear':out={'report':'gear='+state['gear']}
            elif route:out={'report':self.route_report(state,int(route[1] or 1))}
            elif self.tactics and message=='/scout':out={'report':self.report(state)}
            elif message.startswith('/save'):
                m=re.fullmatch('/save ('+CHECKPOINT+')',message)
                out=export_parts(self.save(state,m[1])) if m else {'save_header':'!invalid_checkpoint','save_row':'','save_tail':''}
            else:
                t=self.step(state,message)
                if t!=state:
                    out.update(t)
                    if self.tactics:out['report']=self.report(t)
                elif self.tactics and message.startswith(('/dc ','/load\n','/test\n')):
                    try:
                        if not message.startswith('/load\n'):raise ValueError('Not a restore')
                        self.load(message);out['report']=self.report(state)
                    except ValueError:out['report']='Rejected; no gameplay change.'
        if self.tactics and not self.valid(state) and isinstance(message,str) and normalize(message).startswith(('/dc ','/load\n','/test\n')):out['report']='Rejected; no gameplay change.'
        for k in ('save_header','save_row','save_tail')+ (('report',) if self.tactics else ()):
            if k not in out and isinstance(s.get(k),str) and s[k]:out[k]=''
        return out


GUIDE=('Paste the exact Maker /load RPS1 block in a fresh Breaker chat, or replace its first line with /test. '
       'The same block restores Maker in a Maker chat. The original build remains immutable; only operational installations are encountered. '
       'No automatic conversion from lossy DBP1. No replacement of a loaded origin in an active expedition. '
       'Use /dc N explore, resolve, avoid, next, heal; N starts at 1. No state changes for narrative or questions. '
       'On /save NAME output save_header, newline, then save_row immediately followed by save_tail (NO newline or space between row and tail). '
       'Paste the entire resulting three-line block without code fences to restore the expedition. Never invent data or issue a player command.')

WRAPPER=r'''
local function maker_origin(msg)
 if type(msg)~="string" or #msg>406 then return nil end
 local loaded=maker_run(maker_initial,msg)
 if loaded.seq==nil then return nil end
 local normalized=maker_run(loaded,"/save origin")
 if not normalized.save_row or normalized.save_row=="" or normalized.save_header~=origin_header then return nil end
 return (normalized.save_row:gsub("|",",")),loaded
end
local function projection(s)
 if s.dungeon=="" then
  for k,v in pairs(initial) do if s[k]~=v then return nil end end
  return breaker_initial
 end
 if type(s.dungeon)~="string" or #s.dungeon>200 or not s.dungeon:match("^maker,[0-9a-f,]+$") then return nil end
 local canonical,m=maker_origin(origin_header.."\n"..s.dungeon:gsub(",","|"))
 if canonical~=s.dungeon then return nil end
 local bp=maker_run(m,"/blueprint").blueprint_export
 if not bp then return nil end
 local t=breaker_run(breaker_initial,bp)
 if t.loaded~=true then return nil end
 for k in pairs(initial) do if k~="dungeon" and k~="gear" then t[k]=s[k] end end
 local row=breaker_run(t,"/save origin").save_row
 if not row or row=="" then return nil end
 return t,m
end
local function effective_room(m,id)
 local k=staff_index[id];if k then local n=tonumber(m.staffing:sub(k,k));if n>0 then return n end end;return room_assignments[id]
end
local function topology_sets(t,s,sector,m)
 local pending,done={},{}
 for idx,id in ipairs(tactical_ids) do
  if tactical_items[id].sector==sector then
   local pos=math.floor((idx-1)/4)+1;local bit=2^((idx-1)%4)
   if math.floor(tonumber(t.active:sub(pos,pos),16)/bit)%2==1 then
    local dest=math.floor(tonumber(s.visited:sub(pos,pos),16)/bit)%2==1 and done or pending
    dest[effective_room(m,id)]=true
   end
  end
 end
 return pending,done
end
local function room_open(mode,pending,r)
 if mode=="1" then for i=1,r-1 do if pending[i] then return false end end
 elseif mode=="2" and r>1 and pending[1] then return false end
 return true
end
local function valid(s)
 if not rp_chat_row(s,"check") then return false end
 local t,m=projection(s);if not t or (has_gear and gear_decode(s)==nil) then return false end
 if has_layout and m then
  for sec=1,#m.layout do
   local pending,done=topology_sets(t,s,sec,m);local mode=m.layout:sub(sec,sec)
   for r in pairs(done) do if not room_open(mode,pending,r) then return false end end
   if s.event~=0 and tactical_items[s.event].sector==sec and not room_open(mode,pending,effective_room(m,s.event)) then return false end
  end
 end
 return true
end
local function tactical_report(s)
 if s.dungeon=="" then return "No dungeon loaded." end
 local t=projection(s);local remaining=0
 for idx,id in ipairs(tactical_ids) do
  local bit=2^((idx-1)%4);local pos=math.floor((idx-1)/4)+1
  if tactical_items[id].sector==s.ring and math.floor(tonumber(t.active:sub(pos,pos),16)/bit)%2==1 and math.floor(tonumber(s.visited:sub(pos,pos),16)/bit)%2==0 then remaining=remaining+1 end
 end
 local out=string.format("seq=%d; ring=%d; loot=%d; integrity=%d; supplies=%d; alertness=%d; remaining=%d; event=%d",s.seq,s.ring,s.loot,s.integrity,s.supplies,s.alertness,remaining,s.event)
 local e=tactical_items[s.event];if e then out=out..string.format("; kind=%s; danger=%d; worth=%d",e.kind,e.danger,e.worth) end
 return out
end
local function available_routes(s)
 local out={};if s.dungeon=="" or s.event~=0 or s.integrity<=0 then return out end
 local t,m=projection(s);if not t then return out end
 local pending,mode={},"0";if has_layout and m and s.ring<=#m.layout then pending=topology_sets(t,s,s.ring,m);mode=m.layout:sub(s.ring,s.ring) end
 for idx,id in ipairs(tactical_ids) do
  local bit=2^((idx-1)%4);local pos=math.floor((idx-1)/4)+1
  if tactical_items[id].sector==s.ring and math.floor(tonumber(t.active:sub(pos,pos),16)/bit)%2==1 and math.floor(tonumber(s.visited:sub(pos,pos),16)/bit)%2==0 and (not has_layout or room_open(mode,pending,effective_room(m,id))) then out[#out+1]=id end
 end
 return out
end
local function route_report(s,page)
 if s.dungeon=="" then return "No dungeon loaded." end
 local ids=available_routes(s);local pages=math.max(1,math.ceil(#ids/20))
 if page<1 or page>pages then return "No such route page." end
 local out={};for k=(page-1)*20+1,math.min(page*20,#ids) do out[#out+1]=string.format("%d",ids[k]) end
 return string.format("ring=%d; page=%d/%d; available=",s.ring,page,pages)..(#out>0 and table.concat(out,",") or "none")
end
local function run()
 local s={};for k in pairs(initial) do s[k]=state[k] end
 if not valid(s) or type(user_message)~="string" then return {} end
 local msg=user_message
 if has_layout and msg=="/layout" then local _,m=projection(s);return {report=m and ("layout="..m.layout.."; 0=open; 1=linear; 2=fork") or "No dungeon loaded."} end
 if has_gear and msg=="/gear" then return {report="gear="..s.gear} end
 if navigation then
  local page=msg:match("^/routes ([1-9][0-9]*)$")
  if msg=="/routes" or (page and #page<=3) then return {report=route_report(s,tonumber(page) or 1)} end
 end
 if tactical and msg=="/scout" then return {report=tactical_report(s)} end
 if msg:sub(1,5)=="/save" then
  local cp=msg:match("^/save ([a-z][a-z0-9_]*)$")
  if not cp or #cp>12 then return {save_header="!invalid_checkpoint",save_row="",save_tail=""} end
  local h="/load\n"..rp_head..cp;local row=rp_chat_row(s,cp)
  if #h>200 or not row or #row>400 then return {save_header="!overflow",save_row="",save_tail=""} end
  return {save_header=h,save_row=row:sub(1,200),save_tail=row:sub(201)}
 end
 if msg:sub(1,6)=="/load\n" and #msg<=601 then
  local t=rp_chat_load(msg)
  if t and #msg<=601 then
   local lines=rp_split(msg,"\n");local cp=lines[2]:sub(#rp_head+1)
   if #cp<=12 and #lines[2]+6<=200 and #lines[3]<=400 and valid(t) then
    for k,v in pairs(t) do if v~=s[k] then return t end end;return tactical and {report=tactical_report(s)} or {}
   end
  end
 end
 if s.dungeon=="" then
  if msg:sub(1,6)=="/test\n" then msg="/load\n"..msg:sub(7) end
  if msg:sub(1,6)~="/load\n" then return {} end
  local row=maker_origin(msg);if not row or #row>200 then return {} end
  s.dungeon=row;return s
 end
 if msg:sub(1,4)~="/dc " then return {} end
 if has_layout then
  local n=msg:match("^/dc ([1-9][0-9]*) explore$")
  if n then
   if #n>6 or tonumber(n)~=s.seq+1 then return {} end
   local routes=available_routes(s);if #routes==0 then return {} end
   s.rng=s.rng*48271%2147483647;s.event=routes[s.rng%#routes+1];s.seq=tonumber(n)
   if valid(s) then return s end;return {}
  end
 end
 if has_gear then local g=gear_action(s,msg);if g then if g.seq~=nil and not valid(g) then return {} end;return g end end
 if navigation then
  local seq,target=msg:match("^/dc ([1-9][0-9]*) enter ([1-9][0-9]*)$")
  if seq and #seq<=6 and #target<=4 and tonumber(seq)==s.seq+1 then
   for _,id in ipairs(available_routes(s)) do if id==tonumber(target) then s.seq=tonumber(seq);s.event=id;if valid(s) then return s end;return {} end end
  end
 end
 if tactical then
  local seed=msg:match("^/dc 1 seed ([1-9][0-9]*)$")
  if seed and #seed<=10 and s.seq==0 and tonumber(seed)<2147483647 then s.seq=1;s.rng=tonumber(seed);return s end
  local seq,verb=msg:match("^/dc ([1-9][0-9]*) ([a-z]+)$")
  if seq and #seq<=6 and tonumber(seq)==s.seq+1 and (verb=="disarm" or verb=="parley") and s.event~=0 and s.supplies>0 and s.integrity>0 then
   local e=tactical_items[s.event]
   if e and ((verb=="disarm" and e.kind=="trap") or (verb=="parley" and (e.kind=="staff" or e.kind=="encounter"))) then
    for idx,id in ipairs(tactical_ids) do if id==s.event then
     local pos=math.floor((idx-1)/4)+1;local bit=2^((idx-1)%4);local nib=tonumber(s.visited:sub(pos,pos),16)
     s.visited=s.visited:sub(1,pos-1)..string.format("%x",nib+bit)..s.visited:sub(pos+1);break end end
    s.event=0;s.supplies=s.supplies-1;s.seq=tonumber(seq);if valid(s) then return s end;return {}
   end
  end
 end
 local t=breaker_run(projection(s),msg)
 if t.seq==nil then return {} end
 local out={dungeon=s.dungeon};for k in pairs(initial) do if k=="gear" then out[k]=s[k] elseif k~="dungeon" then out[k]=t[k] end end
 if valid(out) then return out end;return {}
end
local result=run()
if tactical and result.report==nil and type(user_message)=="string" then
 if result.seq~=nil then result.report=tactical_report(result)
 elseif user_message:sub(1,4)=="/dc " or user_message:sub(1,6)=="/load\n" or user_message:sub(1,6)=="/test\n" then result.report="Rejected; no gameplay change." end
end
for _,k in ipairs({"save_header","save_row","save_tail"}) do if result[k]==nil and type(state[k])=="string" and state[k]~="" then result[k]="" end end
if tactical and result.report==nil and type(state.report)=="string" and state.report~="" then result.report="" end
return result
'''


def script(b):
    if hasattr(b,"outcome_script"):return b.outcome_script()
    if hasattr(b,"history_script"):return b.history_script()
    # Embed the existing generated engines as isolated functions, with scoped host globals.
    # No load/eval, external files, or dependencies in the deployed script.
    code=(adapter({'profile':b.profile(),'domain':'breaker'})['code']+'\n'+
        'local function maker_run(state,user_message)\n'+catalog_script(b.maker,'maker')+'\nend\n'+
        'local function breaker_run(state,user_message)\n'+catalog_script(b.base,'breaker')+'\nend\n'+
        ''.join('local '+k+'='+lua(v)+'\n' for k,v in {'initial':b.initial(),'maker_initial':b.maker.initial('maker'),'breaker_initial':b.base.initial('breaker'),'origin_header':b.origin_header,'tactical':b.tactics,'navigation':b.navigation,'has_gear':b.equipment is not None,'has_layout':b.layout,'room_assignments':b.maker.rooms if b.layout else {},'staff_index':{i:k+1 for i,k in getattr(b.maker,'staff_index',{}).items()},'gear_policy':b.equipment or {},'tactical_ids':b.base.ids if b.tactics else [],'tactical_items':{i:{k:e[k] for k in ('sector','kind','danger','worth')} for i,e in b.base.items.items()} if b.tactics else {}}.items())+(equipment.LUA if b.equipment is not None else "")+WRAPPER)
    return wrap_script(code) if b.tactics else code


def native_candidate(b):
    vs=[]
    for k,s in b.profile()['domains']['breaker'].items():
        v={'id':k,'name':k,'default':b.initial()[k],'hide_from_status':False}
        if s['type']=='integer':v.update(type='number',integer=True,min=s['min'],max=s['max'])
        else:v.update(type='text')
        vs.append(v)
    for k in ('save_header','save_row','save_tail'):vs.append({'id':k,'name':k,'type':'text','default':'','hide_from_status':False})
    guide=GUIDE
    if b.tactics:
        vs.append({'id':'report','name':'Scout report','type':'text','default':'','hide_from_status':False})
        guide=guide.replace('without code fences','with or without plain/text code fences')
        guide+=' '+CHAT_GUIDE+' /scout reports actual numeric encounter metadata without state changes. /dc 1 seed N selects an independent expedition seed before any action. /dc N disarm (trap) or parley (staff or encounter) spends one supply to clear the pending obstacle with no injury or loot; neutral experimental mechanics, not a claim about NPC consent or feelings.'
    if b.navigation:guide+=' /routes or /routes PAGE lists up to 20 available operational encounter IDs in the current sector. /dc N enter ID selects one directly without advancing RNG. Pending, visited, damaged, reserved and other-sector installations cannot be entered. No room connectivity is implied.'
    if b.equipment is not None:guide+=equipment.guide(b.equipment)
    if b.layout:guide=guide.replace('No room connectivity is implied.','Access obeys the saved room topology. /layout reports the selected modes. Empty or nonoperational rooms do not block progress. No tracked physical coordinates or position.')
    if hasattr(b,"outcome_script"):
        from .breaker_outcomes import GUIDE as OUTCOME_GUIDE
        guide+=OUTCOME_GUIDE
        if getattr(b,"notebook",False):
            from .breaker_outcomes import NOTE_GUIDE
            guide+=NOTE_GUIDE
    elif hasattr(b,"history_script"):
        from .breaker_history import GUIDE as HISTORY_GUIDE
        guide+=HISTORY_GUIDE
    d={'name':b.base.spec['game']+' Portable Breaker','description':guide,'very_nsfw':False,'hide_on_owner_profile':True,'user_instructions':guide,'definition':{'variables':vs,'rules':{'phase_1':[{'id':'portable_expedition','type':'logic','label':'Restore Maker origin and validate expedition','condition':{'type':'always'},'actions':[{'type':'run_code','code':script(b)}]}],'phase_2':[]},'starting_context':{'lorebooks':[]},'starting_scenarios':[],'prompt_template':None,'status_template':None}}
    return build({'draft':d,'metadata':{},'reviewed':True})
