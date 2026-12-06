import unittest
from copy import deepcopy
from pathlib import Path
from SPAICE_CORE.evidence_review import checklist, evidence_review

KIND = 'companion'
ROOT = Path(__file__).resolve().parents[2]

def fixture():
    # Synthetic reviewer declarations for arithmetic only, not a native audit.
    return {'kind': KIND, 'scope': 'synthetic/harbor', 'revision': 'r1',
            'features': ['natural dialogue', 'opening'], 'issues': [],
            'checks': {c['id']: {'status': 'reviewed', 'basis': 'editorial',
                                 'evidence': 'Synthetic reviewed check: '+c['id']}
                       for c in checklist(KIND)['checks']}}

class QualitativeCalibration(unittest.TestCase):
    def test_natural_progression_is_required_not_mechanical(self):
        c = {x['id']: x for x in checklist(KIND)['checks']}
        self.assertFalse(c['function.behavior']['optional'])
        self.assertIn('natural narrative progression', c['function.behavior']['question'])
        for kind in (KIND, 'resource_set'):
            for x in checklist(kind)['checks']:
                if x['id']=='function.progression':
                    self.assertTrue(x['optional'])
                    self.assertIn('configured mechanics only', x['question'])
    def test_calibration_routes_and_severity_anchors(self):
        text = (ROOT/'rules/SCORING.md').read_text()
        for marker in ('## Content-type calibration', '### Severity anchors', '### Worked contrasts', 'no complexity bonus', 'separate provisional rubric', 'not a native observation'):
            self.assertIn(marker,text)
    def test_solo_no_mechanics_not_penalized(self):
        a=fixture()
        for c in checklist(KIND)['checks']:
            if c['optional']:
                a['checks'][c['id']]={'status':'not_applicable','reason':'Synthetic solo brief and complete fixture contain no such feature'}
        score=evidence_review(a)['scorecard']
        self.assertEqual(score['full_coverage'],100)
        self.assertEqual(score['global_review_score'],100)
        b=fixture();b['features'].append('optional mechanics')
        self.assertEqual(evidence_review(b)['scorecard']['global_review_score'],100)
        b['revision']='r2'
        self.assertFalse(evidence_review(b,a)['scorecard']['progress']['comparable'])
    def test_unknown_natural_behavior_not_a_pass(self):
        p=fixture();p['checks']['function.behavior']={'status':'unknown'}
        score=evidence_review(p)['scorecard']
        self.assertIsNone(score['global_review_score'])
        self.assertEqual(score['dimensions']['function']['coverage'],'partial')
    def test_confirmed_agency_defect_not_offset_by_feature_count(self):
        p=fixture();p['features']+=['relationship meter','HUD']
        p['issues']=[{'id':'agency-1','check':'function.agency','dimension':'function','severity':'major','status':'open','location':'synthetic opening','evidence':'You agree to leave.','correction':'Ask rather than decide.'}]
        score=evidence_review(p)['scorecard']
        self.assertEqual(score['dimensions']['function']['score'],85)
        self.assertEqual(score['global_review_score'],97)
