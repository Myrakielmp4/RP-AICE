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
    def test_manual_route_preserved(self):
        text=(ROOT/'rules/SCORING_PROFILES.md').read_text()
        self.assertIn('manual arithmetic',text)
        self.assertFalse((ROOT/'review_metrics.py').exists())
