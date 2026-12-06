import unittest
from generic_lore import catalog, compose
from VFAICE_CORE.native import audit_native

class GenericLoreTest(unittest.TestCase):
    def test_all_eight_families(self):
        rows=catalog()
        self.assertEqual([x['id'] for x in rows],['continuity','social','narrative','simulation','economy','discovery','scale','needs'])
        self.assertEqual(sum(x['entries'] for x in rows),27)
    def test_single_family_native_candidate(self):
        result=compose(['scale']); e=result['native']['entries']
        self.assertEqual(len(e),2)
        self.assertTrue(all(not x['enabled'] for x in e))
        self.assertTrue(audit_native(result['native'])['status']=='reviewable')
        self.assertFalse(result['native_verified']);self.assertFalse(result['free_release_certified'])
    def test_multiple_groups_in_selected_order(self):
        result=compose(['discovery','continuity']); e=result['native']['entries']
        self.assertEqual(len(e),7)
        self.assertIn('Discovery',e[0]['title'])
        self.assertIn('World',e[-1]['title'])
    def test_all_distinct(self):
        result=compose([x['id'] for x in catalog()]);e=result['native']['entries']
        self.assertEqual(len(e),27)
        self.assertEqual(len({x['title'] for x in e}),27)
        self.assertTrue(all(not x['enabled'] for x in e))
        self.assertTrue(all(x['activation']!='constant' and x['keys'] for x in e))
        self.assertTrue(audit_native(result['native'])['status']=='reviewable')
    def test_no_script_fields(self):
        result=compose([x['id'] for x in catalog()]);e=result['native']['entries']
        self.assertTrue(all('scriptSource' not in x and 'automationId' not in x for x in e))
    def test_no_state_invented(self):
        result=compose(['needs','simulation','economy']);e=result['native']['entries']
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
        result=compose(['scale']);self.assertEqual(len(result['native']['entries']),2)
    def test_core_independent_of_retrieval(self):
        r=compose(['discovery']);self.assertIn('player',r['core_addendum'].lower());self.assertIn('unknown',r['core_addendum'].lower())
        self.assertIn('hypoth',r['core_addendum'].lower())
