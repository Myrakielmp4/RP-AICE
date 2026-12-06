import copy,json,unittest
from pathlib import Path
from resource_coherence import audit,fingerprint
from editorial_revision import apply_revision
ROOT=Path(__file__).resolve().parents[1]/'templates/internal-review'
class EnsembleIntegration(unittest.TestCase):
    def load(self,name):return json.loads((ROOT/name).read_text())
    def test_explicit_overlap_only(self):
        g=self.load('resource-coherence.request.json.example');r=audit(g)
        self.assertEqual([(x['profile'],x['code']) for x in r['findings'] if x['code']=='conflicting_values'],[('explicit-review-overlap','conflicting_values')])
        self.assertTrue(all(x['total'] is None for x in r['profiles']));self.assertFalse(r['native_verified'])
    def test_source_bound_repair_and_reaudit(self):
        g=self.load('resource-coherence.request.json.example');baseline=copy.deepcopy(g);plan=self.load('coherence-revision.request.json.example');r=apply_revision(plan)
        self.assertEqual(r['issues_to_recheck'],['coherence-1']);self.assertFalse(r['semantic_verified'])
        g['resources']['candidate']['fields']=r['fields'];g['resources']['candidate']['sha256']=fingerprint(r['fields']);g['claims'][1]['quote']=g['claims'][0]['quote'];g['claims'][1]['value']=g['claims'][0]['value']
        self.assertEqual(g['resources']['primary'],baseline['resources']['primary']);self.assertEqual(g['resources']['alternate'],baseline['resources']['alternate'])
        report=audit(g);self.assertFalse(any(x['code']=='conflicting_values' for x in report['findings']));self.assertFalse(report['semantic_verified']);self.assertFalse(report['native_verified'])
