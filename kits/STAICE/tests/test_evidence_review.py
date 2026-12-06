import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from STAICE_CORE.evidence_review import checklist,evidence_review
from STAICE_CORE.review_metrics import WEIGHTS


def plan(kind='bot'):
    return {'kind':kind,'scope':'fixture/card-A','revision':'r1','features':['greeting','canon'], 'checks':{},'issues':[]}


def observed(p,key,basis='editorial'):
    p['checks'][key]={'status':'reviewed','basis':basis,'evidence':'fixture: field or recorded test result'}


def finding():
    return {'id':'agency-1','check':'function.agency','dimension':'function','severity':'major','status':'open','location':'data.first_mes','evidence':'Greeting chooses for player','correction':'Stop before the player reacts'}

class EvidenceReviewTests(unittest.TestCase):
    def test_checklists_cover_applicable_dimensions(self):
        for kind in WEIGHTS:
            with self.subTest(kind=kind):
                checks=checklist(kind)['checks']
                self.assertEqual(len(checks),len({x['id'] for x in checks}))
                self.assertEqual({x['dimension'] for x in checks},{d for d,w in zip(('compliance','intent','function','context','maintenance','presentation'),WEIGHTS[kind]) if w})
    def test_platform_specific_checks(self):
        self.assertIn('function.automation',{x['id'] for x in checklist('script')['checks']})
        self.assertIn('function.activation',{x['id'] for x in checklist('lorebook')['checks']})
        self.assertIn('context.prompt_stack',{x['id'] for x in checklist('resource_set')['checks']})
    def test_empty_unknown_not_perfect(self):
        r=evidence_review(plan());self.assertIsNone(r['scorecard']['strict_score']);self.assertEqual(r['scorecard']['reviewed_coverage'],0)
        self.assertFalse(r['native_certification'])
    def test_partial_and_confirmed_issue(self):
        p=plan();observed(p,'function.agency');p['issues']=[finding()];r=evidence_review(p)
        self.assertEqual(r['scorecard']['dimensions']['function']['coverage'],'partial');self.assertEqual(r['scorecard']['strict_score'],85);self.assertEqual(r['scorecard']['full_coverage'],0)
    def test_review_requires_provenance(self):
        p=plan();p['checks']['function.agency']={'status':'reviewed','basis':'editorial'}
        with self.assertRaises(ValueError):evidence_review(p)
    def test_mandatory_cannot_be_excluded(self):
        p=plan();p['checks']['function.agency']={'status':'not_applicable','reason':'not needed'}
        with self.assertRaises(ValueError):evidence_review(p)
    def test_optional_reason_and_coverage(self):
        p=plan();p['checks']['function.group']={'status':'not_applicable','reason':'solo-only'}
        for c in checklist('bot')['checks']:
            if c['dimension']=='function' and c['id']!='function.group':observed(p,c['id'])
        r=evidence_review(p);self.assertEqual(r['scorecard']['full_coverage'],20)
    def test_issue_requires_matching_reviewed_check(self):
        p=plan();p['issues']=[finding()]
        with self.assertRaises(ValueError):evidence_review(p)
        observed(p,'function.agency');p['issues'][0]['dimension']='intent'
        with self.assertRaises(ValueError):evidence_review(p)
    def test_issue_cannot_disappear(self):
        p=plan();observed(p,'function.agency');p['issues']=[finding()];q=copy.deepcopy(p);q['revision']='r2';q['issues']=[]
        with self.assertRaises(ValueError):evidence_review(q,p)
    def test_fixed_requires_resolution(self):
        p=plan();observed(p,'function.agency');p['issues']=[finding()];q=copy.deepcopy(p);q['revision']='r2';q['issues'][0]['status']='fixed'
        with self.assertRaises(ValueError):evidence_review(q,p)
        q['issues'][0]['resolution_evidence']='Revised opening inspected; no player action';self.assertEqual(evidence_review(q,p)['scorecard']['strict_score'],100)
    def test_feature_change_blocks_delta(self):
        p=plan();q=copy.deepcopy(p);q['revision']='r2';q['features'].remove('canon');r=evidence_review(q,p)
        self.assertEqual(r['removed_features'],['canon']);self.assertFalse(r['scorecard']['progress']['comparable'])
    def test_evidence_basis_change_blocks_delta(self):
        p=plan();observed(p,'function.agency');q=copy.deepcopy(p);q['revision']='r2';observed(q,'function.agency','native_observed')
        self.assertFalse(evidence_review(q,p)['scorecard']['progress']['comparable'])
    def test_exclusion_reason_change_blocks_delta(self):
        p=plan();p['checks']['function.group']={'status':'not_applicable','reason':'solo-only'};q=copy.deepcopy(p);q['revision']='r2';q['checks']['function.group']['reason']='group not selected'
        self.assertFalse(evidence_review(q,p)['scorecard']['progress']['comparable'])
    def test_full_comparable_delta(self):
        p=plan();[observed(p,c['id']) for c in checklist('bot')['checks']];p['issues']=[finding()];q=copy.deepcopy(p);q['revision']='r2';q['issues'][0].update(status='fixed',resolution_evidence='Revised opening reviewed')
        r=evidence_review(q,p);self.assertEqual(r['scorecard']['progress']['strict_delta'],3.0)
    def test_reject_malformed_check_status(self):
        p=plan();p['checks']['function.agency']={'status':[]}
        with self.assertRaises(ValueError):evidence_review(p)
    def test_cli(self):
        r=subprocess.run([sys.executable,'staice.py','review-checklist','lorebook'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['kind'],'lorebook')
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'p.json';f.write_text(json.dumps(plan()));r=subprocess.run([sys.executable,'staice.py','evidence-review',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertIsNone(json.loads(r.stdout)['scorecard']['raw_score'])
    def test_unknown_check_and_nonunique_features(self):
        p=plan();p['checks']['function.fake']={'status':'unknown'}
        with self.assertRaises(ValueError):evidence_review(p)
        p=plan();p['features']=['canon','canon']
        with self.assertRaises(ValueError):evidence_review(p)
