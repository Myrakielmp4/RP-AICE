"""Exact reference/compiled-Lua comparison; execute only bundled generated code."""
import copy,json,random,sys,tempfile,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from SPAICE_CORE.roster import Roster,EXPORTS
from SPAICE_CORE.roster_lua import script
from SPAICE_CORE.catalog_lua import lua
from SPAICE_CORE.chat_save import pack
base=json.loads((root/'templates/roster/workshop.request.json').read_text());rng=random.Random(280)
large={'domain':'maxroster','budget':999999,'members':[{'id':i,'name':f'Member {i}','cost':1,'max_hp':999} for i in range(88,100)],'stations':[{'id':i,'name':f'Station {i}','capacity':12} for i in range(84,100)],'equipment':[{'id':i,'name':f'Gear {i}','cost':1,'durability':999,'repair_cost':1} for i in range(84,100)]}
advanced=json.loads((root/'templates/roster/workshop-advancement.request.json').read_text())
maxadv=dict(large,domain='max_roster_12345',progression=[0,999],advancement={'evolutions':[{'member':e['id'],'id':9,'parent':0,'level':2,'name':'Advanced'} for e in large['members']],'skills':[]})
teams=json.loads((root/'templates/roster/workshop-teams.request.json').read_text())
maxteams=dict(maxadv,teams=[{'id':99,'name':'Team','slots':[{'id':i,'name':f'Slot {i}'} for i in range(88,100)]}])
count=0
for spec in (base,large,dict(base,progression=[0,10,50,999]),dict(large,domain="max_roster_12345",progression=[0,10,50,999]),advanced,maxadv,dict(base,teams=teams['teams']),teams,maxteams):
 r=Roster(spec);rows=[]
 def add(s,msg):
  u=r.turn(s,msg);rows.append([s.copy(),msg,u]);return dict(s,**u)
 s=r.initial()
 # New batch fixtures: valid atomic commits, replay, malformed and rollback cases.
 i,j=list(r.members)[:2];g=next(iter(r.equipment));station=next(iter(r.stations))
 prefix=f'/ro {r.domain} '
 for body in [f'hire:{i}:0,hire:{i}:0',f'hire:{i}:0,buy:{g}:0,equip:{j}:{g}',f'hire:{i}:0,',f'hire:{i}:0,,buy:{g}:0',f'hire:{i}:0, buy:{g}:0',f'hire:0{i}:0',f'hire:{i}:00',f'hire:{i}:0\n',','.join([f'hire:{i}:0']*9)]:
  assert r.turn(s,prefix+'1 batch '+body)=={};add(s,prefix+'1 batch '+body)
 b=add(s,prefix+f'1 batch hire:{i}:0,buy:{g}:0,equip:{i}:{g},assign:{i}:{station}')
 assert b['seq']==1;add(b,prefix+f'1 batch hire:{j}:0');add(b,prefix+f'2 batch hire:{j}:0,equip:{j}:{g}')
 b=add(b,prefix+f'2 batch hire:{j}:0,equip:{i}:0,equip:{j}:{g}');assert b['seq']==2
 b=add(b,'/save grouped');add(b,r.save(b,'grouped'))
 last=dict(s,seq=999998);add(last,prefix+f'999999 batch hire:{i}:0,buy:{g}:0')
 for _ in range(250):
  state=rng.choice([s,b,last]);parts=[]
  for __ in range(rng.randint(1,9)):
   op=rng.choice(['hire','buy','repair','wear','assign','equip','damage','heal']+(['xp'] if r.progression else [])+(['evolve'] if r.advanced else [])+(['team'] if r.teamed else []));idx=rng.choice(list(r.equipment if op in ('buy','repair','wear') else r.members));a=0 if op in ('hire','buy','repair') else rng.choice([0,*r.stations]) if op=='assign' else rng.choice([0,*r.equipment]) if op=='equip' else rng.choice([0,*r.slots,99]) if op=='team' else rng.randrange(1,1000)
   parts.append(f'{op}:{idx}:{a}')
  add(state,prefix+str(state['seq']+rng.choice([1,1,2]))+' batch '+','.join(parts))
 for i in r.members:s=add(s,f'/ro {r.domain} {s["seq"]+1} hire {i} 0')
 for i in r.equipment:s=add(s,f'/ro {r.domain} {s["seq"]+1} buy {i} 0')
 for i,j in zip(r.members,r.equipment):
  s=add(s,f'/ro {r.domain} {s["seq"]+1} equip {i} {j}');s=add(s,f'/ro {r.domain} {s["seq"]+1} assign {i} {next(iter(r.stations))}')
 if r.teamed:
  a,b=list(r.members)[:2];x,y=list(r.slots)[:2]
  for i,j in zip(r.members,r.slots):s=add(s,prefix+f'{s["seq"]+1} team {i} {j}')
  add(s,prefix+f'{s["seq"]+1} team {b} {x}');add(s,prefix+f'{s["seq"]+1} batch team:{a}:0,team:{b}:{x},team:{a}:0')
  t=add(s,prefix+f'{s["seq"]+1} batch team:{a}:0,team:{b}:{x},team:{a}:{y}');assert t['seq']==s['seq']+1
  t=add(t,prefix+f'{t["seq"]+1} damage {a} 999');assert r.status(t)['people'][0]['slot']==0
  for bad in [s['people']+'0','00010000001',s['people'][:9]+'00'+s['people'][11:]+'x',s['people'][:11]+s['people'][:11]]:add(dict(s,people=bad),'/save bad')
 if r.progression:
  for i in r.members:s=add(s,f'/ro {r.domain} {s["seq"]+1} xp {i} 999')
  for bad_xp in ['', '99:1000', '01:0', '99:0,99:0']:
   invalid=dict(s,xp=bad_xp);add(invalid,'/save bad');add(invalid,f'/ro {r.domain} {s["seq"]+1} xp {i} 1')
  add(s,f'/ro {r.domain} {s["seq"]+1} xp {i} 1')
  x=r.initial();i,j=list(r.members)[:2];x=add(x,prefix+f'1 batch hire:{i}:0,xp:{i}:50,hire:{j}:0,xp:{j}:10');assert x['seq']==1
  add(x,prefix+f'2 batch xp:{i}:1,xp:99:0');add(x,prefix+f'1 xp {i} 10');add(x,r.save(x,'xp'))
  if r.advanced:
   for i,stages in r.evolutions.items():
    for j in stages:s=add(s,prefix+f'{s["seq"]+1} evolve {i} {j}')
   for bad_xp in ['1:10000','1:0001','1:1','99:9999']:
    invalid=dict(s,xp=bad_xp);add(invalid,'/save bad');add(invalid,prefix+f'{s["seq"]+1} evolve 1 1')
   if r.domain=='workshop':
    a=r.initial();add(a,prefix+'1 batch hire:1:0,xp:1:10,evolve:1:3');a=add(a,prefix+'1 batch hire:1:0,xp:1:10,evolve:1:1');assert a['xp']=='1:101'
    add(a,prefix+'2 evolve 1 2');add(a,prefix+'2 evolve 1 3');a=add(a,prefix+'2 batch xp:1:40,evolve:1:3');assert a['xp']=='1:503';add(a,r.save(a,'stage'))
  if r.domain=='max_roster_12345':
   if r.advanced:s=dict(s,seq=999999,maintenance=500000,funds=r.budget-500000-28);assert r.valid(s)
   else:s=dict(s,seq=999999,maintenance=s['funds'],funds=0);assert r.valid(s)
 original=s.copy();save=r.save(s,'a'+'z'*47);assert len(save)<=600 and r.load(save)=={k:s[k] for k in r.initial()};s=add(s,'/save '+'a'+'z'*47);assert ''.join(s[k] for k in EXPORTS)==save
 s=add(s,'ordinary narrative');s=add(s,save);s=add(s,save+'\n');s=add(s,save[:-1]+'z')
 bad={k:s[k] for k in r.initial()};bad['funds']+=1
 s=add(s,pack(r.profile(),{r.domain:bad},'bad'));add(bad,'/save bad')
 add(s,'/ro '+r.domain+' 01 hire 1 0');add(s,'/ro '+r.domain+' 1 hire 01 0');add(s,'/load\ninvalid')
 for _ in range(10):
  s=original.copy()
  for j in range(100):
   op=rng.choice(['hire','buy','repair','wear','assign','equip','damage','heal']+(['xp'] if r.progression else [])+(['evolve'] if r.advanced else [])+(['team'] if r.teamed else []))
   i=rng.choice(list(r.equipment if op in ('buy','repair','wear') else r.members))
   a=0 if op in ('hire','buy','repair') else rng.choice([0,*r.stations]) if op=='assign' else rng.choice([0,*r.equipment]) if op=='equip' else rng.choice([0,*r.slots,99]) if op=='team' else rng.randrange(0,1000)
   msg=f'/ro {r.domain} {s["seq"]+rng.choice([1,1,1,2])} {op} {i} {a}';s=add(s,rng.choice([msg,msg,msg,msg+'\n','quote '+msg,'/save demo','hello']))
   if j%20==0:s=add(s,r.save(s,'test'))
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp);(p/'engine.lua').write_text(script(r),encoding='ascii');(p/'driver.lua').write_text('local tests='+lua(rows)+'''\nlocal run=assert(loadfile(arg[1]))
for n,t in ipairs(tests) do
 state=t[1];user_message=t[2];local got=run();local want=t[3]
 for k,v in pairs(want) do assert(got[k]==v,n.." missing/wrong "..k.." "..tostring(got[k]).." expected "..tostring(v)) end
 for k,v in pairs(got) do assert(want[k]==v,n.." unexpected "..k) end
end
print(#tests.." cases passed")\n''',encoding='ascii');subprocess.run(['texlua',str(p/'driver.lua'),str(p/'engine.lua')],check=True,timeout=30)
 count+=len(rows);print(r.domain,'maximum filled example bytes:',len(save))
print('Total exact comparisons:',count)
