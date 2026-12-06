import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from SPAICE_CORE.evidence_review import checklist, evidence_review
from SPAICE_CORE.review_metrics import WEIGHTS


def worksheet(kind='companion', full=True):
    return {'kind':kind,'scope':'fixture','revision':'r1','features':['f1'],
            'checks':{c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic fixture: examined '+c['id']} for c in checklist(kind)['checks']} if full else {},'issues':[]}

def defect(check='function.agency'):
    return {'id':'agency-1','check':check,'dimension':check.split('.')[0],'severity':'major','status':'open','evidence':'Greeting assigns a choice','location':'greeting','correction':'Leave choice open'}

class EvidenceReviewTests(unittest.TestCase):
    def test_all_eight_kinds_have_full_coverage(self):
        self.assertEqual(len(WEIGHTS),8)
        for k in WEIGHTS:
            with self.subTest(kind=k):
                s=evidence_review(worksheet(k))['scorecard'];self.assertEqual(s['full_coverage'],100);self.assertEqual(s['raw_score'],100)
    def test_empty_is_unscored(self):
        r=evidence_review(worksheet(full=False));self.assertIsNone(r['scorecard']['raw_score']);self.assertEqual(r['scorecard']['reviewed_coverage'],0)
    def test_partial(self):
        p=worksheet(full=False);p['checks']['function.agency']={'status':'reviewed','basis':'editorial','evidence':'Checked greeting'}
        s=evidence_review(p)['scorecard'];self.assertEqual(s['reviewed_coverage'],20);self.assertEqual(s['full_coverage'],0)
    def test_defect_weight(self):
        p=worksheet();p['issues']=[defect()];self.assertEqual(evidence_review(p)['scorecard']['raw_score'],97)
    def test_unreviewed_cannot_have_confirmed_defect(self):
        p=worksheet(full=False);p['issues']=[defect()];self.assertRaises(ValueError,evidence_review,p)
    def test_wrong_dimension(self):
        p=worksheet();p['issues']=[{**defect(),'dimension':'intent'}];self.assertRaises(ValueError,evidence_review,p)
    def test_missing_evidence(self):
        p=worksheet();p['checks']['function.agency']['evidence']=' ';self.assertRaises(ValueError,evidence_review,p)
    def test_mandatory_exclusion_rejected(self):
        p=worksheet();p['checks']['function.agency']={'status':'not_applicable','reason':'not wanted'};self.assertRaises(ValueError,evidence_review,p)
    def test_optional_reason_required(self):
        p=worksheet();p['checks']['maintenance.links']={'status':'not_applicable'};self.assertRaises(ValueError,evidence_review,p)
    def test_optional_reason_accepted(self):
        p=worksheet();p['checks']['maintenance.links']={'status':'not_applicable','reason':'No external references'};self.assertEqual(evidence_review(p)['scorecard']['full_coverage'],100)
    def test_unresolved_issue_cannot_disappear(self):
        a=worksheet();a['issues']=[defect()];b=worksheet();b['revision']='r2';self.assertRaises(ValueError,evidence_review,b,a)
    def test_verified_fix_comparable(self):
        a=worksheet();a['issues']=[defect()];b=copy.deepcopy(a);b['revision']='r2';b['issues'][0].update(status='fixed',resolution_evidence='Re-read revised greeting: choice left open');self.assertEqual(evidence_review(b,a)['scorecard']['progress']['strict_delta'],3)
    def test_feature_change_blocks_comparison(self):
        a=worksheet();b=copy.deepcopy(a);b.update(revision='r2',features=[]);r=evidence_review(b,a);self.assertEqual(r['removed_features'],['f1']);self.assertFalse(r['scorecard']['progress']['comparable'])
    def test_basis_change_blocks_comparison(self):
        a=worksheet();b=copy.deepcopy(a);b['revision']='r2';b['checks']['function.agency']['basis']='native_observed';self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_native_claim_not_certification(self):
        p=worksheet();p['checks']['function.agency']['basis']='native_observed';self.assertFalse(evidence_review(p)['native_certification'])
    def test_invalid_status_and_check_type(self):
        p=worksheet();p['issues']=[{**defect(),'status':[]}];self.assertRaises(ValueError,evidence_review,p)
        p['issues']=[{**defect(),'check':[]}];self.assertRaises(ValueError,evidence_review,p)
    def test_specific_saucepan_checks(self):
        for k,required in {'playbook':{'function.state','function.rules','function.cost','function.runtime'},'lorebook':{'function.retrieval','function.interpretation'},'resource_set':{'function.ownership','context.aggregate'},'collection':{'function.references'},'post':{'function.claims'},'prompt':{'function.instructions'}}.items():
            self.assertTrue(required <= {x['id'] for x in checklist(k)['checks']})
    def test_cli(self):
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'review.json';p.write_text(json.dumps({'plan':worksheet(full=False)}))
            r=subprocess.run([sys.executable,str(root/'spaice.py'),'evidence-review',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'unscored')
            r=subprocess.run([sys.executable,str(root/'spaice.py'),'review-checklist','playbook'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['kind'],'playbook')
