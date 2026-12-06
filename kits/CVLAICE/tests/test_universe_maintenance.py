import copy
import unittest
from resource_coherence import fingerprint
from universe_maintenance import compare


def fixture():
    def resource(kind, text, deps=(), branch='main'):
        fields={'text':text}
        return dict(kind=kind,world='harbor',branch=branch,fields=fields,sha256=fingerprint(fields),requires=list(deps),tokens=10,tokenizer='synthetic')
    def claim(id,resource,value,quote,role):
        return dict(id=id,resource=resource,field='text',quote=quote,subject='Mara',property='rank',epoch='arrival',value=value,status='fact',role=role)
    def profile(id,active,claims):
        return dict(id=id,active=active,active_claims=claims,complete=True,tokenizer='synthetic',limit=100,overhead=5)
    return dict(resources={'world':resource('world','Mara is captain.'),'book':resource('lorebook','Harbor customs.', ['world']),'card':resource('character','Mara is captain.', ['book']),'persona':resource('persona','Mara is captain.'),'other':resource('character','Mara is guard.',branch='alternate')},claims=[claim('a','world','captain','Mara is captain.','primary'),claim('b','persona','captain','Mara is captain.','projection'),claim('c','other','guard','Mara is guard.','primary')],profiles=[profile('main',['world','book','card'],['a']),profile('independent',['persona'],['b']),profile('alt',['other'],['c'])])


def request(before,after,complete=True):
    return dict(schema='rp-aice.universe-maintenance/v1',before=before,after=after,before_sha256=fingerprint(before),after_sha256=fingerprint(after),inventory_complete={'before':complete,'after':complete})


def change_rank(after):
    after['resources']['world']['fields']['text']='Mara is admiral.'
    after['resources']['world']['sha256']=fingerprint(after['resources']['world']['fields'])
    after['claims'][0].update(value='admiral',quote='Mara is admiral.')


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.before=fixture();self.after=copy.deepcopy(self.before)
    def run_review(self,complete=True):return compare(request(self.before,self.after,complete))
    def test_no_change(self):self.assertEqual(self.run_review()['affected_resources'],[])
    def test_transitive_consumer(self):
        change_rank(self.after);self.assertEqual(self.run_review()['affected_resources'],['book','card','persona','world'])
    def test_unlinked_projection_in_separate_profile(self):
        change_rank(self.after);self.assertEqual(self.run_review()['related_fact_resources'],['persona','world'])
    def test_alternate_branch_not_propagated(self):
        change_rank(self.after);self.assertNotIn('alt',self.run_review()['affected_profiles'])
    def test_no_coactivation_required_for_fact_review_candidate(self):
        change_rank(self.after);self.assertEqual(self.run_review()['after_inventory']['fact_conflicts'][0]['resources'],['persona','world'])
    def test_belief_not_conflict(self):
        change_rank(self.after);self.after['claims'][1]['status']='belief';self.assertEqual(self.run_review()['after_inventory']['fact_conflicts'],[])
    def test_epoch_separate(self):
        change_rank(self.after);self.after['claims'][1]['epoch']='earlier';self.assertEqual(self.run_review()['after_inventory']['fact_conflicts'],[])
    def test_removed_complete(self):
        del self.after['resources']['book'];self.after['profiles'][0]['active'].remove('book');self.assertEqual(self.run_review()['removed'],['book'])
    def test_missing_in_partial_is_not_deletion(self):
        del self.after['resources']['book'];self.after['profiles'][0]['active'].remove('book');r=self.run_review(False);self.assertEqual(r['removed'],[]);self.assertEqual(r['not_supplied_after'],['book'])
    def test_missing_dependency_even_outside_active_profiles(self):
        self.after['resources']['other']['requires']=['unknown'];self.after['profiles'].pop();self.assertEqual(self.run_review()['after_inventory']['missing_dependencies'],[{'resource':'other','requires':'unknown','status':'absent_from_declared_complete_inventory'}])
    def test_incomplete_dependency(self):
        self.after['resources']['other']['requires']=['unknown'];self.assertEqual(self.run_review(False)['after_inventory']['missing_dependencies'][0]['status'],'not_supplied')
    def test_removed_edge_still_impacts_consumer(self):
        change_rank(self.after);self.after['resources']['book']['requires']=[];self.assertIn('card',self.run_review()['affected_resources'])
    def test_changed_profile_alone(self):
        self.after['profiles'][0]['limit']=5;self.assertEqual(self.run_review()['affected_profiles'],['main'])
    def test_added_profile(self):
        p=copy.deepcopy(self.after['profiles'][0]);p['id']='new';self.after['profiles'].append(p);self.assertEqual(self.run_review()['affected_profiles'],['new'])
    def test_claim_only_change(self):
        self.after['claims'][1]['role']='required_repeat';self.assertIn('persona',self.run_review()['changed_claim_resources'])
    def test_duplicate_candidates_not_merge(self):
        self.after['resources']['copy']=copy.deepcopy(self.after['resources']['card']);r=self.run_review();self.assertEqual(r['after_inventory']['exact_duplicate_candidates'],[['card','copy']]);self.assertFalse(r['automatic_merge'])
    def test_duplicate_across_branch_excluded(self):
        self.after['resources']['copy']=copy.deepcopy(self.after['resources']['card']);self.after['resources']['copy']['branch']='alternate';self.assertEqual(self.run_review()['after_inventory']['exact_duplicate_candidates'],[])
    def test_stale_review_digest(self):
        r=request(self.before,self.after);change_rank(self.after);self.assertRaises(ValueError,compare,r)
    def test_stale_field_digest(self):
        self.after['resources']['world']['fields']['text']='changed';self.assertRaises(ValueError,self.run_review)
    def test_scope_identity_change(self):
        self.after['resources']['card']['branch']='alternate';self.assertEqual(self.run_review()['scope_or_kind_changes'],['card'])
    def test_cycle_does_not_loop(self):
        self.after['resources']['world']['requires']=['card'];self.assertEqual(self.run_review()['after_inventory']['cycle_or_downstream'],['book','card','world'])
    def test_no_mutation(self):
        change_rank(self.after);r=request(self.before,self.after);old=copy.deepcopy(r);out=compare(r);self.assertEqual(r,old);self.assertFalse(out['native_verified']);self.assertFalse(out['semantic_verified'])
    def test_invalid_coverage(self):
        r=request(self.before,self.after);r['inventory_complete']['after']=1;self.assertRaises(ValueError,compare,r)
    def test_partial_new_not_confirmed_addition(self):
        self.after['resources']['copy']=copy.deepcopy(self.after['resources']['card']);r=self.run_review(False);self.assertEqual(r['added'],[]);self.assertEqual(r['newly_supplied'],['copy'])
    def test_fact_review_old_projection_removed(self):
        change_rank(self.after);self.after['claims'].pop(1);self.after['profiles'][1]['active_claims']=[];self.assertIn('persona',self.run_review()['affected_resources'])
    def test_profiles_report_existing_budget_overflow(self):
        self.after['profiles'][0]['limit']=5;self.assertEqual(self.run_review()['after_audit']['profiles'][0]['budget'],'over')
    def test_claim_order_only_not_change(self):
        self.after['claims'].reverse();self.assertEqual(self.run_review()['affected_resources'],[])
    def test_removed_profile_is_review_item(self):
        self.after['profiles'].pop(1);self.assertEqual(self.run_review()['affected_profiles'],['independent'])
    def test_explicit_cross_scope_dependency_not_silently_ignored(self):
        self.before['resources']['other']['requires']=['world'];self.after=copy.deepcopy(self.before);change_rank(self.after);r=self.run_review();self.assertIn('alt',r['affected_profiles']);self.assertEqual(r['after_inventory']['cross_scope_dependencies'],[{'resource':'other','requires':'world'}])
    def test_competing_primaries_across_separate_profiles(self):
        self.after['claims'][1]['role']='primary';self.assertEqual(self.run_review()['after_inventory']['multiple_primary_candidates'][0]['resources'],['persona','world'])
