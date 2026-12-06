import json, unittest
from pathlib import Path
from editorial_revision import apply_revision
from review_metrics import scorecard

class CorrectionExample(unittest.TestCase):
    def test_platform_example(self):
        plan=json.loads((Path(__file__).resolve().parents[1]/'templates/editorial-correction.request.json.example').read_text())
        result=apply_revision(plan);self.assertEqual(result['changed_fields'],[plan['edits'][0]['field']]);self.assertEqual(result['issues_to_recheck'],['opening-agency-1']);self.assertFalse(result['native_verified'])
        for field in plan['fields']:
            if field not in result['changed_fields']: self.assertEqual(result['fields'][field],plan['fields'][field])
    def test_partial_score_not_full_certification(self):
        old=scorecard('bot',{'function':'partial'},[{'id':'opening-agency-1','dimension':'function','severity':'major','status':'open'}],scope='synthetic')
        new=scorecard('bot',{'function':'partial'},[{'id':'opening-agency-1','dimension':'function','severity':'major','status':'fixed','resolution_evidence':'Editorial reinspection of synthetic opening only.'}],scope='synthetic',previous=old)
        self.assertEqual(old['dimensions']['function']['score'],85);self.assertEqual(new['dimensions']['function']['score'],100);self.assertTrue(new['provisional']);self.assertFalse(new['progress']['comparable'])
