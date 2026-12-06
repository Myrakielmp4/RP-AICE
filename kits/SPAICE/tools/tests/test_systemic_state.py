import copy, unittest
from test_dynamic_state import plan, action
from systemic_state import simulate, restore

def world():
    p=plan(); r=p['initial']['resources']; r.update(stock=dict(value=8,capacity=100,unit='item'),bag=dict(value=0,capacity=100,unit='item'),fatigue=dict(value=0,capacity=100,unit='point'),reputation=dict(value=4,capacity=10,unit='point'),ore=dict(value=5,capacity=100,unit='fictional_mass'),alloy=dict(value=0,capacity=100,unit='fictional_mass'))
    p['dynamics']['owners'].update(stock='npc',bag='hero',fatigue='hero',reputation='hero',ore='npc',alloy='npc')
    p['systems']=dict(climate={'town':[10,20]},bodies={'hero':dict(place='town',position=[0,0,0],velocity=[1,0,0],acceleration=[0,0,0])},bounds={'town':dict(size=[5,5,5],blocked=[[3,0,0]],gravity=[0,0,0])},needs={'hero':dict(place='town',resource='fatigue',minimum_temp=15,maximum_temp=25,normal_delta=1,stress_delta=3)},markets={'shop':dict(stock='stock',base_price=2,target=10,sensitivity=1,minimum=1,maximum=10)},reactions={'forge':dict(inputs={'ore':2},outputs={'alloy':2})},civic={'gate':dict(resource='reputation',minimum=4,requires=dict(all=[],any=[],none=['ban']))},npcs={'npc': [dict(resource='ore',minimum=0,delta=1)]})
    return p

def run(p,*steps):
    p['actions']['go']=action(*steps);p['events']=[dict(id='e0',action='go',revision=0)];return simulate(p)

class SystemTests(unittest.TestCase):
    def test_tick_climate_and_need(self):
        s=run(world(),dict(op='advance',minutes=2))['snapshot']; self.assertEqual(s['resources']['fatigue']['value'],4);self.assertEqual(s['temperature']['town'],10)
    def test_motion_collision(self):
        s=run(world(),dict(op='advance',minutes=4))['snapshot'];self.assertEqual(s['bodies']['hero']['position'],[2,0,0]);self.assertEqual(s['bodies']['hero']['velocity'],[0,0,0]);self.assertEqual(s['collisions'][0]['minute'],3)
    def test_swept_collision(self):
        p=world();p['systems']['bodies']['hero']['velocity']=[4,0,0];s=run(p,dict(op='advance',minutes=1))['snapshot'];self.assertEqual(s['bodies']['hero']['position'],[2,0,0])
    def test_acceleration(self):
        p=world();p['systems']['bounds']['town']['gravity']=[0,0,-1];p['systems']['bodies']['hero'].update(position=[0,0,3],velocity=[0,0,0]);s=run(p,dict(op='advance',minutes=2))['snapshot'];self.assertEqual(s['bodies']['hero']['position'],[0,0,0])
    def test_dynamic_collision(self):
        p=world();p['systems']['bodies']['npc']=dict(place='town',position=[1,0,0],velocity=[0,0,0],acceleration=[0,0,0]);s=run(p,dict(op='advance',minutes=1))['snapshot'];self.assertEqual(s['bodies']['hero']['position'],[0,0,0])
    def test_trade(self):
        s=run(world(),dict(op='buy',market='shop',buyer_goods='bag',buyer_money='wallet',seller_money='merchant',quantity=2))['snapshot'];r=s['resources'];self.assertEqual([r[k]['value'] for k in ('stock','bag','wallet','merchant')],[6,2,2,8]);self.assertEqual(s['prices']['shop'],6)
    def test_trade_rollback(self):
        r=run(world(),dict(op='buy',market='shop',buyer_goods='bag',buyer_money='wallet',seller_money='merchant',quantity=3));self.assertEqual(r['events'][0]['status'],'blocked');self.assertEqual(r['snapshot']['resources']['stock']['value'],8)
    def test_reaction(self):
        s=run(world(),dict(op='react',id='forge'))['snapshot'];self.assertEqual(s['resources']['ore']['value'],3);self.assertEqual(s['resources']['alloy']['value'],2)
    def test_reaction_reject_mass_mismatch(self):
        p=world();p['systems']['reactions']['forge']['outputs']['alloy']=3;self.assertRaises(ValueError,simulate,p)
    def test_npc_tick(self):
        s=run(world(),dict(op='advance',minutes=2))['snapshot'];self.assertEqual(s['resources']['ore']['value'],7);self.assertEqual(len(s['npc_log']),2)
    def test_npc_cannot_edit_player(self):
        p=world();p['systems']['npcs']['npc'][0]['resource']='wallet';self.assertRaises(ValueError,simulate,p)
    def test_npc_cannot_be_player(self):
        p=world();p['systems']['npcs']['hero']=[dict(resource='wallet',minimum=0,delta=1)];self.assertRaises(ValueError,simulate,p)
    def test_civic_gate(self):
        r=run(world(),dict(op='flag',id='ban'),dict(op='civic',id='gate'));self.assertEqual(r['events'][0]['reason'],'civic_prerequisite');self.assertNotIn('ban',r['snapshot']['flags'])
    def test_rollback_all_systems(self):
        p=world();r=run(p,dict(op='advance',minutes=2),dict(op='resource',id='wallet',delta=-99));self.assertEqual(r['snapshot'],simulate(dict(p,events=[]))['snapshot'])
    def test_restore_and_replay(self):
        p=world();r=run(p,dict(op='advance',minutes=2));self.assertEqual(restore(p,r['checkpoints'][1]),r['snapshot']);p['events'].append(copy.deepcopy(p['events'][0]));self.assertEqual(simulate(p)['snapshot'],r['snapshot'])
    def test_tick_budget(self):
        r=run(world(),dict(op='advance',minutes=513));self.assertEqual(r['events'][0]['reason'],'system_tick_limit');self.assertEqual(r['snapshot']['minute'],0)
    def test_no_mutation(self):
        p=world();q=copy.deepcopy(p);simulate(p);self.assertEqual(p,q)
    def test_no_native_claim(self):
        r=simulate(world());self.assertFalse(r['native_verified']);self.assertFalse(r['auto_commit'])
    def test_bad_ownership_trade(self):
        p=world();p['dynamics']['owners']['bag']='npc';self.assertRaises(ValueError,run,p,dict(op='buy',market='shop',buyer_goods='bag',buyer_money='wallet',seller_money='merchant',quantity=2))
    def test_empty_optional_modules(self):
        p=world();p['systems']={k:{} for k in p['systems']};s=run(p,dict(op='advance',minutes=2))['snapshot'];self.assertEqual(s['resources']['food']['value'],7)
