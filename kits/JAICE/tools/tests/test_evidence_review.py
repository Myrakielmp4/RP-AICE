import unittest
from copy import deepcopy
from JAICE_CORE.evidence_review import checklist, evidence_review
from JAICE_CORE.review_metrics import WEIGHTS

class EvidenceReviewTests(unittest.TestCase):
    def plan(self, kind='bot'):
        return {'kind':kind,'scope':'demo','revision':'r1','features':['opening'], 'checks':{},'issues':[]}
    def full(self,kind='bot'):
        p=self.plan(kind)
        p['checks']={c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic review note'} for c in checklist(kind)['checks']}
        return p
    def issue(self, status='open'):
        return {'id':'root-1','dimension':'function','severity':'major','status':status,'check':'function.agency','evidence':'Opening assigns a decision','location':'greeting','correction':'Leave decision open'}
    def test_all_kinds(self):
        for k in WEIGHTS:
            with self.subTest(k=k):
                c=checklist(k)['checks'];self.assertEqual({x['dimension'] for x in c},{d for d,w in zip(('compliance','intent','function','context','maintenance','presentation'),WEIGHTS[k]) if w})
    def test_existing_kinds_unchanged(self): self.assertEqual(set(WEIGHTS),{'bot','script','lorebook','avatar','resource_set'})
    def test_empty_unscored(self): self.assertIsNone(evidence_review(self.plan())['scorecard']['strict_score'])
    def test_full(self): self.assertEqual(evidence_review(self.full())['scorecard']['full_coverage'],100)
    def test_partial(self):
        p=self.plan();p['checks']['function.agency']={'status':'reviewed','basis':'editorial','evidence':'Opening reviewed'}
        r=evidence_review(p);self.assertEqual(r['scorecard']['dimensions']['function']['coverage'],'partial');self.assertTrue(r['scorecard']['provisional'])
    def test_unknown_check(self):
        p=self.plan();p['checks']['bad']={};self.assertRaises(ValueError,evidence_review,p)
    def test_evidence_required(self):
        p=self.full();p['checks']['function.agency']['evidence']=' ';self.assertRaises(ValueError,evidence_review,p)
    def test_bad_basis(self):
        p=self.full();p['checks']['function.agency']['basis']='guess';self.assertRaises(ValueError,evidence_review,p)
    def test_na_reason(self):
        p=self.full();p['checks']['function.agency']={'status':'not_applicable'};self.assertRaises(ValueError,evidence_review,p)
    def test_required_na(self):
        p=self.full();p['checks']['function.agency']={'status':'not_applicable','reason':'skip'};self.assertRaises(ValueError,evidence_review,p)
    def test_optional_na(self):
        p=self.full();p['checks']['function.progression']={'status':'not_applicable','reason':'No progression mechanic requested'};self.assertEqual(evidence_review(p)['scorecard']['full_coverage'],100)
    def test_issue(self):
        p=self.full();p['issues']=[self.issue()];self.assertEqual(evidence_review(p)['scorecard']['dimensions']['function']['score'],85)
    def test_issue_unknown(self):
        p=self.plan();p['issues']=[self.issue()];self.assertRaises(ValueError,evidence_review,p)
    def test_issue_mismatch(self):
        p=self.full();i=self.issue();i['dimension']='context';p['issues']=[i];self.assertRaises(ValueError,evidence_review,p)
    def test_issue_evidence(self):
        p=self.full();i=self.issue();del i['evidence'];p['issues']=[i];self.assertRaises(ValueError,evidence_review,p)
    def test_compare(self):
        a=self.full();a['issues']=[self.issue()];b=deepcopy(a);b['revision']='r2';b['issues'][0].update(status='fixed',resolution_evidence='Revised opening inspected');r=evidence_review(b,a);self.assertTrue(r['scorecard']['progress']['comparable']);self.assertEqual(r['scorecard']['progress']['strict_delta'],3.0)
    def test_no_disappearing(self):
        a=self.full();a['issues']=[self.issue()];b=self.full();b['revision']='r2';self.assertRaises(ValueError,evidence_review,b,a)
    def test_features_change(self):
        a=self.full();b=deepcopy(a);b['revision']='r2';b['features']=[];r=evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable']);self.assertEqual(r['removed_features'],['opening'])
    def test_na_change(self):
        a=self.full();b=deepcopy(a);b['revision']='r2';b['checks']['function.progression']={'status':'not_applicable','reason':'Not requested'};self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_basis_change(self):
        a=self.full();b=deepcopy(a);b['revision']='r2';b['checks']['function.agency']['basis']='native_observed';self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_no_mutation(self):
        p=self.full();before=deepcopy(p);evidence_review(p);self.assertEqual(p,before)
    def test_duplicate_features(self):
        p=self.full();p['features']*=2;self.assertRaises(ValueError,evidence_review,p)
    def test_wrong_scope(self):
        a=self.full();b=deepcopy(a);b['scope']='other';self.assertRaises(ValueError,evidence_review,b,a)
    def test_same_revision(self):
        a=self.full();self.assertRaises(ValueError,evidence_review,a,a)
    def test_unverified_not_penalty(self):
        p=self.plan();p['issues']=[self.issue('unverified')];self.assertIsNone(evidence_review(p)['scorecard']['strict_score'])
    def test_cli_catalog(self):
        import subprocess,sys,json
        p=subprocess.run([sys.executable,'jaice.py','review-checklist','bot'],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),checklist('bot'))
    def test_cli_example(self):
        import subprocess,sys,json
        p=subprocess.run([sys.executable,'jaice.py','evidence-review','templates/internal-review/evidence-review.request.json.example'],capture_output=True,text=True,check=True)
        self.assertTrue(json.loads(p.stdout)['scorecard']['provisional'])
    def test_avatar_no_context_or_function(self):
        r=evidence_review(self.full('avatar'))['scorecard'];self.assertEqual(r['dimensions']['context']['coverage'],'not_applicable');self.assertEqual(r['full_coverage'],100)
    def test_fixed_requires_resolution_even_without_previous(self):
        p=self.full();p['issues']=[self.issue('fixed')];self.assertRaises(ValueError,evidence_review,p)
    def test_check_changed_suppresses_delta(self):
        a=self.full();a['issues']=[self.issue()];b=deepcopy(a);b['revision']='r2';b['issues'][0].update(check='function.behavior',status='fixed',resolution_evidence='Revised passage inspected');r=evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable'])
    def test_reviewed_evidence_is_not_certification(self):
        p=self.full();r=evidence_review(p);self.assertFalse(r['native_certification']);self.assertFalse(r['free_release_certified'])
    def test_bot_policy_and_free_review_questions(self):
        ids={c['id'] for c in checklist('bot')['checks']};self.assertTrue({'compliance.policy','compliance.free_access','function.agency','function.behavior','presentation.voice'} <= ids)
    def test_script_native_contract(self):
        ids={c['id'] for c in checklist('script')['checks']};self.assertTrue({'function.contract','function.state','context.injection','maintenance.execution'} <= ids)
