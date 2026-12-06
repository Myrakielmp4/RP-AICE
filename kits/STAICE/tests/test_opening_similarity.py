import unittest
from opening_similarity import compare_openings

class OpeningSimilarity(unittest.TestCase):
    def test_normalized_duplicate(self):
        x=compare_openings([('a','normal','  Café  opens.'),('b','normal','CAFE\u0301 opens.')]);self.assertTrue(x['pairs'][0]['normalized_duplicate']);self.assertFalse(x['pairs'][0]['raw_duplicate'])
    def test_near_duplicate(self):
        x=compare_openings([('a','normal','The lantern flickers while Mara watches the silent harbor.'),('b','normal','The lantern flickers while Mara watches the quiet harbor.')]);self.assertFalse(x['pairs'][0]['normalized_duplicate']);self.assertGreaterEqual(x['pairs'][0]['similarity'],.82)
    def test_different(self):
        self.assertEqual(compare_openings([('a','normal','A lantern burns.'),('b','normal','Snow falls.')])['pairs'],[])
    def test_prefix_not_full_duplicate(self):
        x=compare_openings([('a','normal','a'*2500+'x'),('b','normal','a'*2500+'y')]);self.assertTrue(x['pairs'][0]['prefix_truncated']);self.assertFalse(x['pairs'][0]['normalized_duplicate'])
    def test_scope_and_empty(self):
        x=compare_openings([('a','normal',''),('b','group',''),('c','normal','Bell rings.'),('d','group','Bell rings.')]);self.assertEqual(x['empty_paths'],['a','b']);self.assertEqual(len(x['pairs']),1);self.assertFalse(x['pairs'][0]['same_scope'])
    def test_duplicate_path_rejected(self):
        with self.assertRaises(ValueError):compare_openings([('a','normal','hello'),('a','group','world')])
    def test_excess_count(self):
        x=compare_openings([(str(i),'normal','x') for i in range(101)]);self.assertFalse(x['complete']);self.assertEqual(x['pairs'],[])
    def test_report_cap(self):
        x=compare_openings([(str(i),'normal','same') for i in range(12)]);self.assertEqual(x['pairs_total'],66);self.assertEqual(len(x['pairs']),40);self.assertFalse(x['automatic_narrative_approval'])
    def test_no_text_leak(self):
        x=compare_openings([('a','normal','secret-value-xyz'),('b','normal','secret-value-xyz')]);self.assertNotIn('secret-value-xyz',str(x))

class OpeningMatrixIntegration(unittest.TestCase):
    def test_group_scope_distinct(self):
        from STAICE_CORE.cards import card_v3,opening_matrix
        c=card_v3({'name':'Mara','first_mes':'Bell rings.','alternate_greetings':['Bell rings.'],'group_only_greetings':['Bell rings.']});r=opening_matrix(c);self.assertEqual(r['opening_count'],3);self.assertEqual(r['pairs_total'],3);self.assertEqual(sum(p['same_scope'] for p in r['pairs']),1)
    def test_invalid_card_rejected(self):
        from STAICE_CORE.cards import opening_matrix
        with self.assertRaises(ValueError):opening_matrix({'name':'bad'})
    def test_v2(self):
        from STAICE_CORE.native import card
        from STAICE_CORE.cards import opening_matrix
        self.assertEqual(opening_matrix(card({'name':'Mara','first_mes':'Bell rings.'}))['opening_count'],1)
