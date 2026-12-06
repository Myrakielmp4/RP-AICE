import json, unittest
from pathlib import Path
from SPAICE_CORE.staffing import StaffedEconomy
from SPAICE_CORE.portable_dungeon import PortableBreaker,native_candidate
from SPAICE_CORE.chat_runtime import maker_turn,compose
from SPAICE_CORE.catalog_lua import native_candidate as maker_candidate
ROOT=Path(__file__).resolve().parents[2]
class StaffingTests(unittest.TestCase):
 def setUp(self):
  self.spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];self.spec['items'][0]['kind']='reward'
  self.layout={'rooms':{'1':1,'2':2,'3':3,'4':3}}
  self.m=StaffedEconomy(self.spec,{'repair_cost':2},{'rates':{}},self.layout,{'staff_ids':[2,3]})
  self.b=PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy={'1':{'protection':1,'durability':2}})
 def step(self,s,cmd):return self.m.step('maker',s,f'/dc {s["seq"]+1} {cmd}')
 def build(self):
  s=self.step(self.m.initial('maker'),'layout 1 1');return self.step(s,'batch buy:1,buy:2,buy:3')
 def test_assignment_and_budget(self):
  s=self.build();t=self.step(s,'assign 2 1');self.assertEqual(t['staffing'],'10');self.assertEqual(self.m.totals(t),self.m.totals(s));self.assertEqual(self.m.room_for(t,2),1)
 def test_access_and_origin(self):
  s=self.step(self.build(),'assign 2 1');t=self.b.step(self.b.initial(),compose(maker_turn(self.m,s,'/save')));self.assertEqual(self.b.origin(t),s);self.assertEqual(self.b.routes(t),[1,2]);self.assertEqual(self.b.load(self.b.save(t,'slot')),t)
 def test_reserve_requires_release(self):
  s=self.step(self.build(),'assign 3 2');self.assertEqual(self.step(s,'store 3'),s);self.assertEqual(self.step(s,'batch store:3,store:2'),s);t=self.step(s,'assign 3 0');t=self.step(t,'store 3');self.assertNotEqual(t,s);self.assertIn(3,self.m.unmask(t['reserve']))
 def test_reject_invalid_assignment(self):
  s=self.m.initial('maker');self.assertEqual(self.step(s,'assign 2 1'),s);s=self.build()
  for cmd in ['assign 1 2','assign 2 4','assign 02 1','assign 2 0','assign 2 01']:self.assertEqual(self.step(s,cmd),s)
  self.assertFalse(self.m.valid('maker',dict(s,staffing='40')))
 def test_profile_bound_and_slots(self):
  s=self.build();other=StaffedEconomy(self.spec,{'repair_cost':2},{'rates':{}},self.layout,{'staff_ids':[3]})
  with self.assertRaises(ValueError):other.load('maker',self.m.save('maker',s,'slot'))
  for r in [maker_candidate(self.m,'maker',chat_only=True),native_candidate(self.b)]:self.assertTrue(r['ready'],r.get('errors'));self.assertEqual(len(r['payload']['definition']['variables']),15)
 def test_reports(self):
  s=self.step(self.build(),'assign 2 3');self.assertIn('2:3',maker_turn(self.m,s,'/staff')['report']);self.assertIn('room=3',maker_turn(self.m,s,'/inspect 2')['report'])
 def test_policy_rejects_duplicates(self):
  for ids in [[2,2],[99],[],[True]]:
   with self.assertRaises(ValueError):StaffedEconomy(self.spec,{'repair_cost':2},{'rates':{}},self.layout,{'staff_ids':ids})
