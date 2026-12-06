import copy, unittest
from resource_coherence import audit, fingerprint

def fixture():
    def resource(kind, text, tokens=10, deps=()):
        fields={'text':text}
        return {'kind':kind,'world':'harbor','branch':'main','fields':fields,'sha256':fingerprint(fields),'requires':list(deps),'tokens':tokens,'tokenizer':'test'}
    def claim(id,resource,value,quote,**kw):
        return dict(id=id,resource=resource,field='text',quote=quote,subject='Mara',property='rank',epoch='arrival',value=value,status='fact',role='projection',**kw)
    return {'resources':{'world':resource('world','Mara is captain.'),'card':resource('character','Mara is captain.',deps=['world']),'lore':resource('lorebook','Mara is guard.')},'claims':[dict(claim('a','world','captain','Mara is captain.'),role='primary'),claim('b','card','captain','Mara is captain.'),claim('c','lore','guard','Mara is guard.')],'profiles':[{'id':'base','active':['world','card'],'active_claims':['a','b'],'complete':True,'tokenizer':'test','limit':20,'overhead':0},{'id':'overlap','active':['world','card','lore'],'active_claims':['a','b','c'],'complete':True,'tokenizer':'test','limit':20,'overhead':0}]}

class CoherenceTests(unittest.TestCase):
    def setUp(self):self.p=fixture()
    def codes(self,p=None):return [(f['profile'],f['code']) for f in audit(p or self.p)['findings']]
    def test_conflict_only_coactive(self):self.assertIn(('overlap','conflicting_values'),self.codes());self.assertNotIn(('base','conflicting_values'),self.codes())
    def test_duplicate_projection_candidate(self):self.assertIn(('base','repeated_projection'),self.codes())
    def test_distinct_branch(self):self.p['resources']['lore']['branch']='alternate';self.assertNotIn(('overlap','conflicting_values'),self.codes());self.assertIn(('overlap','mixed_scope'),self.codes())
    def test_distinct_world(self):self.p['resources']['lore']['world']='ocean';self.assertNotIn(('overlap','conflicting_values'),self.codes())
    def test_distinct_epoch(self):self.p['claims'][2]['epoch']='later';self.assertNotIn(('overlap','conflicting_values'),self.codes())
    def test_belief(self):self.p['claims'][2]['status']='belief';self.assertNotIn(('overlap','conflicting_values'),self.codes())
    def test_missing_dependency(self):self.p['profiles'][0]['active']=['card'];self.p['profiles'][0]['active_claims']=['b'];self.assertIn(('base','inactive_dependency'),self.codes())
    def test_missing_resource(self):self.p['resources']['card']['requires']=['unseen'];self.assertIn(('base','missing_dependency'),self.codes())
    def test_cycle(self):self.p['resources']['world']['requires']=['card'];self.assertIn(('base','dependency_cycle'),self.codes())
    def test_over_budget(self):self.assertIn(('overlap','budget_exceeded'),self.codes());self.assertEqual(audit(self.p)['profiles'][0]['known_total'],20)
    def test_unknown_counts(self):self.p['resources']['card']['tokens']=None; r=audit(self.p)['profiles'][0];self.assertIsNone(r['total']);self.assertEqual(r['known_total'],10)
    def test_unknown_overhead(self):self.p['profiles'][0]['overhead']=None;self.assertIsNone(audit(self.p)['profiles'][0]['total'])
    def test_incomplete_profile(self):self.p['profiles'][0]['complete']=False;self.assertIsNone(audit(self.p)['profiles'][0]['total']);self.assertIn(('base','incomplete_activation'),self.codes())
    def test_unknown_limit(self):self.p['profiles'][0]['limit']=None;self.assertEqual(audit(self.p)['profiles'][0]['budget'],'unknown')
    def test_no_tokenizer(self):self.p['profiles'][0]['tokenizer']=None;self.assertEqual(audit(self.p)['profiles'][0]['budget'],'unknown')
    def test_invalid_claim_quote(self):self.p['claims'][0]['quote']='invented';self.assertRaises(ValueError,audit,self.p)
    def test_stale_snapshot(self):self.p['resources']['card']['fields']['text']='changed';self.assertRaises(ValueError,audit,self.p)
    def test_duplicate_claim_id(self):self.p['claims'].append(copy.deepcopy(self.p['claims'][0]));self.assertRaises(ValueError,audit,self.p)
    def test_unknown_active(self):self.p['profiles'][0]['active'].append('missing');self.assertIn(('base','unavailable_resource'),self.codes());self.assertIsNone(audit(self.p)['profiles'][0]['total'])
    def test_duplicate_active(self):self.p['profiles'][0]['active'].append('card');self.assertRaises(ValueError,audit,self.p)
    def test_negative_tokens(self):self.p['resources']['card']['tokens']=-1;self.assertRaises(ValueError,audit,self.p)
    def test_competing_primaries(self):self.p['claims'][1]['role']='primary';self.assertIn(('base','multiple_primaries'),self.codes())
    def test_no_mutation(self):before=copy.deepcopy(self.p);r=audit(self.p);self.assertEqual(before,self.p);self.assertFalse(r['semantic_verified']);self.assertFalse(r['native_verified'])
    def test_duplicate_profile_id(self):self.p['profiles'].append(copy.deepcopy(self.p['profiles'][0]));self.assertRaises(ValueError,audit,self.p)
    def test_counts_are_profile_specific(self):self.p['profiles'][1]['tokenizer']='other';self.assertEqual(audit(self.p)['profiles'][1]['budget'],'unknown')

    def test_inactive_claim_in_loaded_resource(self):self.p['profiles'][1]['active_claims']=['a','b'];self.assertNotIn(('overlap','conflicting_values'),self.codes())
    def test_unknown_claim(self):self.p['profiles'][0]['active_claims'].append('missing');self.assertRaises(ValueError,audit,self.p)
    def test_claim_outside_profile(self):self.p['profiles'][0]['active_claims'].append('c');self.assertRaises(ValueError,audit,self.p)
    def test_required_repeat_not_candidate(self):self.p['claims'][1]['role']='required_repeat';self.assertNotIn(('base','repeated_projection'),self.codes())
    def test_cross_scope_dependency(self):self.p['resources']['world']['branch']='alternate';self.assertIn(('base','cross_scope_dependency'),self.codes())
