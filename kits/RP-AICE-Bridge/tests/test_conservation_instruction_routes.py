"""Regression: candidate acknowledgement never authorizes material source loss."""
from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[1]
class ConservationInstructionRoutes(unittest.TestCase):
    def test_no_legacy_loss_authorization(self):
        forbidden = {'PROJECT_INSTRUCTIONS.txt': 'obtain genuine approval for material losses', 'references/AGNAI_CHARACTERS.md': 'obtain genuine authorization before dropping material fields', 'references/MIGRATION_LEDGER.md': 'Request genuine creator approval for material losses', 'references/PRIMARY_LORE_ROUTES.md': 'Every material loss requires genuine editorial resolution and appropriate user approval'}
        for path, phrase in forbidden.items():
            with self.subTest(path=path):
                self.assertNotIn(phrase, (ROOT / path).read_text(encoding='utf-8'))
    def test_routes_explicitly_block_material_loss(self):
        for path in ('PROJECT_INSTRUCTIONS.txt', 'references/AGNAI_CHARACTERS.md', 'references/MIGRATION_LEDGER.md', 'references/PRIMARY_LORE_ROUTES.md', 'references/DYNAMIC_MAPPING.md'):
            with self.subTest(path=path):
                self.assertIn('material loss blocks replacement', (ROOT / path).read_text(encoding='utf-8').lower())
