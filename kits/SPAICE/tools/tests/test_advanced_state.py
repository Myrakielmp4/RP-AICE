import copy, unittest
from advanced_state import simulate, restore, route

def action(**kwargs): return dict(steps=[], requires={'all':[], 'any':[], 'none':[]}, cooldown=0, **kwargs)
def plan():
    return dict(scope=dict(world='w',branch='b',actor='a',epoch='e'), initial=dict(minute=0,resources={'gold':{'value':10,'capacity':20,'unit':'coin'}},flags=[],quests=[],effects=[],deadlines={},cooldowns={},location='town',seed=42), quests={'key':[], 'gate':['key']}, places=['town','gate','road'], links=[dict(source='town',target='gate',minutes=1,requires={'all':['pass'],'any':[],'none':[]}),dict(source='town',target='road',minutes=2,requires={'all':[],'any':[],'none':[]}),dict(source='road',target='gate',minutes=3,requires={'all':[],'any':[],'none':[]})], effects={'ward':dict(max_stacks=2,excludes=['curse']), 'curse':dict(max_stacks=1,excludes=[])}, actions={}, events=[])
def run(p,*names):
    p['events']=[dict(id='e'+str(i),action=n,revision=i) for i,n in enumerate(names)];return simulate(p)
class AdvancedTests(unittest.TestCase):
    def test_deadlines_and_expiry(self):
        p=plan();p['actions']={'start':action(),'wait':action()};p['actions']['start']['steps']=[dict(op='deadline',id='one',duration=2),dict(op='deadline',id='two',duration=3),dict(op='effect',id='ward',duration=2)];p['actions']['wait']['steps']=[dict(op='advance',minutes=2)];r=run(p,'start','wait')['snapshot'];self.assertEqual(r['effects'],[]);self.assertEqual(r['deadlines'],{'one':2,'two':3});self.assertEqual(r['overdue'],['one'])
    def test_stack_and_incompatibility(self):
        p=plan();p['actions']={'ward':action(),'curse':action()};p['actions']['ward']['steps']=[dict(op='effect',id='ward',duration=4)];p['actions']['curse']['steps']=[dict(op='effect',id='curse',duration=4)];r=run(p,'ward','ward','curse');self.assertEqual(len(r['snapshot']['effects']),2);self.assertEqual(r['events'][-1]['reason'],'incompatible_effect')
    def test_atomic_random_rollback(self):
        p=plan();p['actions']={'bad':action()};p['actions']['bad']['steps']=[dict(op='roll',id='loot',sides=6),dict(op='resource',id='gold',delta=-11)];r=run(p,'bad');self.assertEqual(r['snapshot']['seed'],42);self.assertEqual(r['snapshot']['draws'],[]);self.assertEqual(r['snapshot']['revision'],0)
    def test_rng_and_replay(self):
        p=plan();p['actions']={'roll':action()};p['actions']['roll']['steps']=[dict(op='roll',id='loot',sides=6)];r=run(p,'roll');p['events'].append(copy.deepcopy(p['events'][0]));rr=simulate(p);self.assertEqual(rr['snapshot'],r['snapshot']);self.assertEqual(rr['events'][-1]['status'],'replayed');self.assertEqual(simulate(p),rr)
    def test_quest_order(self):
        p=plan();p['actions']={'gate':action(),'key':action()};p['actions']['gate']['steps']=[dict(op='quest',id='gate')];p['actions']['key']['steps']=[dict(op='quest',id='key'),dict(op='quest',id='gate')];self.assertEqual(run(p,'gate')['events'][0]['reason'],'quest_prerequisite');self.assertEqual(run(p,'key')['snapshot']['quests'],['gate','key'])
    def test_cycle(self):
        p=plan();p['quests']['key']=['gate'];self.assertRaises(ValueError,simulate,p)
    def test_route_and_move(self):
        p=plan();p['actions']={'go':action()};p['actions']['go']['steps']=[dict(op='travel',target='gate')];self.assertEqual(route(p,'town','gate',[]),{'places':['town','road','gate'],'minutes':5});r=run(p,'go')['snapshot'];self.assertEqual((r['location'],r['minute']),('gate',5))
    def test_access(self):
        p=plan();self.assertEqual(route(p,'town','gate',['pass'])['minutes'],1)
    def test_checkpoint(self):
        p=plan();p['actions']={'wait':action()};p['actions']['wait']['steps']=[dict(op='advance',minutes=1)];r=run(p,'wait','wait');self.assertEqual(restore(p,r['checkpoints'][1])['minute'],1);p['scope']['branch']='other';self.assertRaises(ValueError,restore,p,r['checkpoints'][1])
    def test_conflict_id(self):
        p=plan();p['actions']={'wait':action()};run(p,'wait');p['events'].append(dict(id='e0',action='wait',revision=1));self.assertRaises(ValueError,simulate,p)
    def test_cooldown(self):
        p=plan();p['actions']={'cast':action()};p['actions']['cast']['cooldown']=4;r=run(p,'cast','cast');self.assertEqual(r['events'][-1]['reason'],'cooldown')
    def test_requirements(self):
        p=plan();p['actions']={'go':action()};p['actions']['go']['requires']={'all':[],'any':['a','b'],'none':['c']};p['initial']['flags']=['b','c'];self.assertEqual(run(p,'go')['events'][0]['reason'],'prerequisite');p['initial']['flags']=['b'];self.assertEqual(run(p,'go')['events'][0]['status'],'committed')
    def test_bad_step_even_if_blocked(self):
        p=plan();p['actions']={'bad':action()};p['actions']['bad']['steps']=[dict(op='resource',id='gold',delta=True)];self.assertRaises(ValueError,simulate,p)
    def test_no_mutation(self):
        p=plan();before=copy.deepcopy(p);simulate(p);self.assertEqual(p,before)
    def test_active_initial_effect(self):
        p=plan();p['initial']['effects']=[dict(id='ward',expires=3)];p['actions']={'cast':action()};p['actions']['cast']['steps']=[dict(op='effect',id='curse',duration=1)];self.assertEqual(run(p,'cast')['events'][0]['reason'],'incompatible_effect')
    def test_known_rng(self):
        p=plan();p['actions']={'roll':action()};p['actions']['roll']['steps']=[dict(op='roll',id='loot',sides=6)];r=run(p,'roll');self.assertEqual(r['snapshot']['seed'],2027382);self.assertEqual(r['snapshot']['draws'][0]['value'],6);self.assertEqual(r['events'][0]['draws'],r['snapshot']['draws'])
    def test_late_transaction_rollback(self):
        p=plan();p['actions']={'go':action()};p['actions']['go']['steps']=[dict(op='travel',target='gate'),dict(op='quest',id='gate')];r=run(p,'go')['snapshot'];self.assertEqual((r['location'],r['minute']),('town',0))
    def test_unreachable(self):
        p=plan();p['links']=[];p['actions']={'go':action()};p['actions']['go']['steps']=[dict(op='travel',target='gate')];self.assertIsNone(route(p,'town','gate',[]));self.assertEqual(run(p,'go')['events'][0]['reason'],'unreachable')
    def test_stale(self):
        p=plan();p['actions']={'wait':action()};p['events']=[dict(id='a',action='wait',revision=0),dict(id='b',action='wait',revision=0)];self.assertEqual(simulate(p)['events'][1]['reason'],'stale_revision')
    def test_blocked_replay_stays_blocked(self):
        p=plan();p['actions']={'go':action(),'key':action()};p['actions']['go']['requires']['all']=['pass'];p['actions']['key']['steps']=[dict(op='flag',id='pass')];p['events']=[dict(id='a',action='go',revision=0),dict(id='b',action='key',revision=0),dict(id='a',action='go',revision=0)];self.assertEqual(simulate(p)['events'][-1]['original_status'],'blocked')
    def test_stress(self):
        p=plan();p['actions']={'wait':action()};p['actions']['wait']['steps']=[dict(op='advance',minutes=1)];p['events']=[dict(id='e'+str(i),action='wait',revision=i) for i in range(512)];r=simulate(p);self.assertEqual(r['snapshot']['minute'],512);self.assertEqual(restore(p,r['checkpoints'][256])['minute'],256)
    def test_bounds_and_no_native_claim(self):
        p=plan();p['initial']['minute']=1000000;p['actions']={'wait':action()};p['actions']['wait']['steps']=[dict(op='advance',minutes=1)];r=run(p,'wait');self.assertEqual(r['events'][0]['reason'],'time_bounds');self.assertFalse(r['native_verified']);self.assertFalse(r['auto_commit'])
