import unittest
from copy import deepcopy
from evidence_review import checklist, evidence_review
from review_metrics import WEIGHTS, DIMENSIONS

class EvidenceTests(unittest.TestCase):
    def plan(self, kind='resource_set', full=False):
        p={'kind':kind,'scope':'scene-A','revision':'r1','features':['episode-1','private-knowledge'],'checks':{},'issues':[]}
        if full:
            p['checks']={c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic fixture: inspection note'} for c in checklist(kind)['checks']}
        return p
    def issue(self):
        return dict(id='leak',dimension='function',severity='blocker',status='open',check='function.audience',evidence='NPC knows an unshared fact',location='episode-1 turn 3',correction='Restrict knowledge')
    def test_all_kinds(self):
        for k,w in WEIGHTS.items():
            self.assertEqual({c['dimension'] for c in checklist(k)['checks']},{d for d,n in zip(DIMENSIONS,w) if n})
    def test_platform_checks(self):
        keys={c['id'] for c in checklist('resource_set')['checks']}
        self.assertTrue({'function.audience','function.episodes','function.pins','function.tracked_states','context.aggregate'} <= keys)
    def test_empty(self):
        self.assertIsNone(evidence_review(self.plan())['scorecard']['strict_score'])
    def test_full(self):
        self.assertEqual(evidence_review(self.plan(full=True))['scorecard']['full_coverage'],100)
    def test_partial(self):
        p=self.plan();p['checks']['function.audience']={'status':'reviewed','basis':'editorial','evidence':'Audience reviewed'}
        self.assertEqual(evidence_review(p)['scorecard']['dimensions']['function']['coverage'],'partial')
    def test_evidence_required(self):
        p=self.plan(full=True);p['checks']['function.audience']['evidence']=' '
        self.assertRaises(ValueError,evidence_review,p)
    def test_basis_required(self):
        p=self.plan(full=True);p['checks']['function.audience']['basis']='guess'
        self.assertRaises(ValueError,evidence_review,p)
    def test_unknown_check(self):
        p=self.plan();p['checks']['fake']={};self.assertRaises(ValueError,evidence_review,p)
    def test_no_native_certification(self):
        p=self.plan(full=True)
        for c in p['checks'].values():c['basis']='native_observed'
        self.assertFalse(evidence_review(p)['native_certification'])
    def test_required_audience(self):
        p=self.plan(full=True);p['checks']['function.audience']={'status':'not_applicable','reason':'skip'}
        self.assertRaises(ValueError,evidence_review,p)
    def test_optional_pins(self):
        p=self.plan(full=True);p['checks']['function.pins']={'status':'not_applicable','reason':'No pins requested'}
        self.assertEqual(evidence_review(p)['scorecard']['full_coverage'],100)
    def test_blocker(self):
        p=self.plan(full=True);p['issues']=[self.issue()];r=evidence_review(p)['scorecard'];self.assertEqual(r['status'],'blocked');self.assertLessEqual(r['strict_score'],59)
    def test_confirmed_requires_review(self):
        p=self.plan();p['issues']=[self.issue()];self.assertRaises(ValueError,evidence_review,p)
    def test_mismatch(self):
        p=self.plan(full=True);i=self.issue();i['dimension']='context';p['issues']=[i];self.assertRaises(ValueError,evidence_review,p)
    def test_no_disappearing(self):
        a=self.plan(full=True);a['issues']=[self.issue()];b=self.plan(full=True);b['revision']='r2';self.assertRaises(ValueError,evidence_review,b,a)
    def test_resolved(self):
        a=self.plan(full=True);a['issues']=[self.issue()];b=deepcopy(a);b['revision']='r2';b['issues'][0].update(status='fixed',resolution_evidence='Revised sample no longer discloses fact');r=evidence_review(b,a);self.assertTrue(r['scorecard']['progress']['comparable']);self.assertEqual(r['scorecard']['strict_score'],100)
    def test_changed_features(self):
        a=self.plan(full=True);b=deepcopy(a);b['revision']='r2';b['features'].pop();r=evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable']);self.assertEqual(r['removed_features'],['private-knowledge'])
    def test_changed_basis(self):
        a=self.plan(full=True);b=deepcopy(a);b['revision']='r2';b['checks']['function.audience']['basis']='native_observed';self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_same_revision(self):
        p=self.plan(full=True);self.assertRaises(ValueError,evidence_review,p,p)
    def test_no_mutation(self):
        p=self.plan(full=True);b=deepcopy(p);evidence_review(p);self.assertEqual(p,b)
    def test_cli(self):
        import subprocess,sys,json
        r=subprocess.run([sys.executable,'tool.py','evidence-review','templates/evidence-review.request.json'],capture_output=True,text=True,check=True)
        self.assertTrue(json.loads(r.stdout)['scorecard']['provisional'])
