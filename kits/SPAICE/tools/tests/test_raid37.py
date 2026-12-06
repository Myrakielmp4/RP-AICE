import json,unittest
from pathlib import Path
from SPAICE_CORE.raid_simulation import RaidEconomy
from SPAICE_CORE.chat_runtime import maker_turn,compose
from SPAICE_CORE.portable_dungeon import PortableBreaker
from SPAICE_CORE.route_lots import build_lots
ROOT=Path(__file__).resolve().parents[2]
class RaidTests(unittest.TestCase):
 def setUp(self):
  d=json.loads((ROOT/'templates/catalogs/layout-workshop.request.json').read_text());d['catalog']['items'][0]['kind']='reward';self.args=(d['catalog'],d['operations_policy'],d['economy_policy'],d['layout_policy'],{'staff_ids':[2]});self.m=RaidEconomy(*self.args,{'rounds':6,'staff_bonus':15});self.b=PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy={'1':{'protection':1,'durability':2}})
 def step(self,s,cmd):return self.m.step('maker',s,f'/dc {s["seq"]+1} {cmd}')
 def built(self):return self.step(self.m.initial('maker'),'batch buy:1,buy:2,buy:3')
 def test_determinism_and_atomicity(self):
  s=self.built();t=self.step(s,'raid 1 3');self.assertNotEqual(s,t);self.assertEqual(t,self.step(s,'raid 1 3'));self.assertEqual(t['seq'],s['seq']+1);self.assertNotEqual(t['raid_rng'],s['raid_rng']);self.assertEqual(t['budget'],s['budget']);self.assertNotIn(2,self.m.unmask(t['damage']))
 def test_no_targets(self):
  s=self.m.initial('maker');self.assertEqual(s,self.step(s,'raid 1 3'))
 def test_invalid(self):
  s=self.built()
  for cmd in ['raid 2 3','raid 1 0','raid 01 1','raid 1 4','raid 1 03','raid 1 3 extra']:self.assertEqual(s,self.step(s,cmd))
  self.assertEqual(s,self.m.step('maker',s,'/dc 1 raid 1 3'))
 def test_save_transfer(self):
  s=self.step(self.built(),'raid 1 3');p=compose(maker_turn(self.m,s,'/save'));self.assertEqual(self.m.load('maker',p),s);t=self.b.step(self.b.initial(),p);self.assertEqual(self.b.origin(t),s);self.assertEqual(self.b.load(self.b.save(t,'slot')),t)
 def test_policy_binding(self):
  s=self.built();m=RaidEconomy(*self.args,{'rounds':3,'staff_bonus':15});self.assertNotEqual(m.hash,self.m.hash)
  with self.assertRaises(ValueError):m.load('maker',self.m.save('maker',s,'slot'))
 def test_bad_policy(self):
  for p in [{'rounds':0,'staff_bonus':15},{'rounds':7,'staff_bonus':15},{'rounds':3,'staff_bonus':True},{'rounds':3,'staff_bonus':31}]:
   with self.assertRaises(ValueError):RaidEconomy(*self.args,p)
 def test_report(self):
  s=self.built();p=maker_turn(self.m,s,'/dc 2 raid 1 3');self.assertIn('raid damaged=',p['report']);self.assertLessEqual(len(p['report']),200)
 def test_staff_protection_and_dependency_closure(self):
  s=self.built();protected=self.step(s,'assign 2 1');remote=self.step(s,'assign 2 2');a=self.step(protected,'raid 1 2');b=self.step(remote,'raid 1 2')
  self.assertEqual(self.m.unmask(a['damage']),set());self.assertEqual(self.m.unmask(b['damage']),{1});self.assertEqual(self.m.operational(b),set());self.assertEqual(self.m.operational(a),{1,2,3})
  self.assertIn('unavailable=3',self.m.raid_report(remote,b));self.assertEqual(self.step(b,'raid 0 3'),b)
  repaired=self.step(b,'repair 1');self.assertEqual(self.m.operational(repaired),{1,2,3});self.assertEqual(self.m.totals(repaired)['remaining'],self.m.totals(b)['remaining']-2)
 def test_reserve_never_targeted(self):
  s=self.step(self.m.initial('maker'),'reserve 1');self.assertEqual(self.step(s,'raid 0 3'),s)
 def test_lots(self):
  r=build_lots(self.m,self.b,'Guide','Workshop');self.assertEqual(len(r['lots']['master']['playbooks'][0]['definition']['variables']),15);self.assertFalse(r['final_game_ready'])
