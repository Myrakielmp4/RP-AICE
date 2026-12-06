import unittest
from generic_lore import catalog, compose
from STAICE_CORE.native import inspect

class GenericLoreTest(unittest.TestCase):
    def test_all_eight_families(self):
        rows=catalog()
        self.assertEqual([x['id'] for x in rows],['continuity','social','narrative','simulation','economy','discovery','scale','needs'])
        self.assertEqual(sum(x['entries'] for x in rows),27)
    def test_single_family_native_candidate(self):
        result=compose(['scale']); e=list(result['native']['entries'].values())
        self.assertEqual(len(e),2)
        self.assertTrue(all(x['disable'] for x in e))
        self.assertTrue(inspect(result['native'])['valid'])
        self.assertFalse(result['native_verified']);self.assertFalse(result['free_release_certified'])
    def test_multiple_groups_in_selected_order(self):
        result=compose(['discovery','continuity']); e=list(result['native']['entries'].values())
        self.assertEqual(len(e),7)
        self.assertIn('Discovery',e[0]['comment'])
        self.assertIn('World',e[-1]['comment'])
    def test_all_distinct(self):
        result=compose([x['id'] for x in catalog()]);e=list(result['native']['entries'].values())
        self.assertEqual(len(e),27)
        self.assertEqual(len({x['comment'] for x in e}),27)
        self.assertTrue(all(x['disable'] for x in e))
        self.assertTrue(all(not x['constant'] and x['key'] for x in e))
        self.assertTrue(inspect(result['native'])['valid'])
    def test_no_script_fields(self):
        result=compose([x['id'] for x in catalog()]);e=list(result['native']['entries'].values())
        self.assertTrue(all('scriptSource' not in x and 'automationId' not in x for x in e))
    def test_no_state_invented(self):
        result=compose(['needs','simulation','economy']);e=list(result['native']['entries'].values())
        self.assertNotIn('[ure:',str(result));self.assertNotIn('fact_anchor',str(result))
        self.assertIn('confirmed',result['core_addendum'].lower())
    def test_empty_selection_refused(self):
        with self.assertRaises(ValueError):compose([])
    def test_unknown_selection_refused(self):
        with self.assertRaises(ValueError):compose(['not-a-module'])
    def test_duplicate_selection_refused(self):
        with self.assertRaises(ValueError):compose(['scale','scale'])
    def test_bad_types_refused(self):
        for bad in (None,'scale',[{}],[True]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):compose(bad)
    def test_no_mutation(self):
        r=compose(['scale']);r['native']['entries'].clear()
        result=compose(['scale']);self.assertEqual(len(list(result['native']['entries'].values())),2)
    def test_core_independent_of_retrieval(self):
        r=compose(['discovery']);self.assertIn('player',r['core_addendum'].lower());self.assertIn('unknown',r['core_addendum'].lower())
        self.assertIn('hypoth',r['core_addendum'].lower())
