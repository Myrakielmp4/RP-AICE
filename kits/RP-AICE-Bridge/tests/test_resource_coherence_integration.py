import json, unittest
from pathlib import Path
from resource_coherence import audit
from editorial_revision import apply_revision

ROOT=Path(__file__).resolve().parents[1]
class ResourceCoherenceIntegration(unittest.TestCase):
    def test_graph_example(self):
        r=audit(json.loads((ROOT/'templates/internal-review/resource-coherence.request.json.example').read_text()))
        self.assertEqual([x['code'] for x in r['findings']].count('conflicting_values'),1)
        self.assertTrue(all(x['total'] is None for x in r['profiles']))
    def test_edit_example(self):
        plan=json.loads((ROOT/'templates/internal-review/editorial-correction.request.json.example').read_text())
        result=apply_revision(plan)
        self.assertEqual(result['issues_to_recheck'],['agency-1'])
        self.assertFalse(result['semantic_verified'])
        self.assertEqual(len(result['changed_fields']),1)
