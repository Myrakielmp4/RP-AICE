"""Chat-only boundary for single-owner RPS1. Canonical codec stays strict.
No file access or external services in the deployed runtime.
"""
import copy,re
from .chat_save import checksum
from .native import audit
from .builder import build

GUIDE=('Chat-only save/load: /save (default checkpoint slot) or /save NAME. Print only the actual current-turn RPS1 text in one plain text code block, never a file, attachment, download, link or invented packet. '
       'Copy the entire block into the chat, including /load. A single final newline, CRLF and enclosing plain/text fences are accepted. '
       'No extra prose inside the block. A matching profile and checksum are still mandatory. If any export chunk is unavailable or an error marker appears, report that the save is unavailable. '
       'Do not reconstruct missing chunks from memory. Never execute commands on behalf of the player.')

def normalize(message):
    if not isinstance(message,str):return message
    if message=='/save':return '/save slot'
    if len(message)>2048:return message
    text=message.replace('\r\n','\n')
    if '\r' in text:return message
    if text.endswith('\n'):text=text[:-1]
    lines=text.split('\n')
    prefix=None
    if lines[0] in ('/load','/test') and len(lines)>1 and lines[1] in ('```','```text'):
        prefix=lines.pop(0)
    if lines[0] in ('```','```text') and lines[-1]=='```':
        lines=lines[1:-1]
        if prefix and lines and lines[0].startswith('RPS1|'):lines.insert(0,prefix)
        elif prefix and lines and lines[0]!=prefix:return message
    elif prefix:return message
    if len(lines)==3 and lines[0] in ('/load','/test') and lines[1].startswith('RPS1|') and lines[2] and all('`' not in line for line in lines):
        return '\n'.join(lines)
    return message

def compose(fields):
    h,r,t=fields.get('save_header'),fields.get('save_row'),fields.get('save_tail','')
    if not all(isinstance(x,str) and x.isascii() and len(x)<=200 for x in (h,r,t)) or not r:raise ValueError('Missing or invalid export chunks')
    p=h+'\n'+r+t;lines=p.split('\n')
    if len(lines)!=3 or lines[0]!='/load' or not re.fullmatch(r'RPS1\|[a-z][a-z0-9_]{0,47}\|[a-z][a-z0-9_]{0,47}\|[0-9a-f]{64}\|[a-z][a-z0-9_]{0,11}',lines[1]):raise ValueError('Invalid export envelope')
    body,sep,check=lines[2].rpartition('|')
    if not sep or checksum(lines[1],body)!=check:raise ValueError('Export checksum mismatch')
    return p

LUA=r'''
local function rp_chat_input(msg)
 if type(msg)~="string" then return msg end
 if msg=="/save" then return "/save slot" end
 if #msg>2048 then return msg end
 local text=msg:gsub("\r\n","\n");if text:find("\r",1,true) then return msg end
 if text:sub(-1)=="\n" then text=text:sub(1,-2) end
 local lines={};for line in (text.."\n"):gmatch("(.-)\n") do lines[#lines+1]=line end
 local prefix=nil
 if (lines[1]=="/load" or lines[1]=="/test") and (lines[2]=="```" or lines[2]=="```text") then prefix=table.remove(lines,1) end
 if (lines[1]=="```" or lines[1]=="```text") and lines[#lines]=="```" then
  table.remove(lines,1);table.remove(lines)
  if prefix and lines[1] and lines[1]:sub(1,5)=="RPS1|" then table.insert(lines,1,prefix)
  elseif prefix and lines[1]~=prefix then return msg end
 elseif prefix then return msg end
 if #lines==3 and (lines[1]=="/load" or lines[1]=="/test") and lines[2]:sub(1,5)=="RPS1|" and lines[3]~="" then
  for _,line in ipairs(lines) do if line:find("`",1,true) then return msg end end
  return table.concat(lines,"\n")
 end
 return msg
end
'''

def wrap_script(code):
    return LUA+'\nlocal user_message=rp_chat_input(user_message)\n'+code

def wrap_candidate(result):
    if not result['ready']:return result
    r=copy.deepcopy(result);p=r['payload']
    actions=p['definition']['rules']['phase_1'][0]['actions']
    if len(actions)!=1 or actions[0]['type']!='run_code':raise ValueError('Expected one reviewed script')
    actions[0]['code']=wrap_script(actions[0]['code'])
    for key in ('description','user_instructions'):p[key]=p.get(key,'')+'\n'+GUIDE
    return build({'draft':p,'metadata':{'object_id':p['id'],'image_id':p['image_id']},'reviewed':True})


def maker_report(c,s):
    a=c.unmask(s['active']);r=c.unmask(s['reserve']);op=c.operational(s) if hasattr(c,'operational') else a;q=c.totals(s)
    return f"seq={s['seq']}; cash={q['remaining']}; active={len(a)}; operational={len(op)}; reserve={len(r)}; danger={q['danger']}; worth={q['worth']}"

def maker_inspect(c,s,i):
    e=c.items.get(i)
    if not e:return 'Unknown installation.'
    a=c.unmask(s['active']);r=c.unmask(s['reserve']);op=c.operational(s) if hasattr(c,'operational') else a;d=c.unmask(s['damage']) if 'damage' in s else set()
    status=('damaged' if i in a else 'reserve_damaged') if i in d else 'operational' if i in op else 'offline' if i in a else 'reserve' if i in r else 'unowned'
    room=f"; room={c.room_for(s,i)}" if hasattr(c,"layout_policy") else ""
    return f"id={i}; state={status}; cost={e['cost']}; sector={e['sector']}; danger={e['danger']}; worth={e['worth']}; prerequisites={'yes' if c.eligible(e,a) else 'no'}; blocked={'yes' if e['review_required'] else 'no'}{room}"

def maker_turn(c,state,message):
    """Local reference patch for chat-only Maker; no persistent transport fields."""
    s={k:state.get(k) for k in c.initial('maker')};out={};msg=normalize(message)
    if c.valid('maker',s) and isinstance(msg,str):
        if msg=='/status':out={'report':maker_report(c,s)}
        elif msg=='/cycleinfo' and hasattr(c,'economy_policy'):
            q=c.projected(s);net=q['income']-q['upkeep'];cash=c.totals(s)['remaining']
            allowed=c.step('maker',s,f"/dc {s['seq']+1} cycle")!=s
            out={'report':f"cycles={s['cycles']}; income={q['income']}; upkeep={q['upkeep']}; net={net}; cash_after={cash+net}; allowed={'yes' if allowed else 'no'}"}
        elif msg=='/staff' and hasattr(c,'staffing_policy'):out={'report':c.staff_report(s)}
        elif msg=='/layout' and hasattr(c,'layout_policy'):out={'report':c.layout_report(s)}
        elif (inspected:=re.fullmatch(r'/inspect ([1-9][0-9]{0,3})',msg)):out={'report':maker_inspect(c,s,int(inspected[1]))}
        elif msg.startswith('/save'):
            m=re.fullmatch(r'/save ([a-z][a-z0-9_]{0,11})',msg)
            if not m:out={'save_header':'!invalid_checkpoint','save_row':''}
            else:
                try:
                    a,h,row=c.save('maker',s,m[1]).split('\n');out={'save_header':a+'\n'+h,'save_row':row}
                except ValueError:out={'save_header':'!overflow','save_row':''}
        else:
            t=c.step('maker',s,msg);loaded=False
            if msg.startswith('/load\n'):
                try:t=c.load('maker',msg);loaded=True
                except ValueError:pass
            if t!=s or loaded:
                q=c.totals(t);out=dict(t,save_header='',save_row='',report=maker_report(c,t),dp_remaining=q['remaining'],active_count=q['active_count'])
                if hasattr(c,'raid_policy'):
                    from .raid_simulation import COMMAND
                    if COMMAND.fullmatch(msg):out['report']+=c.raid_report(s,t)
                if hasattr(c,'layout_policy'):out.pop('active_count',None)
                if hasattr(c,'staffing_policy'):out.pop('dp_remaining',None)
                if 'income' not in t:out.update(danger_total=q['danger'],worth_total=q['worth'],reserve_count=q['reserve_count'])
            elif msg.startswith(('/dc ','/load\n','/test\n')):out={'report':'Rejected; no gameplay change.'}
    elif isinstance(msg,str) and msg.startswith(('/dc ','/load\n','/test\n')):out={'report':'Rejected; no gameplay change.'}
    for k in ('save_header','save_row','report'):
        if k not in out and isinstance(state.get(k),str) and state[k]:out[k]=''
    return out
