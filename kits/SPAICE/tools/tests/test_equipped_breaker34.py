import copy,json,unittest
from pathlib import Path
from SPAICE_CORE.catalog_engine import Catalog
from SPAICE_CORE.catalog_economy import OperatingEconomy
from SPAICE_CORE.portable_dungeon import PortableBreaker,native_candidate
from SPAICE_CORE.chat_runtime import compose
from SPAICE_CORE.chat_save import pack
ROOT=Path(__file__).resolve().parents[2]

class EquippedBreakerTests(unittest.TestCase):
 def setUp(self):
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog']
  spec['caps']=[5];spec['budgets']=[100];spec['default_budget']=100
  spec['items']=[dict(spec['items'][0],id=i,name='Option '+str(i),cost=1,kind='reward' if i<3 else 'trap',danger=0 if i<3 else 3,worth=1) for i in range(1,6)]
  self.m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}})
  self.policy={'1':{'protection':2,'durability':2},'2':{'protection':1,'durability':1}}
  self.b=PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy=self.policy)
  self.build=self.m.step('maker',self.m.initial('maker'),'/dc 1 batch buy:1,buy:2,buy:3,buy:4,buy:5');self.packet=self.m.save('maker',self.build,'slot');self.s=self.b.step(self.b.initial(),self.packet)
 def act(self,s,cmd):return self.b.step(s,f'/dc {s["seq"]+1} '+cmd)
 def take(self,s,i):return self.act(self.act(s,f'enter {i}'),f'claim {i}')
 def test_policy_requires_reward_and_bounded_integer(self):
  for p in [{'3':{'protection':1,'durability':1}},{'1':{'protection':True,'durability':1}},{'1':{'protection':1,'durability':10}},{'01':{'protection':1,'durability':1}}]:
   with self.assertRaises(ValueError):PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy=p)
 def test_claim_explicit_and_equip(self):
  s=self.take(self.s,1);self.assertEqual(s['gear'],'0;1:2');self.assertEqual(s['loot'],1);self.assertEqual(self.act(s,'equip 1')['gear'],'1;1:2');self.assertEqual(self.b.origin(s),self.build)
 def test_avoid_and_resolve_do_not_claim(self):
  for cmd in ['avoid','resolve']:
   s=self.act(self.act(self.s,'enter 1'),cmd);self.assertEqual(s['gear'],'0;');self.assertEqual(self.act(s,'claim 1'),s)
 def test_protection_and_wear(self):
  s=self.act(self.take(self.s,1),'equip 1');s=self.act(self.act(s,'enter 3'),'resolve');self.assertEqual((s['integrity'],s['gear']),(4,'1;1:1'));s=self.act(self.act(s,'enter 4'),'resolve');self.assertEqual((s['integrity'],s['gear']),(3,'0;1:0'));self.assertEqual(self.act(s,'equip 1'),s)
 def test_protection_prevents_incapacitation_and_awards_loot(self):
  s=self.act(self.take(self.s,1),'equip 1');s=dict(s,integrity=2);s=self.act(self.act(s,'enter 3'),'resolve');self.assertEqual((s['integrity'],s['loot']),(1,2))
 def test_no_equip_or_drop_pending(self):
  s=self.act(self.take(self.s,1),'enter 3');self.assertEqual(self.act(s,'equip 1'),s);self.assertEqual(self.act(s,'drop 1'),s)
 def test_drop_and_unequip(self):
  s=self.act(self.take(self.s,1),'equip 1');s=self.act(s,'unequip');self.assertEqual(s['gear'],'0;1:2');s=self.act(s,'drop 1');self.assertEqual(s['gear'],'0;');self.assertEqual(self.act(s,'equip 1'),s)
 def test_save_and_restore_no_maker_mutation(self):
  s=self.act(self.take(self.s,1),'equip 1');s=self.act(self.act(s,'enter 3'),'resolve');p=compose(self.b.turn(s,'/save'));self.assertEqual(self.b.step(self.b.initial(),p),s);self.assertEqual(self.m.load('maker',self.packet),self.build);self.assertEqual(self.b.step(s,self.packet),s)
 def test_invalid_gear_even_with_valid_checksum(self):
  for v in ('1;1:2','0;1:3','0;2:1,1:2','0;1:2,1:2','0;3:1','1;1:0'):
   bad=dict(self.s,gear=v);self.assertFalse(self.b.valid(bad));p=pack(self.b.profile(),{'breaker':bad},'slot');self.assertEqual(self.b.step(self.b.initial(),p),self.b.initial())
 def test_bound_policy_legacy_profile_and_budget(self):
  legacy=PortableBreaker(self.m,tactics=True,navigation=True);self.assertEqual(len(native_candidate(legacy)['payload']['definition']['variables']),14);self.assertNotEqual(self.b.profile(),legacy.profile());r=native_candidate(self.b);self.assertTrue(r['ready'],r);self.assertEqual(len(r['payload']['definition']['variables']),15)
 def test_report_read_only_and_stale(self):
  s=self.act(self.take(self.s,1),'equip 1');r=self.b.turn(s,'/gear');self.assertIn('1:2',r['report']);self.assertEqual(set(r),{'report'});self.assertEqual(self.b.turn(dict(s,report=r['report']),'ordinary narration'),{'report':''})
 def test_claim_only_matching_pending(self):
  s=self.act(self.s,'enter 1');self.assertEqual(self.act(s,'claim 2'),s);self.assertEqual(self.act(self.act(self.s,'enter 3'),'claim 3'),self.act(self.s,'enter 3'))
 def test_maximum_eight_four_digit_ids_fit_save(self):
  spec=copy.deepcopy(self.m.spec);spec.update(caps=[160],budgets=[99999],default_budget=99999,items=[dict(spec['items'][0],id=9000+i,cost=1,kind='reward') for i in range(160)])
  m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}});b=PortableBreaker(m,tactics=True,navigation=True,equipment_policy={str(i):{'protection':5,'durability':9} for i in range(9000,9009)})
  origin=dict(m.initial('maker'),active=m.mask(m.ids),seq=999999,cycles=999999,raid_rng=2147483646)
  s=b.step(b.initial(),m.save('maker',origin,'abcdefghijkl'));v=set(range(9000,9008));s=dict(s,seq=999999,loot=99999,rng=2147483646,visited=m.mask(v),gear='9000;'+','.join(f'{i}:9' for i in sorted(v)))
  self.assertEqual(len(s['gear']),60);self.assertTrue(b.valid(s));p=b.save(s,'abcdefghijkl');self.assertEqual(b.load(p),s);self.assertTrue(all(len(x)<=200 for x in b.turn(s,'/save abcdefghijkl').values()))
  self.assertFalse(b.valid(dict(s,visited=m.mask(v|{9008}),gear=s['gear']+',9008:9')))
 def test_status_separates_gear_from_original_build(self):
  s=self.act(self.take(self.s,1),'equip 1');r=self.b.status(s)
  self.assertEqual(r['equipment'],{'equipped':1,'items':[{'id':1,'durability':2,'max_durability':2,'protection':2}]});self.assertEqual(r['maker_state'],self.build)
 def test_blocked_equipment_policy_cannot_be_compiled(self):
  spec=copy.deepcopy(self.m.spec);spec['items'][0]['review_required']=True;m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{}})
  with self.assertRaises(ValueError):PortableBreaker(m,tactics=True,navigation=True,equipment_policy=self.policy)
