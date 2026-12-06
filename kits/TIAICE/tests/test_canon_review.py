import unittest
from copy import deepcopy
from canon_review import review_canon

class CanonReviewTests(unittest.TestCase):
    def fixture(self):
        return {
            'sources': {'s1': 'Mira is a locksmith. Only Mira knows the lock defect.'},
            'facts': [{'id':'role','source':'s1','quote':'Mira is a locksmith.',
                       'continuity':'shared','audience':'shared',
                       'placements':['core','public']}],
            'destinations':{'core':'She repairs locks.','public':'A locksmith.'},
            'observations':[{'fact':'role','placement':'core','status':'paraphrased','quote':'She repairs locks.','reason':'Same profession'},
                            {'fact':'role','placement':'public','status':'preserved','quote':'A locksmith.','reason':'Same profession'}]}
    def test_complete_record(self):
        r=review_canon(self.fixture()); self.assertTrue(r['complete']); self.assertEqual(r['editorial_status'],'reviewed_preserved'); self.assertFalse(r['native_verified']); self.assertFalse(r['semantic_certification'])
    def test_source_quote_must_exist(self):
        p=self.fixture();p['facts'][0]['quote']='invented'; self.assertRaises(ValueError,review_canon,p)
    def test_source_missing(self):
        p=self.fixture();p['sources']={}; self.assertRaises(ValueError,review_canon,p)
    def test_destination_quote_must_exist(self):
        p=self.fixture();p['observations'][0]['quote']='fabricated';self.assertRaises(ValueError,review_canon,p)
    def test_omitted_placement(self):
        p=self.fixture();p['observations'].pop(); r=review_canon(p);self.assertFalse(r['complete']);self.assertEqual(r['editorial_status'],'incomplete');self.assertEqual(r['unreviewed'],[{'fact':'role','placement':'public'}])
    def test_missing_is_issue(self):
        p=self.fixture();p['observations'][0].update(status='missing',quote='');r=review_canon(p);self.assertTrue(r['complete']);self.assertEqual(r['editorial_status'],'issues')
    def test_contradiction_is_issue(self):
        p=self.fixture();p['observations'][0]['status']='contradicted'; self.assertEqual(review_canon(p)['editorial_status'],'issues')
    def test_unknown_not_complete(self):
        p=self.fixture();p['observations'][0].update(status='unknown',quote='');self.assertFalse(review_canon(p)['complete'])
    def test_ambiguous_not_complete(self):
        p=self.fixture();p['observations'][0]['status']='ambiguous';self.assertFalse(review_canon(p)['complete'])
    def test_unknown_destination(self):
        p=self.fixture();del p['destinations']['public']; self.assertRaises(ValueError,review_canon,p)
    def test_unavailable_destination_not_missing(self):
        p=self.fixture();del p['destinations']['public'];p['observations'][1].update(status='missing',quote='');self.assertRaises(ValueError,review_canon,p)
    def test_unavailable_destination_unknown(self):
        p=self.fixture();del p['destinations']['public'];p['observations'][1].update(status='unknown',quote='');self.assertFalse(review_canon(p)['complete'])
    def test_duplicate_fact(self):
        p=self.fixture();p['facts'].append(deepcopy(p['facts'][0]));self.assertRaises(ValueError,review_canon,p)
    def test_duplicate_observation(self):
        p=self.fixture();p['observations'].append(deepcopy(p['observations'][0]));self.assertRaises(ValueError,review_canon,p)
    def test_unknown_obligation(self):
        p=self.fixture();p['observations'][0]['placement']='fake';self.assertRaises(ValueError,review_canon,p)
    def test_no_empty_register(self):
        p=self.fixture();p['facts']=[];p['observations']=[];self.assertRaises(ValueError,review_canon,p)
    def test_reason_required(self):
        p=self.fixture();p['observations'][0]['reason']=' ';self.assertRaises(ValueError,review_canon,p)
    def test_hash_stable_on_revision(self):
        p=self.fixture();a=review_canon(p);p['destinations']['core']='A lock repairer.';p['observations'][0]['quote']='A lock repairer.';b=review_canon(p);self.assertEqual(a['baseline_sha256'],b['baseline_sha256']);self.assertNotEqual(a['destination_sha256'],b['destination_sha256'])
    def test_hash_changes_on_scope(self):
        p=self.fixture();a=review_canon(p);p['facts'][0]['audience']='Mira';self.assertNotEqual(a['baseline_sha256'],review_canon(p)['baseline_sha256'])
    def test_hash_independent_of_order(self):
        p=self.fixture();a=review_canon(p);p['facts'][0]['placements'].reverse();p['observations'].reverse();self.assertEqual(a['baseline_sha256'],review_canon(p)['baseline_sha256'])
    def test_bad_shape(self):
        p=self.fixture();p['facts'][0]['placements']='core';self.assertRaises(ValueError,review_canon,p)
    def test_unexpected_property(self):
        p=self.fixture();p['facts'][0]['auto_approve']=True;self.assertRaises(ValueError,review_canon,p)
    def test_empty_destination_can_be_missing(self):
        p=self.fixture();p['destinations']['core']='';p['observations'][0].update(status='missing',quote='');self.assertEqual(review_canon(p)['editorial_status'],'issues')
