import unittest
from copy import deepcopy
from evidence_review import checklist, evidence_review
from review_metrics import WEIGHTS, DIMENSIONS

class EvidenceTests(unittest.TestCase):
    def plan(self, kind='resource_set', full=False):
        p={'kind':kind,'scope':'resource-A','revision':'r1','features':['opening-1','private-knowledge'],'checks':{},'issues':[]}
        if full:
            p['checks']={c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic fixture: inspection note'} for c in checklist(kind)['checks']}
        return p
    def issue(self):
        return dict(id='leak',dimension='function',severity='blocker',status='open',check='function.scope',evidence='Synthetic example: boundary violation in authored text',location='opening-1 turn 3',correction='Repair the boundary')
    def test_all_kinds(self):
        for k,w in WEIGHTS.items():
            self.assertEqual({c['dimension'] for c in checklist(k)['checks']},{d for d,n in zip(DIMENSIONS,w) if n})
    def test_empty(self):
        self.assertIsNone(evidence_review(self.plan())['scorecard']['strict_score'])
    def test_full(self):
        self.assertEqual(evidence_review(self.plan(full=True))['scorecard']['full_coverage'],100)
    def test_partial(self):
        p=self.plan();p['checks']['function.scope']={'status':'reviewed','basis':'editorial','evidence':'Boundary reviewed'}
        self.assertEqual(evidence_review(p)['scorecard']['dimensions']['function']['coverage'],'partial')
    def test_evidence_required(self):
        p=self.plan(full=True);p['checks']['function.scope']['evidence']=' '
        self.assertRaises(ValueError,evidence_review,p)
    def test_basis_required(self):
        p=self.plan(full=True);p['checks']['function.scope']['basis']='guess'
        self.assertRaises(ValueError,evidence_review,p)
    def test_unknown_check(self):
        p=self.plan();p['checks']['fake']={};self.assertRaises(ValueError,evidence_review,p)
    def test_no_native_certification(self):
        p=self.plan(full=True)
        for c in p['checks'].values():c['basis']='native_observed'
        self.assertFalse(evidence_review(p)['native_certification'])
    def test_required_boundary(self):
        p=self.plan(full=True);p['checks']['function.scope']={'status':'not_applicable','reason':'skip'}
        self.assertRaises(ValueError,evidence_review,p)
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
        a=self.plan(full=True);b=deepcopy(a);b['revision']='r2';b['checks']['function.scope']['basis']='native_observed';self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_same_revision(self):
        p=self.plan(full=True);self.assertRaises(ValueError,evidence_review,p,p)
    def test_no_mutation(self):
        p=self.plan(full=True);b=deepcopy(p);evidence_review(p);self.assertEqual(p,b)
    def test_cli(self):
        import subprocess,sys,json
        r=subprocess.run([sys.executable,'tool.py','evidence-review','templates/evidence-review.request.json'],capture_output=True,text=True,check=True)
        self.assertTrue(json.loads(r.stdout)['scorecard']['provisional'])

    def test_lore_audience(self):
        checks={c['id']:c for c in checklist('lorebook')['checks']}
        self.assertFalse(checks['function.audience']['optional'])
    def test_catalog_matches_cli(self):
        import subprocess,sys,json
        from pathlib import Path
        catalog=json.loads(Path('references/EVIDENCE_CHECKLIST.json').read_text())
        for kind in WEIGHTS:
            r=subprocess.run([sys.executable,'tool.py','review-checklist',kind],capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(r.stdout),catalog[kind])

    def test_fixed_requires_resolution_even_without_prior(self):
        p=self.plan(full=True);i=self.issue();i['status']='fixed';p['issues']=[i]
        self.assertRaises(ValueError,evidence_review,p)
        i['resolution_evidence']='Rechecked revised source'
        self.assertEqual(evidence_review(p)['scorecard']['strict_score'],100)

    def test_publication_review(self):
        for kind in ('bot','resource_set','avatar'):
            checks={c['id']:c for c in checklist(kind)['checks']}
            self.assertIn('maintenance.publication',checks)
    def test_no_native_claim_in_cli(self):
        import subprocess,sys,json
        r=subprocess.run([sys.executable,'tool.py','evidence-review','templates/evidence-review.request.json'],capture_output=True,text=True,check=True)
        self.assertFalse(json.loads(r.stdout)['native_verified'])

    def test_invalid_cli_plan(self):
        import subprocess,sys,json,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.json';p.write_text('{"plan": {}}')
            r=subprocess.run([sys.executable,'tool.py','evidence-review',str(p)],capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0)
            self.assertFalse(json.loads(r.stdout)['native_verified'])

    def test_platform_checks(self):
        expected = {'bot': ['compliance.studio_mapping', 'function.openings', 'function.lore_examples', 'intent.import_mapping', 'function.history_persona', 'context.aggregate', 'maintenance.studio_publication'], 'resource_set': ['compliance.studio_mapping', 'function.openings', 'function.lore_examples', 'intent.import_mapping', 'function.history_persona', 'context.aggregate', 'maintenance.studio_publication'], 'lorebook': ['function.lore_examples', 'intent.import_mapping', 'context.aggregate', 'function.mechanism_boundary'], 'script': ['function.mechanism_boundary'], 'avatar': ['maintenance.studio_publication']}
        for kind, keys in expected.items():
            with self.subTest(kind=kind):
                applicable={d for d,w in zip(DIMENSIONS,WEIGHTS[kind]) if w}
                self.assertTrue({k for k in keys if k.split('.')[0] in applicable} <= {c['id'] for c in checklist(kind)['checks']})
    def test_foreign_checks_absent(self):
        for kind in WEIGHTS:
            self.assertFalse({'function.literal_window','function.storage','function.macros'} & {c['id'] for c in checklist(kind)['checks']})
    def test_platform_check_optionality(self):
        expected = [('compliance.studio_mapping', ['bot', 'resource_set'], False), ('function.openings', ['bot', 'resource_set'], False), ('function.lore_examples', ['bot', 'lorebook', 'resource_set'], False), ('intent.import_mapping', ['bot', 'lorebook', 'resource_set'], True), ('function.history_persona', ['bot', 'resource_set'], True), ('context.aggregate', ['bot', 'lorebook', 'resource_set'], False), ('maintenance.studio_publication', ['bot', 'resource_set', 'avatar'], True), ('function.mechanism_boundary', ['script', 'lorebook'], False)]
        for key,kinds,optional in expected:
            for kind in kinds:
                rows={c['id']:c for c in checklist(kind)['checks']}
                if key in rows:self.assertEqual(rows[key]['optional'],optional)
    def test_optional_import(self):
        p=self.plan(full=True);p['checks']['intent.import']={'status':'not_applicable','reason':'Original content, no import'}
        self.assertEqual(evidence_review(p)['scorecard']['full_coverage'],100)
    def test_no_invented_runtime(self):
        for kind in WEIGHTS:
            self.assertNotIn('function.engine',{c['id'] for c in checklist(kind)['checks']})
    def test_feature_addition_blocks_comparison(self):
        a=self.plan(full=True);b=deepcopy(a);b['revision']='r2';b['features'].append('new-opening')
        self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_accepted_blocker_counts(self):
        p=self.plan(full=True);i=self.issue();i['status']='accepted';p['issues']=[i]
        self.assertLessEqual(evidence_review(p)['scorecard']['strict_score'],59)
    def test_missing_optional_reason(self):
        p=self.plan(full=True);p['checks']['intent.import']={'status':'not_applicable'}
        self.assertRaises(ValueError,evidence_review,p)

    def test_platform_required_check_missing_limits_coverage(self):
        p=self.plan('bot',full=True);p['checks'].pop('compliance.studio_mapping');r=evidence_review(p)
        self.assertIn('compliance.studio_mapping',r['unreviewed_checks'])
        self.assertLess(r['scorecard']['full_coverage'],100)
    def test_platform_required_check_cannot_be_excluded(self):
        p=self.plan('bot',full=True);p['checks']['compliance.studio_mapping']={'status':'not_applicable','reason':'not supplied'}
        self.assertRaises(ValueError,evidence_review,p)
