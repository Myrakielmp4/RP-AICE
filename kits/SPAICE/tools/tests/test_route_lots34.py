import json,unittest
from pathlib import Path
from SPAICE_CORE.catalog_economy import OperatingEconomy
from SPAICE_CORE.portable_dungeon import PortableBreaker
from SPAICE_CORE.chat_runtime import compose,maker_turn
from SPAICE_CORE.route_lots import build_lots,ReferenceBook
ROOT=Path(__file__).resolve().parents[2]
class RouteLotTests(unittest.TestCase):
 def setUp(self):
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];spec['items'][0]['kind']='reward'
  self.m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});self.b=PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy={'1':{'protection':1,'durability':2}})
 def test_lots_are_distinct_roles_with_matching_maker_profile(self):
  r=build_lots(self.m,self.b,'Workshop Guide','Workshop');self.assertTrue(r['ready']);self.assertEqual(set(r['lots']),{'master','breaker'});self.assertEqual(r['maker_profile'],self.m.profile('maker'))
  for role in r['lots'].values():
   self.assertEqual(len(role['playbooks']),2);self.assertEqual(len(role['companion']['starting_scenarios']),1)
   core,ref=role['playbooks'];a={v['id'] for v in core['definition']['variables']};b={v['id'] for v in ref['definition']['variables']};self.assertFalse(a&b);self.assertEqual(len(a),15);self.assertEqual(b,{'catalog_report'} if role['role']=='master' else {'gear_reference'})
   self.assertEqual(set(role['persistent_owner']['fields']),set(self.m.initial('maker') if role['role']=='master' else self.b.initial()));self.assertEqual(role['reference_owner']['persistent_fields'],[])
  self.assertNotEqual(r['lots']['master']['companion']['id'],r['lots']['breaker']['companion']['id'])
 def test_mismatched_origin_rejected(self):
  other=OperatingEconomy(self.m.spec,{'repair_cost':3},{'rates':{}});b=PortableBreaker(other,tactics=True,navigation=True,equipment_policy={'1':{'protection':1,'durability':2}})
  with self.assertRaises(ValueError):build_lots(self.m,b,'Workshop Guide','Workshop')
 def test_read_only_catalog_and_clear(self):
  ref=ReferenceBook(self.m,self.b,'master');r=ref.turn({},'/catalog 1');self.assertIn('1:4',r['catalog_report']);self.assertIn('static',r['catalog_report']);self.assertEqual(ref.turn(r,'/save'),{'catalog_report':''});self.assertEqual(ref.turn({},'/dc 1 buy 1'),{})
 def test_breaker_reference_never_shows_possession(self):
  ref=ReferenceBook(self.m,self.b,'breaker');r=ref.turn({},'/gearinfo 1');self.assertIn('protection=1',r['gear_reference']);self.assertIn('durability=2',r['gear_reference']);self.assertIn('static',r['gear_reference']);self.assertEqual(ref.turn(r,'/load\nanything'),{'gear_reference':''});self.assertEqual(ref.turn({},'/catalog 1'),{})
 def test_pagination_excludes_blocked_catalog(self):
  spec=self.m.spec.copy();spec.update(caps=[160],budgets=[200],default_budget=200,items=[dict(self.m.spec['items'][0],id=9000+i,cost=1,review_required=i==0) for i in range(160)])
  m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});b=PortableBreaker(m,tactics=True,navigation=True,equipment_policy={'9001':{'protection':1,'durability':2}});ref=ReferenceBook(m,b,'master');r=ref.turn({},'/catalog 1')['catalog_report'];self.assertNotIn('9000:',r);self.assertIn('9001:1',r);self.assertLessEqual(len(r),200);self.assertIn('No such page',ref.turn({},'/catalog 1 999')['catalog_report'])
 def test_reference_does_not_change_save_or_profile(self):
  ref=ReferenceBook(self.m,self.b,'master');s=self.m.initial('maker');p=compose(maker_turn(self.m,s,'/save'));r=ref.turn({},'/catalog 1');self.assertEqual(compose(maker_turn(self.m,dict(s,**r),'/save')),p);self.assertEqual(self.b.origin(self.b.step(self.b.initial(),p)),s)
