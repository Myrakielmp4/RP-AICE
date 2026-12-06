import json,unittest
from pathlib import Path
from SPAICE_CORE.catalog_economy import OperatingEconomy
from SPAICE_CORE.portable_dungeon import PortableBreaker,native_candidate
from SPAICE_CORE.breaker_history import RememberedBreaker
from SPAICE_CORE.chat_runtime import compose
from SPAICE_CORE.chat_save import pack
from SPAICE_CORE.route_lots import build_lots
ROOT=Path(__file__).resolve().parents[2]
class HistoryTests(unittest.TestCase):
 def setUp(self):
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];e=spec['items'][0]
  spec.update(caps=[10],budgets=[100],default_budget=100,items=[dict(e,id=i,name=f'Option {i}',cost=1,kind=('reward' if i==1 else 'trap' if i==2 else 'staff' if i==3 else 'encounter'),danger=0,worth=1,requires=[],groups=[],major=False) for i in range(1,11)])
  self.m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});self.policy={'1':{'protection':1,'durability':2}};self.b=RememberedBreaker(self.m,equipment_policy=self.policy)
  self.master=self.m.step('maker',self.m.initial('maker'),'/dc 1 batch '+','.join(f'buy:{i}' for i in range(1,11)));self.packet=self.m.save('maker',self.master,'slot');self.s=self.b.step(self.b.initial(),self.packet)
 def action(self,s,op):return self.b.step(s,f'/dc {s["seq"]+1} {op}')
 def encounter(self,s,i,op):return self.action(self.action(s,f'enter {i}'),op)
 def test_record_actual_outcomes(self):
  s=self.s
  for i,op in [(1,'claim 1'),(2,'disarm'),(3,'parley'),(4,'avoid'),(5,'resolve')]:s=self.encounter(s,i,op)
  self.assertEqual(self.b.history(s),[(1,'c'),(2,'d'),(3,'p'),(4,'a'),(5,'r')]);self.assertEqual(self.b.origin(s),self.master)
  self.assertIn('1:c',self.b.turn(s,'/memory')['report']);self.assertEqual(self.b.turn(s,'/gear')['report'],'gear=0;1:2')
 def test_bounded_history(self):
  s=self.s
  for i in range(1,11):s=self.encounter(s,i,'avoid')
  self.assertEqual(self.b.history(s),[(i,'a') for i in range(5,11)])
 def test_no_inferred_state(self):
  s=self.action(self.s,'enter 2')
  for msg in ['I disarmed it','/memory','/scout','/dc 1 disarm','/dc 2 parley','/dc 2 claim 1']:self.assertEqual(self.b.step(s,msg),s)
  self.assertEqual(self.b.history(s),[])
 def test_copy_restore(self):
  s=self.encounter(self.s,1,'claim 1');s=self.action(s,'equip 1');p=compose(self.b.turn(s,'/save'));self.assertEqual(self.b.step(self.b.initial(),'```text\n'+p.replace('\n','\r\n')+'\n```'),s);self.assertEqual(self.b.load(p),s)
 def test_profile_and_legacy_rejection(self):
  old=PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy=self.policy);self.assertNotEqual(old.profile(),self.b.profile());p=old.save(old.step(old.initial(),self.packet),'slot');self.assertEqual(self.b.step(self.b.initial(),p),self.b.initial())
 def test_forged_records(self):
  s=self.encounter(self.s,1,'claim 1')
  for bad in ['0;1:2~2:r','0;1:2~1:c,1:c','0;1:2~1:d','0;1:2~01:c','0;1:2~1:x','0;1:2~','0;1:2']:
   t=dict(s,gear=bad);self.assertFalse(self.b.valid(t));self.assertEqual(self.b.step(self.b.initial(),pack(self.b.profile(),{'breaker':t},'slot')),self.b.initial())
 def test_native_budget(self):
  r=native_candidate(self.b);self.assertTrue(r['ready'],r);self.assertEqual(len(r['payload']['definition']['variables']),15);self.assertTrue(build_lots(self.m,self.b,'Guide','Workshop')['ready'])
 def test_terminal_outcome(self):
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];e=spec['items'][0];spec.update(caps=[2],items=[dict(e,id=1,kind='reward',requires=[],groups=[],major=False,danger=5),dict(e,id=2,kind='trap',requires=[],groups=[],major=False,danger=5)])
  m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});b=RememberedBreaker(m,self.policy);s=m.step('maker',m.initial('maker'),'/dc 1 batch buy:1,buy:2');t=b.step(b.initial(),m.save('maker',s,'slot'))
  for i,op in [(1,'claim 1'),(2,'resolve')]:
   u=b.step(b.step(t,f'/dc 1 enter {i}'),f'/dc 2 {op}');self.assertEqual(u['integrity'],0);self.assertEqual(b.history(u),[(i,'f')]);self.assertEqual(b.load(b.save(u,'slot')),u)
   self.assertFalse(b.valid(dict(u,gear='0;~'+str(i)+':r')))
  self.assertFalse(b.valid(dict(t,integrity=0)))
 def test_maximum_save_row(self):
  from SPAICE_CORE.room_layout import LayoutEconomy
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];e=spec['items'][0];ids=list(range(9000,9160));spec.update(sectors=['S'+str(i) for i in range(1,10)],caps=[160]*9,budgets=[99999],default_budget=99999,items=[dict(e,id=i,sector=1 if i<9020 else 2+(i-9020)%8,cost=1,kind='staff' if i>=9148 else 'reward',requires=[],groups=[],major=False,danger=0) for i in ids])
  m=LayoutEconomy(spec,{'repair_cost':1},{'rates':{'9000':{'income':1,'upkeep':1}}},{'rooms':{str(i):1 for i in ids}});s=m.initial('maker');s.update(active='f'*40,reserve='0'*40,damage='0'*40,cycles=999999,income=999999,upkeep_spent=999999,maintenance_spent=99839,raid_rng=2147483646,seq=999999,layout='2'*9)
  p=m.save('maker',s,'abcdefghijkl');b=RememberedBreaker(m,{str(i):{'protection':1,'durability':9} for i in ids[:8]});t=b.step(b.initial(),p);self.assertEqual(b.origin(t),s)
  t.update(visited=b.base.mask(set(ids[:20])),seq=999998,rng=2147483646,ring=2,event=9020,loot=99999,gear='9000;'+','.join(f'{i}:9' for i in ids[:8])+'~'+','.join(f'{i}:r' for i in ids[14:20]))
  self.assertTrue(b.valid(t));save=b.save(t,'abcdefghijkl');self.assertLessEqual(len(save.splitlines()[-1]),400);self.assertEqual(b.load(save),t)
