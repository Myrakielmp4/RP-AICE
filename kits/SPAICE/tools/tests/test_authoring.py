import unittest
from SPAICE_CORE.authoring import lint_chapter, review_memory

class AuthoringTests(unittest.TestCase):
    def test_valid_multiline_chunk(self):
        self.assertEqual(lint_chapter('## Harbor\nHook: dock\nNote: The keeper checks passes.\n---\n## Market\nHook: stalls\nNote: Vendors bargain.')['findings'], [])
    def test_blank_separates_header_from_body(self):
        self.assertIn('ORPHAN_HEADER', {x['rule'] for x in lint_chapter('## Harbor\n\nHook: dock\nNote: Check passes.')['findings']})
    def test_fragment_starts_with_label(self):
        self.assertIn('ORPHAN_LABEL', {x['rule'] for x in lint_chapter('## Harbor\nHook: dock\n\nLimit: Do not reveal.')['findings']})
    def test_plain_fact_is_allowed(self):
        self.assertEqual(lint_chapter('The bridge opens at dawn.')['findings'], [])
    def test_code_fence_warns(self):
        self.assertIn('CODE_FENCE', {x['rule'] for x in lint_chapter('```text\nhello\n```')['findings']})
    def test_crlf(self):
        self.assertEqual(lint_chapter('A\r\n\r\nB')['chunks_estimate'],2)
    def test_mode_a_no_cluster(self):
        self.assertFalse(review_memory({'mode':'A','entries':[{'layer':'cluster','state':'ACTIVE','action':'KEEP'}]})['structure_ok'])
    def test_mode_c_cluster(self):
        self.assertTrue(review_memory({'mode':'C','entries':[{'layer':'cluster','state':'ACTIVE','action':'KEEP'}]})['structure_ok'])
    def test_compact_only_soft_dormant(self):
        self.assertFalse(review_memory({'mode':'A','entries':[{'layer':'compact','state':'ACTIVE','action':'KEEP'}]})['structure_ok'])
    def test_compact_no_tint(self):
        self.assertFalse(review_memory({'mode':'A','entries':[{'layer':'compact','state':'SOFT','action':'KEEP','flags':['TINTED']}]})['structure_ok'])
    def test_bad_state_action(self):
        self.assertFalse(review_memory({'mode':'C','entries':[{'layer':'fact','state':'KEEP','action':'ACTIVE'}]})['structure_ok'])
    def test_cut_without_state(self):
        self.assertTrue(review_memory({'mode':'A','entries':[{'layer':'cut','state':'—','action':'CUT'}]})['structure_ok'])
    def test_invalid_entry_type(self):
        self.assertFalse(review_memory({'mode':'E','entries':[None]})['structure_ok'])
    def test_fact_only(self):
        self.assertTrue(review_memory({'mode':'A','entries':[{'layer':'fact','state':'—','action':'FACT-ONLY'}]})['structure_ok'])
    def test_verify_does_not_compose(self):
        self.assertFalse(review_memory({'mode':'E','compose':True,'entries':[]})['structure_ok'])
