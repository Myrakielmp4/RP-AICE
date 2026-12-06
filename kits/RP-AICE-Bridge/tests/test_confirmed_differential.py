import copy, json, unittest
from pathlib import Path
from advanced_state import digest
from dynamic_state import simulate
from confirmed_differential import compare, expected_payload

def fixture():
    p=json.loads((Path(__file__).resolve().parents[1]/'templates/internal-review/dynamic-state.request.json.example').read_text());return p

def obs(p,tool,prefix,basis='local_simulation'):
    return dict(tool=tool,basis=basis,plan_sha256=digest(p),observations=[dict(prefix=prefix,payload=expected_payload(p,tool,prefix))])

class DifferentialTests(unittest.TestCase):
    def test_partial_cross_tool(self):
        p=fixture();r=compare(p,[obs(p,'VFAICE',1),obs(p,'STAICE',1)]);self.assertEqual(r['status'],'PROVISIONAL');self.assertEqual(r['matched_prefixes'],[1]);self.assertFalse(r['native_verified']);self.assertFalse(r['full_equivalence'])
    def test_changed_projection(self):
        p=fixture();a=obs(p,'VFAICE',1);a['observations'][0]['payload']['resources']['food']=999;r=compare(p,[a,obs(p,'STAICE',1)]);self.assertEqual(r['status'],'BLOCKED');self.assertIn('/resources/food',[d['path'] for d in r['cases'][0]['differences']])
    def test_receipt_mismatch(self):
        p=fixture();a=obs(p,'STAICE',1);a['observations'][0]['payload']='stale';self.assertEqual(compare(p,[a,obs(p,'VFAICE',1)])['status'],'BLOCKED')
    def test_mixed_basis(self):
        p=fixture();self.assertEqual(compare(p,[obs(p,'VFAICE',1),obs(p,'STAICE',1,'declared_native')])['matched_prefixes'],[])
    def test_missing_prefix(self):
        p=fixture();self.assertEqual(compare(p,[obs(p,'VFAICE',1),obs(p,'STAICE',0)])['matched_prefixes'],[])
    def test_stale_and_duplicate(self):
        p=fixture();a=obs(p,'VFAICE',1);b=obs(p,'STAICE',1);a['plan_sha256']='bad';self.assertRaises(ValueError,compare,p,[a,b]);self.assertRaises(ValueError,compare,p,[b,b])
    def test_unavailable_not_match(self):
        p=fixture();a=obs(p,'VFAICE',1);a['observations'][0]['payload']={'mode':'unavailable','reason':'projection_limit'};r=compare(p,[a,obs(p,'STAICE',1)]);self.assertEqual(r['matched_prefixes'],[]);self.assertEqual(r['status'],'PROVISIONAL')
    def test_unsupported_port(self):
        p=fixture();self.assertRaises(ValueError,expected_payload,p,'SPAICE',1);self.assertRaises(ValueError,expected_payload,p,'JAICE',1)
    def test_type_mismatch(self):
        p=fixture();a=obs(p,'VFAICE',0);a['observations'][0]['payload']['revision']=False;self.assertEqual(compare(p,[a,obs(p,'STAICE',0)])['status'],'BLOCKED')
    def test_captured_four_tools(self):
        x=json.loads((Path(__file__).resolve().parents[1]/'templates/internal-review/confirmed-differential.request.json.example').read_text());r=compare(x['plan'],x['observations']);self.assertEqual(r['matched_prefixes'],list(range(6)));self.assertEqual(r['matched_state_prefixes'],list(range(6)));self.assertEqual(len(r['cases']),24);self.assertEqual(r['unobserved_prefixes'],[])
    def test_receipt_not_state_evidence(self):
        p=fixture();r=compare(p,[obs(p,'VFAICE',1),obs(p,'STAICE',1)]);self.assertEqual(r['matched_state_prefixes'],[]);self.assertIn(0,r['unobserved_prefixes'])
    def test_nested_bool_vs_int(self):
        p=fixture();p['actions']['move']['steps']=[dict(op='move',dx=1,dy=0)];a=obs(p,'VFAICE',0);a['observations'][0]['payload']['position']=[False,0];self.assertEqual(compare(p,[a,obs(p,'STAICE',0)])['status'],'BLOCKED')
