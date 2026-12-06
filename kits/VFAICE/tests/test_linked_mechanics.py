import copy,json,math,operator,subprocess,unittest
from programmable_mechanics import calculate,compose_linked,compose

def ref(k):return {'ref':k}
def row(key,id,**inputs):return dict(key=key,id=id,inputs=inputs)
def plan(*rows):return dict(scope=dict(world='test',branch='main',actor='scout',epoch='turn-17'),recipes=list(rows))
EXAMPLE=plan(row('trip','travel_ceil',distance=1501,speed=100),row('drain','resource_drain',minutes=ref('trip'),rate=2),row('energy','needs',available=50,used=ref('drain')),row('rest','resource_recovery',available=ref('energy'),gain=10,capacity=50),row('body','scale_volume',volume=100,factor=2),row('space','body_capacity',volume=ref('body'),basis_points=2500),row('mass','mass',volume=ref('body'),density=1000),row('weight','weight',mass=ref('mass'),gravity=10),row('cast','mana',available=40,cost=15),row('regen','mana_recovery',available=ref('cast'),gain=8,capacity=40),row('bonus','skill_modifier',base=2,skill=3,equipment=-1),row('roll','dice_total',sides=6,first=4,second=5,modifier=ref('bonus')),row('margin','action_margin',total=ref('roll'),difficulty=12),row('left','quest_remaining',total=3,completed=3),row('ready','quest_gate',remaining=ref('left')),row('mix','concentration',solute=90,volume=30),row('ambient','temperature_delta',ambient=-5,reference=20))
VALUES=[16,32,18,28,800,200,800000,8000000,25,33,4,13,1,0,1,3,-25]
class LinkedTests(unittest.TestCase):
 def test_chain(self):
  r=compose_linked(EXAMPLE);self.assertEqual([x['value'] for x in r['results']],VALUES);self.assertEqual(r['mode'],'linked_confirmed_snapshot');self.assertFalse(r['native_verified']);self.assertFalse(r['free_release_certified'])
 def test_source_unchanged(self):
  before=copy.deepcopy(EXAMPLE);compose_linked(EXAMPLE);self.assertEqual(EXAMPLE,before)
 def test_recompute(self):
  p=copy.deepcopy(EXAMPLE);p['recipes'][0]['inputs']['distance']=2000;self.assertEqual([x['value'] for x in compose_linked(p)['results'][:4]],[20,40,10,20])
 def test_forward_or_missing(self):
  for target in ['unknown','energy','drain']:
   with self.assertRaises(ValueError):compose_linked(plan(row('drain','resource_drain',minutes=ref(target),rate=2),row('energy','needs',available=50,used=ref('drain'))))
 def test_semantic_mismatch(self):
  with self.assertRaises(ValueError):compose_linked(plan(row('a','relation',score=50,delta=2),row('b','mana',available=ref('a'),cost=1)))
 def test_duration_not_clock(self):
  with self.assertRaises(ValueError):compose_linked(plan(row('a','clock',minute=10,elapsed=2),row('b','resource_drain',minutes=ref('a'),rate=1)))
 def test_duplicate_key(self):
  with self.assertRaises(ValueError):compose_linked(plan(row('a','mana',available=5,cost=1),row('a','mana',available=5,cost=1)))
 def test_repeated_recipe(self):
  r=compose_linked(plan(row('a','mana',available=5,cost=1),row('b','mana',available=ref('a'),cost=2)));self.assertEqual([x['value'] for x in r['results']],[4,2]);self.assertNotEqual(r['results'][0]['label'],r['results'][1]['label'])
 def test_malformed_ref(self):
  with self.assertRaises(ValueError):compose_linked(plan(row('a','mana',available={'ref':'x','other':1},cost=1)))
 def test_scope_and_keys(self):
  for p in [plan(row('A | /send','mana',available=5,cost=1)),dict(recipes=EXAMPLE['recipes']),dict(EXAMPLE,scope=dict(EXAMPLE['scope'],epoch=''))]:
   with self.assertRaises(ValueError):compose_linked(p)
 def test_bound_after_link(self):
  with self.assertRaises(ValueError):compose_linked(plan(row('a','scale_volume',volume=1000000,factor=2),row('b','mass',volume=ref('a'),density=1)))
 def test_recovery(self):
  self.assertEqual(calculate('mana_recovery',dict(available=9,gain=4,capacity=10)),10)
  with self.assertRaises(ValueError):calculate('resource_recovery',dict(available=11,gain=1,capacity=10))
 def test_capacity_rounding(self):
  self.assertEqual(calculate('body_capacity',dict(volume=3,basis_points=5000)),1)
  self.assertEqual(calculate('body_capacity',dict(volume=3,basis_points=0)),0)
 def test_concentration(self):
  self.assertEqual(calculate('concentration',dict(solute=5,volume=2)),2)
  with self.assertRaises(ValueError):calculate('concentration',dict(solute=5,volume=0))
 def test_quest_gate(self):
  self.assertEqual(calculate('quest_gate',dict(remaining=0)),1);self.assertEqual(calculate('quest_gate',dict(remaining=9)),0)
 def test_reserve_fork_rejected(self):
  with self.assertRaises(ValueError):compose_linked(plan(row('a','mana',available=10,cost=1),row('b','mana',available=ref('a'),cost=2),row('c','mana_recovery',available=ref('a'),gain=1,capacity=10)))
 def test_limit(self):
  with self.assertRaises(ValueError):compose_linked(plan(*[row('a'+str(i),'mana',available=10,cost=1) for i in range(65)]))
 def test_previous_native_examples_identical(self):
  from pathlib import Path
  folder=Path(__file__).resolve().parents[1]/'templates/programmable-mechanics'
  for stem in ('snapshot','extended'):
   req=json.loads((folder/(stem+'.request.json.example')).read_text());native=json.loads((folder/(stem+'.native.json.example')).read_text())
   self.assertEqual(compose(req['recipes'])['native'],native)
 def test_native(self):
  r=compose_linked(EXAMPLE);b=r['native']
  if 'entries' in b:
   from VFAICE_CORE.native import audit_native
   self.assertNotEqual(audit_native(b)['status'],'blocked');self.assertFalse(b['entries'][0]['enabled'])
   src=b['entries'][0]['scriptSource']+'\nconst c={state:{x:1}};console.log(JSON.stringify([run(c),run(c)]));'
   a,z=json.loads(subprocess.check_output(['node','-e',src],text=True,timeout=5));self.assertEqual(a,z);self.assertEqual(a['state'],{'x':1})
   for x,v in zip(r['results'],VALUES):self.assertIn(f"{x['label']}: {v} {x['unit']}",a['text'])
  else:
   from STAICE_CORE.automation import audit_qr,EVENTS
   self.assertTrue(audit_qr(b)['valid'])
   ops={'/add':operator.add,'/sub':operator.sub,'/mul':operator.mul,'/div':operator.truediv,'/mod':operator.mod,'/max':max,'/min':min,'/round':lambda x:math.floor(x+0.5)}
   for q,v in zip(b['qrList'],VALUES):
    self.assertTrue(q['preventAutoExecute']);self.assertTrue(all(not q[k] for k in EVENTS));n=None
    for s in q['message'].split(' | ')[:-1]:
     cmd,*args=s.split();n=ops[cmd](*[n if x=='{{pipe}}' else int(x) for x in args])
    self.assertEqual(n,v)
