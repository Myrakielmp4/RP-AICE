import unittest, copy
from test_dynamic_state import plan,action,run
from dynamic_migration import review
from advanced_state import digest
class MigrationTests(unittest.TestCase):
    def test_exact(self):
        p=plan();r=review(p,copy.deepcopy(p),'JAICE','VFAICE');self.assertEqual(r['status'],'PROVISIONAL');self.assertEqual(r['differences'],[]);self.assertFalse(r['native_verified']);self.assertTrue(r['expected_match'])
    def test_loss(self):
        p=plan();q=copy.deepcopy(p);q['dynamics']['recurring']={};r=review(p,q,'JAICE','VFAICE');self.assertEqual(r['status'],'BLOCKED');self.assertIn('/dynamics/recurring/hunger',r['unresolved'])
    def test_acceptance_bound(self):
        p=plan();q=copy.deepcopy(p);q['dynamics']['recurring']={};a=dict(source_sha256=digest(p),destination_sha256=digest(q),accepted={'/dynamics/recurring/hunger':'No native equivalent; explicitly omit from candidate.'});r=review(p,q,'JAICE','VFAICE',a);self.assertEqual(r['status'],'PROVISIONAL');self.assertFalse(r['semantic_equivalence_certified']);q['dynamics']['views']={};self.assertRaises(ValueError,review,p,q,'JAICE','VFAICE',a)
    def test_wrong_scope(self):
        p=plan();q=copy.deepcopy(p);q['scope']['branch']='other';self.assertRaises(ValueError,review,p,q,'JAICE','VFAICE')
    def test_result_difference(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=6));run(p,'wait');q=copy.deepcopy(p);q['dynamics']['recurring']['hunger']['delta']=-2;r=review(p,q,'JAICE','VFAICE');self.assertFalse(r['expected_match']);self.assertIn('/dynamics/recurring/hunger/delta',r['unresolved'])
    def test_stale_path(self):
        p=plan();self.assertRaises(ValueError,review,p,p,'JAICE','VFAICE',dict(source_sha256=digest(p),destination_sha256=digest(p),accepted={'/fake':'x'}))
