import json,unittest
from pathlib import Path
from SPAICE_CORE.room_layout import LayoutEconomy
from SPAICE_CORE.portable_dungeon import PortableBreaker,native_candidate
from SPAICE_CORE.chat_runtime import maker_turn,compose
from SPAICE_CORE.catalog_lua import native_candidate as maker_candidate
ROOT=Path(__file__).resolve().parents[2]

class LayoutTests(unittest.TestCase):
 def setUp(self):
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];spec['items'][0]['kind']='reward'
  self.policy={'rooms':{'1':1,'2':2,'3':3,'4':3}}
  self.m=LayoutEconomy(spec,{'repair_cost':2},{'rates':{}},self.policy)
  self.b=PortableBreaker(self.m,tactics=True,navigation=True,equipment_policy={'1':{'protection':1,'durability':2}})
 def build(self,mode=1):
  s=self.m.step('maker',self.m.initial('maker'),f'/dc 1 layout 1 {mode}') if mode else self.m.initial('maker')
  s=self.m.step('maker',s,f'/dc {s["seq"]+1} batch buy:1,buy:2,buy:3');return s
 def start(self,mode=1):return self.b.step(self.b.initial(),compose(maker_turn(self.m,self.build(mode),'/save')))
 def action(self,s,cmd):return self.b.step(s,f'/dc {s["seq"]+1} {cmd}')
 def test_layout_persisted(self):
  s=self.build();self.assertEqual(s['layout'],'1');self.assertEqual(self.m.load('maker',compose(maker_turn(self.m,s,'/save'))),s);self.assertEqual(self.b.origin(self.start()),s)
 def test_invalid_layout(self):
  s=self.m.initial('maker')
  for msg in ('/dc 1 layout 1 3','/dc 1 layout 2 1','/dc 2 layout 1 1','/dc 1 layout 1 01','/dc 1 layout 1 0'):self.assertEqual(self.m.step('maker',s,msg),s)
  self.assertFalse(self.m.valid('maker',dict(s,layout='3')))
 def test_modes(self):
  for mode,expected in ((0,[1,2,3]),(1,[1]),(2,[1])):self.assertEqual(self.b.routes(self.start(mode)),expected)
 def test_linear_route_and_reload(self):
  s=self.start();self.assertEqual(self.action(s,'enter 3'),s);s=self.action(s,'explore');self.assertEqual(s['event'],1);s=self.action(s,'avoid');self.assertEqual(self.b.routes(s),[2]);self.assertEqual(self.action(s,'enter 3'),s);s=self.action(s,'enter 2');s=self.action(s,'resolve');self.assertEqual(self.b.routes(s),[3]);self.assertEqual(self.b.load(self.b.save(s,'slot')),s)
 def test_fork(self):
  s=self.action(self.action(self.start(2),'enter 1'),'avoid');self.assertEqual(self.b.routes(s),[2,3])
 def test_empty_room_pass_through(self):
  s=self.build();s=self.m.step('maker',s,'/dc 3 batch store:3,store:2,store:1');self.assertEqual(s['seq'],3);t=self.b.step(self.b.initial(),self.m.save('maker',s,'slot'));self.assertEqual(self.b.routes(t),[]);self.assertEqual(self.action(t,'next')['ring'],2)
 def test_forged_route_state_rejected(self):
  s=self.start();self.assertFalse(self.b.valid(dict(s,visited=self.b.base.mask({3}))));self.assertFalse(self.b.valid(dict(s,event=3)))
 def test_native_limits(self):
  for r in (maker_candidate(self.m,'maker',chat_only=True),native_candidate(self.b)):
   self.assertTrue(r['ready'],r.get('errors'));self.assertEqual(len(r['payload']['definition']['variables']),15)
 def test_map_policy_bound_to_save(self):
  other=LayoutEconomy(self.m.original_spec,{'repair_cost':2},{'rates':{}},{'rooms':{'1':2,'2':1,'3':3,'4':3}});self.assertNotEqual(other.hash,self.m.hash)
  with self.assertRaises(ValueError):other.load('maker',self.m.save('maker',self.build(),'slot'))
 def test_missing_mapping_rejected(self):
  with self.assertRaises(ValueError):LayoutEconomy(self.m.original_spec,{'repair_cost':2},{'rates':{}},{'rooms':{'1':1}})
 def test_room_reference_and_lots(self):
  from SPAICE_CORE.route_lots import build_lots,ReferenceBook
  for role,field in [('master','catalog_report'),('breaker','gear_reference')]:
   r=ReferenceBook(self.m,self.b,role);self.assertEqual(r.turn({},'/roominfo 2'),{field:'static room; id=2; sector=1; room=2; installed state unknown'});self.assertEqual(r.turn({field:'old'},'/save'),{field:''})
  result=build_lots(self.m,self.b,'Guide','Workshop')
  self.assertIn('/dc N layout',result['lots']['master']['companion']['advanced_prompt']);self.assertIn('/layout',result['lots']['breaker']['companion']['advanced_prompt'])
  self.assertEqual(len(result['lots']['master']['playbooks'][0]['definition']['variables']),15)
 def test_layout_query(self):
  s=self.build();self.assertIn('layout=1',maker_turn(self.m,s,'/layout')['report']);self.assertIn('room=2',maker_turn(self.m,s,'/inspect 2')['report']);self.assertIn('layout=1',self.b.turn(self.start(),'/layout')['report'])
 def test_maximum_save_row(self):
  from SPAICE_CORE.chat_save import pack
  # Boundary arithmetic without needing a gameplay path to every numeric maximum.
  spec=self.m.original_spec.copy();spec.update(sectors=['S'+str(i) for i in range(1,10)],caps=[160]*9,budgets=[99999],default_budget=99999,items=[dict(self.m.original_spec['items'][0],id=i,sector=(i-1)%9+1,cost=1,requires=[],groups=[],major=False) for i in range(1,161)])
  m=LayoutEconomy(spec,{'repair_cost':1},{'rates':{'1':{'income':1,'upkeep':1}}},{'rooms':{str(i):i%3+1 for i in range(1,161)}});s=m.initial('maker');s.update(active='f'*40,reserve='0'*40,damage='0'*40,cycles=999999,income=999999,upkeep_spent=999999,maintenance_spent=99839,raid_rng=2147483646,seq=999999,layout='2'*9)
  packet=m.save('maker',s,'abcdefghijkl');self.assertLessEqual(len(packet.splitlines()[-1]),200);self.assertEqual(m.load('maker',packet),s)
  b=PortableBreaker(m,tactics=True,navigation=True,equipment_policy={'1':{'protection':1,'durability':2}});self.assertLessEqual(len(b.origin_header),200);t=b.step(b.initial(),packet);self.assertEqual(b.origin(t),s);self.assertEqual(b.load(b.save(t,'abcdefghijkl')),t)
 def test_refuse_lossy_native_mode(self):
  with self.assertRaises(ValueError):maker_candidate(self.m,'maker',chat_only=False)
