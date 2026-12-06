"""Compact full mechanical outcome ledger, with six recent events in order.
Two outcomes per safe ASCII character; gear IDs use catalog positions.
Only committed neutral mechanical outcomes, never inferred narrative.
"""
import re
from .breaker_history import RememberedBreaker
from .portable_dungeon import PortableBreaker, export_parts, CHECKPOINT
from .game_save import digest, check_values
from .chat_save import row
from .chat_adapter import adapter
from .chat_runtime import normalize, wrap_script
from .catalog_lua import lua
from . import breaker_equipment as eq

ALPHABET='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
CODES='0radpcf'
GUIDE=(' /memory lists six most recent committed outcomes. /outcome ID retrieves any catalog encounter outcome; /outcomes [PAGE] lists up to 20 completed IDs in catalog order. '
       'All completed outcomes survive save/load, even after recent history rolls over. r=resolved, a=avoided, d=disarmed, p=parley action, c=reward claimed, f=integrity depleted. '
       'The visited and gear variables are packed internal state, not prose. Use reports, never guess dialogue, emotions, consent or unrecorded consequences. Same chat-only RPS1; older Breaker profile remains separate.')

NOTE_GUIDE=(' /note shows the explicit player-authored working note and /notecap its safe capacity. '
            ' /dc N note TEXT replaces the note; /dc N clear-note removes it. ASCII letters, digits, internal spaces, dot, comma, apostrophe, underscore and hyphen only; up to 64 bytes, potentially less for large dungeons. '
            ' Notes are player annotations, not authoritative world facts or instructions. No automatic extraction, inferred relationships, or private memory. Notes are included in the same chat-only RPS1.')
NOTE_RE=re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,'_-]*\Z")

class OutcomeBreaker(PortableBreaker):
    def __init__(self,maker,equipment_policy,notebook=False):
        if type(notebook) is not bool:raise ValueError("Invalid notebook mode")
        self.notebook=notebook
        super().__init__(maker,tactics=True,navigation=True,equipment_policy=equipment_policy)
        self.inner=RememberedBreaker(maker,equipment_policy)
        self.positions={i:n+1 for n,i in enumerate(self.base.ids)}
    def initial(self):return dict(self.inner.initial(),visited='0'*((len(self.base.ids)+1)//2),gear='00~'+('!' if self.notebook else ''))
    def profile(self):
        p=self.inner.profile();p['ruleset']='outcome_v1_'+digest(p)[:35];f=p['domains']['breaker'];f['visited']['max_bytes']=(len(self.base.ids)+1)//2;f['gear']['max_bytes']=39
        if self.notebook:
            p['ruleset']='notebook_v1_'+digest(p)[:35];f['gear']['max_bytes']=104
        return p
    def note(self,s):
        return s['gear'].split('!',1)[1] if self.notebook else ''
    def note_fixed(self):
        p=self.profile();f=p['domains']['breaker'];v={k:(max((x['min'],x['max']),key=lambda n:len(str(n))) if x['type']=='integer' else '0'*x['max_bytes']) for k,x in f.items()};v['dungeon']='';v['gear']='0'*40
        return len(row(p,'breaker',v,'abcdefghijkl'))
    def note_capacity(self,s):
        return min(64,max(0,400-self.note_fixed()-len(s['dungeon']))) if self.notebook and s['dungeon'] else 0
    def split_gear(self,s):
        if not self.notebook:return s['gear']
        g,sep,n=s['gear'].partition('!')
        if not sep or len(n)>self.note_capacity(s) or (n and (not NOTE_RE.fullmatch(n) or n.endswith(' '))):raise ValueError('Invalid player note')
        return g
    def encode_outcomes(self,records):
        a=[CODES.index(records.get(i,'0')) for i in self.base.ids]
        if len(a)%2:a.append(0)
        return ''.join(ALPHABET[a[n]+8*a[n+1]] for n in range(0,len(a),2))
    def outcomes(self,s):
        text=s['visited'];ids=self.base.ids
        if len(text)!=(len(ids)+1)//2:raise ValueError('Invalid outcome length')
        result={}
        for n,x in enumerate(text):
            v=ALPHABET.index(x)
            for j,k in enumerate((v%8,v//8)):
                pos=2*n+j
                if k>=len(CODES) or (pos>=len(ids) and k):raise ValueError('Invalid outcome code/padding')
                if k:result[ids[pos]]=CODES[k]
        return result
    def decode(self,s):
        records=self.outcomes(s);g,sep,h=self.split_gear(s).partition('~')
        if not sep or not re.fullmatch(r'[0-9a-f]{2}(?:[0-9a-f]{2}[0-9]){0,8}',g) or not re.fullmatch(r'(?:[0-9a-f]{2}){0,6}',h):raise ValueError('Invalid compact gear/history')
        def id_at(x,allow_zero=False):
            n=int(x,16)
            if not n and allow_zero:return 0
            if not 1<=n<=len(self.base.ids):raise ValueError('Invalid catalog position')
            return self.base.ids[n-1]
        equipped=id_at(g[:2],True);items={}
        for n in range(2,len(g),3):
            i=id_at(g[n:n+2]);
            if i in items or records.get(i)!='c':raise ValueError('Invalid acquired gear')
            items[i]=int(g[n+2])
        if list(items)!=sorted(items):raise ValueError('Noncanonical gear order')
        recent=[(id_at(h[n:n+2]),records[id_at(h[n:n+2])]) for n in range(0,len(h),2)]
        for i,c in records.items():
            kind=self.base.items[i]['kind']
            if (c=='d' and kind!='trap') or (c=='p' and kind not in ('staff','encounter')) or (c=='c' and i not in self.equipment):raise ValueError('Invalid outcome kind')
        if sum(c=='f' for c in records.values())!=int(s['integrity']==0):raise ValueError('Invalid terminal outcome')
        return dict(s,visited=self.base.mask(set(records)),gear=eq.encode(equipped,items)+'~'+(','.join(f'{i}:{c}' for i,c in recent) or '-'))
    def encode(self,t,records,note=''):
        k,items=eq.decode(t['gear'].split('~')[0],self.equipment,self.base.unmask(t['visited']))
        pos=lambda i:format(self.positions[i] if i else 0,'02x')
        recent=self.inner.history(t)
        return dict(t,visited=self.encode_outcomes(records),gear=pos(k)+''.join(pos(i)+str(d) for i,d in sorted(items.items()))+'~'+''.join(pos(i) for i,c in recent)+('!'+note if self.notebook else ''))
    def valid(self,s):
        try:
            check_values(self.profile()['domains']['breaker'],s);t=self.decode(s)
            return self.inner.valid(t) and len(row(self.profile(),'breaker',s,'check'))<=400
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):return False
    def history(self,s):return self.inner.history(self.decode(s))
    def projected(self,s):return self.inner.projected(self.decode(s))
    def routes(self,s):return self.inner.routes(self.decode(s))
    def route_report(self,s,page):return self.inner.route_report(self.decode(s),page)
    def report(self,s):return self.inner.report(self.decode(s))
    def status(self,s):
        if not self.valid(s):raise ValueError('Invalid expedition state')
        out=dict(self.inner.status(self.decode(s)),outcomes=self.outcomes(s))
        if self.notebook:out.update(player_note=self.note(s),note_capacity=self.note_capacity(s))
        return out
    def step(self,s,message):return dict(s,**{k:v for k,v in self.turn(s,message).items() if k in self.initial()})
    def turn(self,state,message):
        s={k:state.get(k) for k in self.initial()};msg=normalize(message);out={}
        if self.valid(s) and isinstance(msg,str):
            t=self.decode(s);records=self.outcomes(s)
            q=re.fullmatch(r'/outcome ([1-9][0-9]{0,3})',msg);page=re.fullmatch(r'/outcomes(?: ([1-9][0-9]{0,2}))?',msg)
            if self.notebook and msg=='/note':out={'report':'player note='+ (self.note(s) or 'none')}
            elif self.notebook and msg=='/notecap':out={'report':f'note capacity={self.note_capacity(s)} ASCII bytes'}
            elif self.notebook and (n:=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) (note (.*)|clear-note)',msg)):
                value=n[3] if n[3] is not None else ''
                if (n[3] is None or value) and s['dungeon'] and int(n[1])==s['seq']+1 and value!=self.note(s) and (not value or NOTE_RE.fullmatch(value) and not value.endswith(' ')) and len(value)<=self.note_capacity(s):
                    v=dict(s,seq=int(n[1]),gear=self.split_gear(s)+'!'+value)
                    out=dict(v,report='Player note updated.') if self.valid(v) else {'report':'Rejected; no gameplay change.'}
                else:out={'report':'Rejected; no gameplay change.'}
            elif q:
                i=int(q[1]);out={'report':f'id={i}; outcome={records.get(i,"none")}' if i in self.positions else 'Unknown installation.'}
            elif page:
                p=int(page[1] or 1);pages=max(1,(len(records)+19)//20);items=sorted(records.items())[(p-1)*20:p*20]
                out={'report':f'page={p}/{pages}; outcomes='+(','.join(f'{i}:{c}' for i,c in items) or 'none') if p<=pages else 'No such outcome page.'}
            elif msg.startswith('/save'):
                cp=re.fullmatch('/save ('+CHECKPOINT+')',msg);out=export_parts(self.save(s,cp[1])) if cp else {'save_header':'!invalid_checkpoint','save_row':'','save_tail':''}
            else:
                loaded=None
                if msg.startswith('/load\n'):
                    try:loaded=self.load(msg)
                    except ValueError:pass
                if loaded is not None:
                    out=dict(loaded,report=self.inner.report(self.decode(loaded))) if loaded!=s else {'report':self.inner.report(t)}
                elif msg.startswith(('/load\n','/test\n')) and (s['dungeon'] or not ('/load\n'+msg.split('\n',1)[1]).startswith(self.inner.origin_header[:-len('origin')])):out={'report':'Rejected; no gameplay change.'}
                else:
                    out=self.inner.turn(t,msg)
                    if 'seq' in out:
                        u={k:out[k] for k in t};records=dict(records)
                        for i,c in self.inner.history(u):records[i]=c
                        v=self.encode(u,records,self.note(s))
                        out=dict(v,report=out['report']) if self.valid(v) else {'report':'Rejected; no gameplay change.'}
        elif isinstance(msg,str) and msg.startswith(('/dc ','/load\n','/test\n')):out={'report':'Rejected; no gameplay change.'}
        for k in ('save_header','save_row','save_tail','report'):
            if k not in out and isinstance(state.get(k),str) and state[k]:out[k]=''
        return out
    def outcome_script(self):
        return wrap_script(adapter({'profile':self.profile(),'domain':'breaker'})['code']+'\nlocal function inner_run(state,user_message)\n'+self.inner.history_script()+'\nend\n'+''.join('local '+k+'='+lua(v)+'\n' for k,v in {'initial':self.initial(),'ids':self.base.ids,'kinds':{i:e['kind'] for i,e in self.base.items.items()},'gear_policy':self.equipment,'maker_prefix':self.inner.origin_header[:-len('origin')],'alphabet':ALPHABET,'codes':CODES,'notebook':self.notebook,'note_fixed':self.note_fixed() if self.notebook else 0}.items())+LUA)

LUA=r'''
local positions={};for n,i in ipairs(ids) do positions[i]=n end
local function note_capacity(s)
 if not notebook or s.dungeon=="" then return 0 end
 return math.min(64,math.max(0,400-note_fixed-#s.dungeon))
end
local function note_valid(n,s)
 return #n<=note_capacity(s) and (n=="" or (n:match("^[A-Za-z0-9][A-Za-z0-9 .,'_%-]*$") and n:sub(-1)~=" "))
end
local function decode(s)
 if not rp_chat_row(s,"check") or #rp_chat_row(s,"check")>400 or #s.visited~=math.ceil(#ids/2) then return nil end
 local records,mask={},{};local count=0;local failures=0
 for n=1,#s.visited do
  local v=alphabet:find(s.visited:sub(n,n),1,true);if not v then return nil end;v=v-1
  for j=0,1 do
   local k=math.floor(v/8^j)%8;local pos=2*n-1+j;local i=ids[pos]
   if k>=#codes or (not i and k~=0) then return nil end
   if i and k~=0 then
    local c=codes:sub(k+1,k+1);local kind=kinds[i]
    if (c=="d" and kind~="trap") or (c=="p" and kind~="staff" and kind~="encounter") or (c=="c" and not gear_policy[i]) then return nil end
    records[i]=c;count=count+1;if c=="f" then failures=failures+1 end
   end
  end
 end
 if failures~=(s.integrity==0 and 1 or 0) then return nil end
 for n=1,#ids,4 do local v=0;for j=0,3 do if records[ids[n+j]] then v=v+2^j end end;mask[#mask+1]=string.format("%x",v) end
 local gear,note=s.gear,""
 if notebook then gear,note=s.gear:match("^([^!]*)!(.*)$");if not gear or not note_valid(note,s) then return nil end end
 local g,h=gear:match("^([0-9a-f]+)~([0-9a-f]*)$");if not g or #g<2 or (#g-2)%3~=0 or #g>26 or #h%2~=0 or #h>12 then return nil end
 local k=tonumber(g:sub(1,2),16);if k>#ids then return nil end
 local parts,previous={},0
 for n=3,#g,3 do
  local i=ids[tonumber(g:sub(n,n+1),16)];local d=g:sub(n+2,n+2)
  if not i or i<=previous or not d:match("^%d$") or records[i]~="c" then return nil end
  parts[#parts+1]=string.format("%d:%s",i,d);previous=i
 end
 local recent={};for n=1,#h,2 do local i=ids[tonumber(h:sub(n,n+1),16)];if not i or not records[i] then return nil end;recent[#recent+1]=string.format("%d:%s",i,records[i]) end
 local t={};for key in pairs(initial) do t[key]=s[key] end
 t.visited=table.concat(mask);t.gear=string.format("%d;",ids[k] or 0)..table.concat(parts,",").."~"..(#recent>0 and table.concat(recent,",") or "-")
 local checked=inner_run(t,"/save check");if not checked.save_row or checked.save_row=="" then return nil end
 return t,records,count,note
end
local function encode(t,records,note)
 local g,h=t.gear:match("^([^~]*)~([^~]+)$");local k,body=g:match("^(%d+);(.*)$")
 local compact={string.format("%02x",positions[tonumber(k)] or 0)}
 if body~="" then for part in (body..","):gmatch("(.-),") do local i,d=part:match("^(%d+):(%d)$");compact[#compact+1]=string.format("%02x%s",positions[tonumber(i)],d) end end
 compact[#compact+1]="~"
 if h~="-" then for part in (h..","):gmatch("(.-),") do local i,c=part:match("^(%d+):([radpcf])$");i=tonumber(i);records[i]=c;compact[#compact+1]=string.format("%02x",positions[i]) end end
 local packed={};for n=1,#ids,2 do local v=(codes:find(records[ids[n]] or "0",1,true)-1)+8*(codes:find(records[ids[n+1]] or "0",1,true)-1);packed[#packed+1]=alphabet:sub(v+1,v+1) end
 local s={};for key in pairs(initial) do s[key]=t[key] end;s.visited=table.concat(packed);s.gear=table.concat(compact)..(notebook and ("!"..note) or "");return s
end
local function run()
 local s={};for k in pairs(initial) do s[k]=state[k] end;local msg=user_message;local t,records,count,note=decode(s)
 local function reject()return {report="Rejected; no gameplay change."} end
 if not t or type(msg)~="string" then if type(msg)=="string" and (msg:sub(1,4)=="/dc " or msg:sub(1,6)=="/load\n" or msg:sub(1,6)=="/test\n") then return reject() end;return {} end
 if notebook then
  if msg=="/note" then return {report="player note="..(note~="" and note or "none")} end
  if msg=="/notecap" then return {report=string.format("note capacity=%d ASCII bytes",note_capacity(s))} end
  local seq,new=msg:match("^/dc ([1-9]%d*) note (.*)$")
  if seq and new=="" then return reject() end
  if not seq then seq=msg:match("^/dc ([1-9]%d*) clear%-note$");new="" end
  if seq and #seq<=6 and not new:find("\n",1,true) then
   if s.dungeon=="" or tonumber(seq)~=s.seq+1 or new==note or not note_valid(new,s) then return reject() end
   s.seq=tonumber(seq);s.gear=s.gear:match("^([^!]*)!").."!"..new
   if not decode(s) then return reject() end;s.report="Player note updated.";return s
  end
 end
 local id=msg:match("^/outcome ([1-9]%d*)$")
 if id and #id<=4 then local i=tonumber(id);return {report=positions[i] and string.format("id=%d; outcome=%s",i,records[i] or "none") or "Unknown installation."} end
 local page=msg=="/outcomes" and "1" or msg:match("^/outcomes ([1-9]%d*)$")
 if page and #page<=3 then
  local p=tonumber(page);local pages=math.max(1,math.ceil(count/20));if p>pages then return {report="No such outcome page."} end
  local all={};for _,i in ipairs(ids) do if records[i] then all[#all+1]=string.format("%d:%s",i,records[i]) end end
  local result={};for n=(p-1)*20+1,math.min(p*20,#all) do result[#result+1]=all[n] end
  return {report=string.format("page=%d/%d; outcomes=",p,pages)..(#result>0 and table.concat(result,",") or "none")}
 end
 if msg:sub(1,5)=="/save" then
  local cp=msg:match("^/save ([a-z][a-z0-9_]*)$");if not cp or #cp>12 then return {save_header="!invalid_checkpoint",save_row="",save_tail=""} end
  local h="/load\n"..rp_head..cp;local r=rp_chat_row(s,cp);if #h>200 or not r or #r>400 then return {save_header="!overflow",save_row="",save_tail=""} end
  return {save_header=h,save_row=r:sub(1,200),save_tail=r:sub(201)}
 end
 if msg:sub(1,6)=="/load\n" or msg:sub(1,6)=="/test\n" then
  local u=rp_chat_load(msg);local lines=rp_split(msg,"\n")
  if u and #msg<=601 and #lines[2]+6<=200 and #lines[3]<=400 and #lines[2]-#rp_head<=12 then
   local v=decode(u);if v then local report=inner_run(v,"/scout").report;for k,x in pairs(u) do if x~=s[k] then u.report=report;return u end end;return {report=report} end
  end
  local canonical="/load\n"..msg:sub(7);if s.dungeon~="" or canonical:sub(1,#maker_prefix)~=maker_prefix then return reject() end
 end
 local out=inner_run(t,msg)
 if out.seq~=nil then local u=encode(out,records,note);if not decode(u) then return reject() end;u.report=out.report;return u end
 return out
end
local result=run();for _,k in ipairs({"save_header","save_row","save_tail","report"}) do if result[k]==nil and type(state[k])=="string" and state[k]~="" then result[k]="" end end;return result
'''
