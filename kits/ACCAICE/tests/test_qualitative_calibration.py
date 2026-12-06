import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
class CalibrationDocs(unittest.TestCase):
    def test_content_calibration(self):
        text=(ROOT/'rules/SCORING_PROFILES.md').read_text()
        for marker in ('## Content-type calibration','no complexity bonus','separate provisional rubric','### Severity anchors','### Worked contrasts'):
            self.assertIn(marker,text)
    def test_active_route(self):
        text=(ROOT/'rules/SCORING.md').read_text()
        self.assertIn('rules/SCORING_PROFILES.md',text)
        self.assertIn('clarified criteria',text)

from evidence_review import checklist, evidence_review

def fixture():
    return {'kind':'bot','scope':'synthetic/station','revision':'r1','features':['natural dialogue','opening'],'issues':[], 'checks':{c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic declaration: '+c['id']} for c in checklist('bot')['checks']}}

class CalibrationArithmetic(unittest.TestCase):
    def test_natural_behavior_required(self):
        for kind in ('bot','resource_set'):
            c={x['id']:x for x in checklist(kind)['checks']}['function.behavior']
            self.assertFalse(c['optional'])
            self.assertIn('natural narrative progression',c['question'])
    def test_no_complexity_bonus(self):
        p=fixture()
        for c in checklist('bot')['checks']:
            if c['optional']:
                p['checks'][c['id']]={'status':'not_applicable','reason':'Synthetic complete standalone brief omits optional feature'}
        self.assertEqual(evidence_review(p)['scorecard']['global_review_score'],100)
        q=fixture();q['features'].append('optional mechanics');q['revision']='r2'
        self.assertEqual(evidence_review(q)['scorecard']['global_review_score'],100)
        self.assertFalse(evidence_review(q,p)['scorecard']['progress']['comparable'])
    def test_unknown_behavior(self):
        p=fixture();p['checks']['function.behavior']={'status':'unknown'}
        self.assertIsNone(evidence_review(p)['scorecard']['global_review_score'])
    def test_major_agency_not_offset(self):
        p=fixture();p['features']+=['HUD','optional mechanics']
        p['issues']=[{'id':'agency','dimension':'function','check':'function.agency','severity':'major','status':'open','location':'synthetic opening','evidence':'You agree to leave.','correction':'Ask rather than decide.'}]
        score=evidence_review(p)['scorecard']
        self.assertEqual(score['dimensions']['function']['score'],85)
        self.assertEqual(score['global_review_score'],97)
