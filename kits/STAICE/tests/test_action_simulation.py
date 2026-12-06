import copy, unittest
from programmable_mechanics import simulate_actions, verify_checkpoint


def rule(**kw):
    return dict(duration=0, changes={}, requires=[], grants=[], cooldown=0, effect=None) | kw

def event(id, action, revision):
    return dict(id=id, action=action, revision=revision)

def plan():
    return dict(scope=dict(world='test',branch='main',actor='scout',epoch='start'),
                initial=dict(minute=0, resources={'mana':dict(value=20,capacity=20,unit='points'), 'gold':dict(value=10,capacity=50,unit='coins')}, flags=[]),
                actions={'cast':rule(duration=2, changes={'mana':-5}, cooldown=4, effect=dict(id='ward',duration=5)),
                         'rest':rule(duration=5,changes={'mana':3}),
                         'key':rule(changes={'gold':-4},grants=['key']),
                         'gate':rule(requires=['key'],changes={'gold':-3},grants=['open']),
                         'costly':rule(changes={'gold':-11,'mana':-1}),
                         'wait':rule(duration=1)}, events=[])

class ActionTests(unittest.TestCase):
    def run_events(self,*events):
        p=plan();p['events']=list(events);return simulate_actions(p)
    def test_confirmed_action(self):
        r=self.run_events(event('a','cast',0));s=r['snapshot'];self.assertEqual((s['minute'],s['resources']['mana']['value'],s['effects'],s['cooldowns'],s['revision']),(2,15,{'ward':7},{'cast':6},1))
    def test_atomic_cost(self):
        r=self.run_events(event('a','costly',0));self.assertEqual(r['snapshot']['resources'],plan()['initial']['resources']);self.assertEqual(r['events'][0]['status'],'blocked');self.assertEqual(r['snapshot']['revision'],0)
    def test_cooldown(self):
        r=self.run_events(event('a','cast',0),event('b','cast',1));self.assertEqual(r['events'][1]['reason'],'cooldown')
    def test_effect_expires_on_boundary(self):
        r=self.run_events(event('a','cast',0),event('b','rest',1));self.assertEqual(r['snapshot']['effects'],{});self.assertEqual(r['snapshot']['minute'],7)
    def test_effect_cannot_stack(self):
        p=plan();p['actions']['cast']['cooldown']=0;p['events']=[event('a','cast',0),event('b','cast',1)];self.assertEqual(simulate_actions(p)['events'][1]['reason'],'effect_active')
    def test_prerequisite_then_unlock(self):
        r=self.run_events(event('a','gate',0),event('b','key',0),event('c','gate',1));self.assertEqual(r['snapshot']['flags'],['key','open']);self.assertEqual(r['snapshot']['resources']['gold']['value'],3)
    def test_replay_no_change(self):
        a=event('a','cast',0);r=self.run_events(a,a);self.assertEqual(r['events'][1]['status'],'replayed');self.assertEqual(r['snapshot']['resources']['mana']['value'],15)
    def test_conflicting_replay(self):
        with self.assertRaises(ValueError):self.run_events(event('a','cast',0),event('a','wait',1))
    def test_stale_revision(self):
        r=self.run_events(event('a','wait',0),event('b','wait',0));self.assertEqual(r['events'][1]['reason'],'stale_revision');self.assertEqual(r['snapshot']['minute'],1)
    def test_over_capacity_is_atomic(self):
        r=self.run_events(event('a','rest',0));self.assertEqual(r['events'][0]['reason'],'resource_bounds');self.assertEqual(r['snapshot']['minute'],0)
    def test_blocked_id_not_retried(self):
        a=event('a','gate',0);r=self.run_events(a,event('b','key',0),a);self.assertEqual(r['events'][2]['status'],'replayed');self.assertNotIn('open',r['snapshot']['flags'])
    def test_unknown_resource(self):
        p=plan();p['actions']['cast']['changes']['other']=-1
        with self.assertRaises(ValueError):simulate_actions(p)
    def test_bool_not_int(self):
        p=plan();p['initial']['minute']=True
        with self.assertRaises(ValueError):simulate_actions(p)
    def test_unknown_action(self):
        with self.assertRaises(ValueError):self.run_events(event('a','unknown',0))
    def test_no_mutation(self):
        p=plan();p['events']=[event('a','cast',0)];before=copy.deepcopy(p);simulate_actions(p);self.assertEqual(p,before)
    def test_checkpoint_prefix(self):
        p=plan();p['events']=[event('a','cast',0),event('b','rest',1)];c=simulate_actions(p)['checkpoints'][1];s=verify_checkpoint(p,c);self.assertEqual((s['revision'],s['minute']),(1,2))
    def test_changed_rule_invalidates_checkpoint(self):
        p=plan();c=simulate_actions(p)['checkpoints'][0];p['actions']['cast']['duration']=3
        with self.assertRaises(ValueError):verify_checkpoint(p,c)
    def test_changed_branch_invalidates_checkpoint(self):
        p=plan();c=simulate_actions(p)['checkpoints'][0];p['scope']['branch']='alt'
        with self.assertRaises(ValueError):verify_checkpoint(p,c)
    def test_changed_prefix_invalidates_checkpoint(self):
        p=plan();p['events']=[event('a','cast',0)];c=simulate_actions(p)['checkpoints'][1];p['events']=[event('a','wait',0)]
        with self.assertRaises(ValueError):verify_checkpoint(p,c)
    def test_no_native_claim(self):
        r=simulate_actions(plan());self.assertFalse(r['native_verified']);self.assertFalse(r['free_release_certified']);self.assertFalse(r['auto_commit'])
    def test_time_overflow(self):
        p=plan();p['initial']['minute']=1000000;p['events']=[event('a','wait',0)];self.assertEqual(simulate_actions(p)['events'][0]['reason'],'time_bounds')
    def test_cooldown_at_exact_boundary(self):
        p=plan();p['actions']['cast']['effect']=None;p['actions']['wait']['duration']=4;p['events']=[event('a','cast',0),event('b','wait',1),event('c','cast',2)];self.assertEqual(simulate_actions(p)['events'][2]['status'],'committed')
