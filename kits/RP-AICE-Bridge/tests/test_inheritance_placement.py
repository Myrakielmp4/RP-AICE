import copy, unittest
from context_placement import audit, compare, digest
from test_context_placement import fixture

def row(v):
    return {'status':v,'evidence':'fixture source receipt','test':'positive/negative fixture','passed':True}
def task(r=None):
    if r is None:r=fixture()
    q={'nodes':[{'id':'shared','kind':'generic','parent':None,'audience':'personal'},
                {'id':'harbor','kind':'universe','parent':'shared','audience':'personal'},
                {'id':'desert','kind':'universe','parent':'shared','audience':'personal'}],
       'personal_tree_complete':True,'rule':{'id':'gate','active_nodes':['shared']},
       'coverage':{'harbor':row('applies'),'desert':row('excluded')}}
    r['inheritance_plans']=[q]
    return bind(r)
def bind(r):
    r['ledger_sha256']=digest({k:r[k] for k in ('scope','resources','cases','ledger','inheritance_plans')})
    return r
class InheritancePlacementTests(unittest.TestCase):
    def test_conflict_requires_local_placement(self):
        r=audit(task());self.assertIn('inheritance_excluded_scope',[x['code'] for x in r['findings']])
        self.assertEqual(r['inheritance'][0]['candidate_placements'],['harbor'])
    def test_verified_local_retirement(self):
        r=task();r['inheritance_plans'][0]['rule']['active_nodes']=['harbor']
        q=audit(bind(r));self.assertEqual(q['findings'],[]);self.assertTrue(q['inheritance'][0]['safe_to_close']);self.assertFalse(q['native_verified'])
    def test_higher_and_local_is_not_a_valid_override(self):
        r=task();r['inheritance_plans'][0]['rule']['active_nodes'].append('harbor')
        self.assertIn('inheritance_overlap',[x['code'] for x in audit(bind(r))['findings']])
    def test_missing_coverage_cannot_justify_generic(self):
        r=task();r['inheritance_plans'][0]['coverage'].pop('desert')
        z=audit(bind(r));self.assertIn('inheritance_coverage_unknown',[x['code'] for x in z['findings']])
        self.assertFalse(z['inheritance'][0]['promote_to_generic'])
    def test_all_universes_with_evidence_can_promote(self):
        r=task();r['inheritance_plans'][0]['coverage']['desert']=row('applies')
        z=audit(bind(r));self.assertTrue(z['inheritance'][0]['promote_to_generic']);self.assertEqual(z['findings'],[])
    def test_incomplete_universe_children_block_promotion(self):
        r=task();pl=r['inheritance_plans'][0];pl['coverage'].pop('desert');pl['nodes'][2]['has_unmodelled_children']=True
        z=audit(bind(r));self.assertIn('desert:coverage_pending',z['inheritance'][0]['unknown'])
    def test_community_dependency_rejected(self):
        r=task();r['inheritance_plans'][0]['rule']['community_links']=['community source']
        with self.assertRaisesRegex(ValueError,'community'):audit(bind(r))
    def test_tampering_with_declared_tree_rejected(self):
        r=task();r['inheritance_plans'][0]['coverage'].pop('desert')
        with self.assertRaisesRegex(ValueError,'Stale'):audit(r)
    def test_duplicate_identity_rejected(self):
        r=task();r['inheritance_plans'].append(copy.deepcopy(r['inheritance_plans'][0]))
        with self.assertRaisesRegex(ValueError,'Duplicate'):audit(bind(r))
    def test_before_after_does_not_allow_dropping_audit_contract(self):
        with self.assertRaisesRegex(ValueError,'inheritance'):compare(task(),fixture())
    def test_partial_coverage_cannot_claim_promotion(self):
        r=task();plan=r['inheritance_plans'][0];plan['coverage']['desert']=row('applies');plan['personal_tree_complete']=False
        z=audit(bind(r));self.assertIn('inheritance_excluded_scope',[x['code'] for x in z['findings']])
    def test_before_after_remains_available_when_rule_ids_preserved(self):
        x=task();y=copy.deepcopy(x);y['inheritance_plans'][0]['rule']['active_nodes']=['harbor'];z=compare(x,bind(y))
        self.assertFalse(z['before']['inheritance'][0]['safe_to_close']);self.assertTrue(z['after']['inheritance'][0]['safe_to_close'])
if __name__=='__main__':unittest.main()
