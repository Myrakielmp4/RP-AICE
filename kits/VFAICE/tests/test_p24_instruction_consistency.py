import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
class InstructionConsistency(unittest.TestCase):
    def test_numeric_score_requires_evidence(self):
        s=(ROOT/'rules/SCORING.md').read_text(encoding='utf-8')
        self.assertNotIn('A numeric score is required for each meaningful audit.',s)
        self.assertIn('If no applicable dimension has evidence, report unscored.',s)
    def test_report_does_not_require_global_score_for_partial_review(self):
        s=(ROOT/'rules/SCORING.md').read_text(encoding='utf-8')
        self.assertNotIn('global raw and strict scores (/100);',s)
        self.assertIn('global score only with complete supported coverage',s)
    def test_lore_removal_is_not_delivery_authorization(self):
        s=(ROOT/'rules/LOREBOOK_STRUCTURE.md').read_text(encoding='utf-8')
        self.assertIn('Explicit removal approval is not proof of conservation.',s)
