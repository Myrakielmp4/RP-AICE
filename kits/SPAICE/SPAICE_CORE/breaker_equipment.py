"""Neutral, optional expedition gear. Canonical packed ownership and wear.
One local owner, no external wallet or Playbook dependencies.
"""
import re
from .catalog_engine import integer
from .game_save import exact

CAP=8
EMPTY='0;'

def policy_for(base,policy):
    if not isinstance(policy,dict) or not policy:raise ValueError('Expected nonempty equipment policy')
    out={}
    for k,v in policy.items():
        if not isinstance(k,str) or not re.fullmatch(r'[1-9][0-9]{0,3}',k):raise ValueError('Invalid equipment ID')
        i=int(k);exact(v,('protection','durability','repair_supply') if isinstance(v,dict) and 'repair_supply' in v else ('protection','durability'))
        if 'repair_supply' in v and not integer(v['repair_supply'],1,6):raise ValueError('Invalid equipment service cost')
        if i not in base.items or base.items[i]['kind']!='reward' or base.items[i]['review_required'] or not integer(v['protection'],1,5) or not integer(v['durability'],1,9):raise ValueError('Equipment requires an enabled catalog reward and bounded protection/durability')
        out[i]=dict(v)
    return out

def encode(equipped,items):
    return str(equipped)+';'+','.join(f'{i}:{items[i]}' for i in sorted(items))

def decode(text,policy,visited):
    if not isinstance(text,str) or not re.fullmatch(r'(0|[1-9][0-9]{0,3});(?:[1-9][0-9]{0,3}:[0-9](?:,[1-9][0-9]{0,3}:[0-9])*)?',text):raise ValueError('Invalid gear row')
    k,body=text.split(';');k=int(k);items={}
    for part in body.split(',') if body else []:
        i,d=map(int,part.split(':'))
        if i in items or i not in policy or i not in visited or d>policy[i]['durability']:raise ValueError('Invalid gear ownership or durability')
        items[i]=d
    if len(items)>CAP or (k and items.get(k,0)==0) or encode(k,items)!=text:raise ValueError('Noncanonical gear')
    return k,items

def action(b,s,message):
    """None = delegate to base engine; unchanged state = rejected gear command."""
    m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) (claim|equip|unequip|drop|resolve|service)(?: ([1-9][0-9]{0,3}))?',message)
    if not m:return None
    seq,op=int(m[1]),m[2];i=int(m[3]) if m[3] else None
    k,items=decode(s['gear'],b.equipment,b.base.unmask(s['visited']))
    if op=='resolve' and not k:return None
    if seq!=s['seq']+1 or not s['integrity']:return s
    t=dict(s,seq=seq)
    if op=='claim':
        if not i or s['event']!=i or i not in b.equipment or i in items or len(items)>=CAP:return s
        e=b.base.items[i];t.update(event=0,visited=b.base.mask(b.base.unmask(s['visited'])|{i}),integrity=max(0,s['integrity']-max(0,e['danger'])))
        if t['integrity']:
            items[i]=b.equipment[i]['durability'];t['loot']=min(99999,s['loot']+max(0,e['worth']))
    elif op=='resolve':
        if i is not None or not s['event']:return s
        e=b.base.items[s['event']];damage=max(0,e['danger']);t.update(event=0,visited=b.base.mask(b.base.unmask(s['visited'])|{s['event']}),integrity=max(0,s['integrity']-max(0,damage-b.equipment[k]['protection'])))
        if t['integrity']:t['loot']=min(99999,s['loot']+max(0,e['worth']))
        if damage:
            items[k]-=1
            if not items[k]:k=0
    else:
        if s['event']:return s
        if op=='service' and i in items and b.equipment[i].get('repair_supply') and items[i]<b.equipment[i]['durability'] and s['supplies']>=b.equipment[i]['repair_supply']:
            items[i]+=1;t['supplies']-=b.equipment[i]['repair_supply']
        elif op=='equip' and i in items and items[i]>0 and k!=i:k=i
        elif op=='unequip' and i is None and k:k=0
        elif op=='drop' and i in items:
            del items[i]
            if k==i:k=0
        else:return s
    t['gear']=encode(k,items)
    return t if b.valid(t) else s

GUIDE=(' /gear lists carried equipment and the equipped ID. /dc N claim ID claims the matching pending configured reward, instead of resolve/avoid; '
       'no automatic acquisition. At most eight carried items; one equipped at a time. /dc N equip ID, unequip, drop ID only outside pending encounters. '
       'An equipped item reduces positive damage on resolve by its configured protection, loses one durability per damaging attempt, and automatically unequips at zero. '
       'Broken gear remains carried until dropped. No trade. Claim uses the reward danger without equipment protection. '
       'These are explicit experimental numerical policies, not universal canon. Gear belongs to the Breaker save and never changes the original Maker state.')

def guide(policy):
    if any('repair_supply' in v for v in policy.values()):
        return GUIDE+' /dc N service ID restores one durability to a carried serviceable item at its configured supply cost, outside pending encounters only; broken gear stays unequipped until explicitly equipped. No automatic service.'
    return GUIDE+' No repair in this profile.'

LUA=r'''
local function gear_encode(k,items)
 local ids={};for i in pairs(items) do ids[#ids+1]=i end;table.sort(ids)
 local row={};for _,i in ipairs(ids) do row[#row+1]=string.format("%d:%d",i,items[i]) end
 return string.format("%d;",k)..table.concat(row,",")
end
local function gear_visited(s,i)
 for idx,id in ipairs(tactical_ids) do if id==i then
  local pos=math.floor((idx-1)/4)+1;local nib=tonumber(s.visited:sub(pos,pos),16)
  return nib~=nil and math.floor(nib/2^((idx-1)%4))%2==1
 end end;return false
end
local function gear_decode(s)
 if type(s.gear)~="string" or #s.gear>200 then return nil end
 local raw,body=s.gear:match("^(%d+);(.*)$");if not raw or #raw>4 then return nil end
 local k=tonumber(raw);local items={};local count=0
 if body~="" then for part in (body..","):gmatch("(.-),") do
  local a,b=part:match("^([1-9]%d*):(%d)$");if not a or #a>4 then return nil end
  local i,d=tonumber(a),tonumber(b);local p=gear_policy[i]
  if items[i]~=nil or not p or d>p.durability or not gear_visited(s,i) then return nil end
  items[i]=d;count=count+1;if count>8 then return nil end
 end end
 if (k~=0 and (not items[k] or items[k]==0)) or gear_encode(k,items)~=s.gear then return nil end
 return k,items,count
end
local function gear_visit(s,i)
 for idx,id in ipairs(tactical_ids) do if id==i then
  local pos=math.floor((idx-1)/4)+1;local bit=2^((idx-1)%4);local nib=tonumber(s.visited:sub(pos,pos),16)
  s.visited=s.visited:sub(1,pos-1)..string.format("%x",nib+bit)..s.visited:sub(pos+1);return
 end end
end
local function gear_action(s,msg)
 local raw,op,arg=msg:match("^/dc ([1-9]%d*) ([a-z]+) ([1-9]%d*)$")
 if not raw then raw,op=msg:match("^/dc ([1-9]%d*) ([a-z]+)$") end
 if not raw or #raw>6 or (arg and #arg>4) or (op~="claim" and op~="equip" and op~="unequip" and op~="drop" and op~="resolve" and op~="service") then return nil end
 local k,items,count=gear_decode(s);local i=tonumber(arg)
 if op=="resolve" and k==0 then return nil end
 if tonumber(raw)~=s.seq+1 or s.integrity==0 then return {} end
 if op=="claim" then
  if not i or s.event~=i or not gear_policy[i] or items[i]~=nil or count>=8 then return {} end
  local e=tactical_items[i];gear_visit(s,i);s.event=0;s.integrity=math.max(0,s.integrity-math.max(0,e.danger))
  if s.integrity>0 then items[i]=gear_policy[i].durability;s.loot=math.min(99999,s.loot+math.max(0,e.worth)) end
 elseif op=="resolve" then
  if i or s.event==0 then return {} end
  local e=tactical_items[s.event];local damage=math.max(0,e.danger);gear_visit(s,s.event);s.event=0
  s.integrity=math.max(0,s.integrity-math.max(0,damage-gear_policy[k].protection))
  if s.integrity>0 then s.loot=math.min(99999,s.loot+math.max(0,e.worth)) end
  if damage>0 then items[k]=items[k]-1;if items[k]==0 then k=0 end end
 else
  if s.event~=0 then return {} end
  if op=="service" and i and items[i]~=nil and gear_policy[i].repair_supply and items[i]<gear_policy[i].durability and s.supplies>=gear_policy[i].repair_supply then
   items[i]=items[i]+1;s.supplies=s.supplies-gear_policy[i].repair_supply
  elseif op=="equip" and i and items[i] and items[i]>0 and k~=i then k=i
  elseif op=="unequip" and not i and k~=0 then k=0
  elseif op=="drop" and i and items[i]~=nil then items[i]=nil;if k==i then k=0 end
  else return {} end
 end
 s.gear=gear_encode(k,items);s.seq=tonumber(raw);return s
end
'''
