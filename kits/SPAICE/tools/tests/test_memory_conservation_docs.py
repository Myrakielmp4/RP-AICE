import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class MemoryConservationDocumentation(unittest.TestCase):
    def test_compact_template_does_not_authorize_losing_formation_or_uncertainty(self):
        text = (ROOT / 'templates/memory/editor.md').read_text()
        self.assertNotIn('omit formation, tint and unresolved lines', text)
        self.assertIn('formation, tint and unresolved information', text)
        self.assertIn('equivalent availability', text)
    def test_low_priority_does_not_authorize_entry_removal(self):
        text = (ROOT / 'templates/authoring/memory-workbench.md').read_text()
        self.assertNotIn('Prefer removal of an entire explicitly lower-priority entry', text)
        self.assertIn('Low priority alone never authorizes removal', text)
    def test_triage_labels_are_not_release_authorization(self):
        text = (ROOT / 'skills/behavioral-memory.md').read_text()
        self.assertIn('CUT and FACT-ONLY are proposals', text)
        self.assertIn('skills/INFORMATION_CONSERVATION.md', text)
    def test_projection_is_not_full_retention(self):
        text = (ROOT / 'references/MEMORY_LEDGER.md').read_text()
        self.assertIn('omitted_ids', text)
        self.assertIn('archive-only retention is not active delivery', text)
        self.assertIn('blocks replacement', text)
