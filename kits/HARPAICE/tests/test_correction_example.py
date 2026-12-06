import json, unittest
from pathlib import Path
from editorial_revision import apply_revision

class CorrectionExample(unittest.TestCase):
    def test_platform_example(self):
        plan=json.loads((Path(__file__).resolve().parents[1]/'templates/editorial-correction.request.json.example').read_text())
        result=apply_revision(plan);self.assertEqual(result['changed_fields'],[plan['edits'][0]['field']]);self.assertEqual(result['issues_to_recheck'],['opening-agency-1']);self.assertFalse(result['native_verified'])
        for field in plan['fields']:
            if field not in result['changed_fields']: self.assertEqual(result['fields'][field],plan['fields'][field])
    def test_manual_candidate_not_certification(self):
        plan=json.loads((Path(__file__).resolve().parents[1]/'templates/editorial-correction.request.json.example').read_text())
        result=apply_revision(plan)
        self.assertEqual(result['status'],'candidate_requires_review')
        self.assertFalse(result['semantic_verified'])
        self.assertFalse(result['native_verified'])
        self.assertNotIn('score',result)
