import copy, unittest
from test_systemic_state import world,run
from systemic_state import simulate
from advanced_state import digest
from systemic_migration import compare

def fixture():
 p=world();run(p,dict(op='advance',minutes=2));r=simulate(p); obs=dict(plan_sha256=digest(p),basis='local_simulation',snapshots=[dict(prefix=1,snapshot=r['snapshot'])]);return p,obs
class MigrationTests(unittest.TestCase):
 def test_equal_observations_provisional(self):
  p,o=fixture();r=compare(p,o,copy.deepcopy(o));self.assertEqual(r['status'],'PROVISIONAL');self.assertEqual(r['matched_prefixes'],[1]);self.assertFalse(r['native_verified'])
 def test_changed_observation(self):
  p,o=fixture();q=copy.deepcopy(o);q['snapshots'][0]['snapshot']['resources']['ore']['value']=0;r=compare(p,o,q);self.assertEqual(r['status'],'BLOCKED');self.assertIn('/resources/ore/value',[x['path'] for x in r['cases'][0]['destination_differences']])
 def test_missing_prefix(self):
  p,o=fixture();q=copy.deepcopy(o);q['snapshots']=[];r=compare(p,o,q);self.assertEqual(r['missing_destination'],[1]);self.assertEqual(r['status'],'PROVISIONAL');self.assertEqual(r['matched_prefixes'],[])
 def test_stale(self):
  p,o=fixture();p['scope']['branch']='other';self.assertRaises(ValueError,compare,p,o,o)
 def test_mixed_basis(self):
  p,o=fixture();q=copy.deepcopy(o);q['basis']='declared_native';r=compare(p,o,q);self.assertEqual(r['matched_prefixes'],[])
 def test_duplicate_prefix(self):
  p,o=fixture();o['snapshots']*=2;self.assertRaises(ValueError,compare,p,o,o)
