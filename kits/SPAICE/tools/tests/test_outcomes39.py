import unittest
import test_history38
from SPAICE_CORE.breaker_outcomes import OutcomeBreaker
from SPAICE_CORE.chat_runtime import compose
from SPAICE_CORE.portable_dungeon import native_candidate
from SPAICE_CORE.route_lots import build_lots

class OutcomeTests(unittest.TestCase):
 def setUp(self):
  t=test_history38.HistoryTests();t.setUp();self.m=t.m;self.b=OutcomeBreaker(t.m,t.policy);self.packet=t.packet;self.s=self.b.step(self.b.initial(),self.packet)
 def action(self,s,op):return self.b.step(s,f'/dc {s["seq"]+1} {op}')
 def encounter(self,s,i,op):return self.action(self.action(s,f'enter {i}'),op)
 def test_all_outcomes(self):
  s=self.s
  for i in range(1,11):s=self.encounter(s,i,'claim 1' if i==1 else 'disarm' if i==2 else 'parley' if i==3 else 'avoid')
  self.assertEqual(self.b.outcomes(s),dict([(1,'c'),(2,'d'),(3,'p')]+[(i,'a') for i in range(4,11)]))
  self.assertEqual(self.b.history(s),[(i,'a') for i in range(5,11)])
  self.assertEqual(self.b.turn(s,'/outcome 1')['report'],'id=1; outcome=c')
  self.assertIn('1:c',self.b.turn(s,'/outcomes')['report']);self.assertEqual(self.b.turn(s,'/gear')['report'],'gear=0;1:2')
  self.assertEqual(self.b.load(compose(self.b.turn(s,'/save'))),s)
 def test_invalid_states_and_profile(self):
  s=self.encounter(self.s,1,'claim 1');self.assertFalse(self.b.valid(dict(s,visited='!'+s['visited'][1:])))
  self.assertFalse(self.b.valid(dict(s,gear='00~')))
  self.assertFalse(self.b.valid(dict(s,visited='0'*len(s['visited']))))
  self.assertEqual(self.b.step(self.b.initial(),self.b.inner.save(self.b.inner.initial(),'slot')),self.b.initial())
 def test_no_mutation(self):
  for msg in ['/outcomes','/outcome 1','I cleared it','/dc 1 avoid']:self.assertEqual(self.b.step(self.s,msg),self.s)
 def test_candidate(self):
  p=native_candidate(self.b);self.assertTrue(p['ready'],p);self.assertEqual(len(p['payload']['definition']['variables']),15);self.assertTrue(build_lots(self.m,self.b,'Guide','Workshop')['ready'])
 def test_maximum_row(self):
  import json
  from pathlib import Path
  from SPAICE_CORE.room_layout import LayoutEconomy
  from SPAICE_CORE.chat_save import pack
  spec=json.loads((Path(__file__).resolve().parents[2]/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];e=spec['items'][0];ids=list(range(9000,9160));spec.update(sectors=['S'+str(i) for i in range(1,10)],caps=[160]*9,budgets=[99999],default_budget=99999,items=[dict(e,id=i,sector=1 if i<9020 else 2+(i-9020)%8,cost=1,kind='staff' if i>=9148 else 'reward',requires=[],groups=[],major=False,danger=0) for i in ids])
  m=LayoutEconomy(spec,{'repair_cost':1},{'rates':{'9000':{'income':1,'upkeep':1}}},{'rooms':{str(i):1 for i in ids}});s=m.initial('maker');s.update(active='f'*40,reserve='0'*40,damage='0'*40,cycles=999999,income=999999,upkeep_spent=999999,maintenance_spent=99839,raid_rng=2147483646,seq=999999,layout='2'*9)
  b=OutcomeBreaker(m,{str(i):{'protection':1,'durability':9} for i in ids[:8]});p=m.save('maker',s,'abcdefghijkl');t=b.step(b.initial(),p);self.assertEqual(b.origin(t),s)
  records={i:('c' if i in ids[:8] else 'r') for i in ids};inner=b.decode(t);inner.update(visited=b.base.mask(set(ids)),seq=999998,rng=2147483646,ring=10,event=0,loot=99999,gear='9000;'+','.join(f'{i}:9' for i in ids[:8])+'~'+','.join(f'{i}:r' for i in ids[-6:]))
  t=b.encode(inner,records);self.assertTrue(b.valid(t));save=b.save(t,'abcdefghijkl');self.assertLessEqual(len(save.splitlines()[-1]),400);self.assertEqual(b.load(save),t);self.assertEqual(len(b.outcomes(t)),160);self.assertIn('9159:r',b.turn(t,'/outcomes 8')['report']);self.assertLessEqual(len(b.turn(t,'/outcomes 8')['report']),200)
 def test_terminal(self):
  import copy
  from SPAICE_CORE.catalog_economy import OperatingEconomy
  spec=copy.deepcopy(self.m.spec);spec['items'][1]['danger']=5;m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});b=OutcomeBreaker(m,{'1':{'protection':1,'durability':2}});s=m.step('maker',m.initial('maker'),'/dc 1 batch buy:1,buy:2');t=b.step(b.initial(),m.save('maker',s,'slot'));u=b.step(b.step(t,'/dc 1 enter 2'),'/dc 2 resolve');self.assertEqual(u['integrity'],0);self.assertEqual(b.outcomes(u),{2:'f'});self.assertEqual(b.load(b.save(u,'slot')),u);self.assertFalse(b.valid(dict(u,visited=b.encode_outcomes({2:'r'}))))
 def test_odd_padding(self):
  import copy
  from SPAICE_CORE.catalog_economy import OperatingEconomy
  spec=copy.deepcopy(self.m.spec);spec['items']=spec['items'][:9];m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});b=OutcomeBreaker(m,{'1':{'protection':1,'durability':2}});self.assertFalse(b.valid(dict(b.initial(),visited='00008')))
