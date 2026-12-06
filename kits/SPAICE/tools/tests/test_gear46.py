import unittest,copy
import test_history38
from SPAICE_CORE.breaker_outcomes import OutcomeBreaker
from SPAICE_CORE.chat_runtime import compose
from SPAICE_CORE.catalog_economy import OperatingEconomy
from SPAICE_CORE.route_lots import ReferenceBook

class Gear46Tests(unittest.TestCase):
 def setUp(self):
  t=test_history38.HistoryTests();t.setUp();spec=copy.deepcopy(t.m.spec);spec['items'][1]['danger']=1;spec['items'][3]['danger']=1
  self.m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}})
  self.policy={'1':{'protection':1,'durability':2,'repair_supply':1}}
  self.b=OutcomeBreaker(self.m,self.policy,notebook=True)
  self.master=self.m.step('maker',self.m.initial('maker'),'/dc 1 batch buy:1,buy:2,buy:4');self.packet=self.m.save('maker',self.master,'slot')
  self.s=self.b.step(self.b.initial(),self.packet)
 def act(self,s,op):return self.b.step(s,f'/dc {s["seq"]+1} {op}')
 def damaged(self):
  s=self.s
  for op in ['enter 1','claim 1','equip 1','enter 2','resolve','enter 4','resolve']:s=self.act(s,op)
  return s
 def test_service_broken(self):
  s=self.damaged();self.assertIn('1:0',self.b.turn(s,'/gear')['report']);t=self.act(s,'service 1')
  self.assertEqual(t['supplies'],s['supplies']-1);self.assertIn('0;1:1',self.b.turn(t,'/gear')['report']);self.assertEqual(self.b.outcomes(s),self.b.outcomes(t));self.assertEqual(self.b.load(compose(self.b.turn(t,'/save'))),t);self.assertEqual(self.b.origin(t),self.master)
 def test_reject_and_legacy(self):
  s=self.damaged();self.assertEqual(self.act(dict(s,supplies=0),'service 1'),dict(s,supplies=0));self.assertEqual(self.act(s,'service 2'),s)
  full=self.act(self.act(s,'service 1'),'service 1');self.assertEqual(self.act(full,'service 1'),full)
  old=OutcomeBreaker(self.m,{'1':{'protection':1,'durability':2}},notebook=True);self.assertNotEqual(old.profile(),self.b.profile());self.assertEqual(old.step(old.initial(),self.b.save(s,'slot')),old.initial())
 def test_pending(self):
  s=self.s
  for op in ['enter 1','claim 1','equip 1','enter 2','resolve','enter 4']:s=self.act(s,op)
  self.assertEqual(self.act(s,'service 1'),s)
 def test_reference(self):
  r=ReferenceBook(self.m,self.b,'breaker');self.assertIn('service supplies=1',r.turn({},'/gearinfo 1')[r.field])
