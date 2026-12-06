import copy,json,subprocess,unittest
from test_dynamic_state import plan,action
from dynamic_state import simulate
from confirmed_replay import build

def run(p,state=None):
    entry=build(p,public_only=True,diagnostic=True)['entries'][0]
    result=json.loads(subprocess.check_output(['node','-e',entry['scriptSource']+'\nconsole.log(JSON.stringify(run('+json.dumps({'state':state})+')));'],text=True,timeout=5))
    return json.loads(result['text']),result['state']

class Replay(unittest.TestCase):
    def test_ack_and_disabled(self):
        p=plan()
        with self.assertRaises(ValueError):build(p)
        self.assertFalse(build(p,public_only=True)['entries'][0]['enabled'])
    def test_parity(self):
        p=plan();p['actions']={'move':action(dict(op='move',dx=1,dy=0)), 'cast':action(dict(op='effect',id='boost',duration=3),dict(op='roll',id='hit',sides=6)), 'win':action(dict(op='quest',id='start'),dict(op='flag',id='key'),dict(op='resolve',id='end',outcome='success')), 'bad':action(dict(op='advance',minutes=4),dict(op='resource',id='wallet',delta=-50)), 'pay':action(dict(op='transfer',source='wallet',target='merchant',amount=4)), 'wait':action(dict(op='advance',minutes=4))}
        p['events']=[dict(id='e'+str(n),revision=r,action=a) for n,(r,a) in enumerate([(0,'move'),(1,'cast'),(2,'win'),(3,'bad'),(3,'pay'),(4,'wait'),(5,'move')])];p['events'].append(copy.deepcopy(p['events'][0]));p['events'].append(dict(id='stale',revision=0,action='pay'))
        for n in range(len(p['events'])+1):
            q=dict(p,events=p['events'][:n]);expected=simulate(q);observed,state=run(q,{'untouched':7});self.assertEqual(state,{'untouched':7});self.assertEqual(observed['snapshot'],expected['snapshot']);self.assertEqual(observed['events'],[{k:e[k] for k in ('id','status','revision','minute')} for e in expected['events']]);self.assertEqual(observed['mode'],'confirmed_replay')
    def test_conflict_rejected(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=2));p['events']=[dict(id='e',revision=0,action='wait'),dict(id='e',revision=1,action='wait')]
        with self.assertRaises(ValueError):build(p,public_only=True)
    def test_no_travel(self):
        p=plan();p['places'].append('other');p['links']=[dict(source='town',target='other',minutes=2,requires=[])];p['actions']['travel']=action(dict(op='travel',to='other'))
        with self.assertRaises(ValueError):build(p,public_only=True)
    def test_repeat(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=2));p['events']=[dict(id='e',revision=0,action='wait')];self.assertEqual(run(p),run(p))
    def test_private_ack_required(self):
        p=plan();self.assertRaises(ValueError,build,p,public_only=False)
    def test_limit(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=1));p['events']=[dict(id='e'+str(n),revision=n,action='wait') for n in range(65)];self.assertRaises(ValueError,build,p,public_only=True)
    def test_compact_projection(self):
        p=plan();p['actions']['roll']=action(dict(op='roll',id='hit',sides=6));p['events']=[dict(id='e',revision=0,action='roll')]
        book=build(p,public_only=True);s=book['entries'][0]['scriptSource'];out=json.loads(subprocess.check_output(['node','-e',s+'\nconsole.log(JSON.stringify(run({state:null})));'],text=True,timeout=5));cue=json.loads(out['text']);self.assertEqual(cue['mode'],'confirmed_projection');self.assertEqual(cue['revision'],1);self.assertEqual(cue['last_draw']['value'],6);self.assertNotIn('seed',cue);self.assertNotIn('snapshot',cue);self.assertNotIn('events',cue);self.assertIsNone(out['state'])
    def test_native_shape(self):
        from VFAICE_CORE.native import audit_native
        r=audit_native(build(plan(),public_only=True));self.assertEqual(r['status'],'reviewable',r)
    def test_deadlines_effects_cooldowns(self):
        p=plan();p['actions']['cast']=action(dict(op='deadline',id='mission',duration=2),dict(op='effect',id='boost',duration=3));p['actions']['cast']['cooldown']=4;p['actions']['wait']=action(dict(op='advance',minutes=4));p['actions']['clear']=action(dict(op='clear_deadline',id='mission'));p['events']=[dict(id='e'+str(n),revision=r,action=a) for n,(r,a) in enumerate([(0,'cast'),(1,'cast'),(1,'wait'),(2,'clear')])]
        for n in range(len(p['events'])+1):
            q=dict(p,events=p['events'][:n]);obs,_=run(q);self.assertEqual(obs['snapshot'],simulate(q)['snapshot'])
    def test_collision_rollback(self):
        p=plan();p['actions']['bad']=action(dict(op='resource',id='wallet',delta=-2),dict(op='move',dx=-1,dy=0));p['events']=[dict(id='e',revision=0,action='bad')];obs,_=run(p);self.assertEqual(obs['snapshot'],simulate(p)['snapshot']);self.assertEqual(obs['snapshot']['resources']['wallet']['value'],10)
