import unittest
from SPAICE_CORE.runtime_lab import make_lab, expected_update
from SPAICE_CORE.native import audit

class RuntimeLab(unittest.TestCase):
    def test_candidates_are_private_and_separate(self):
        result=make_lab();self.assertFalse(result['native_verified'])
        a,b=result['playbooks'];self.assertNotEqual(a['id'],b['id'])
        for p in (a,b):
            self.assertEqual(p['id'],p['image_id']);self.assertEqual(p['access_level'],'private')
            self.assertEqual(p['lorebook_ids'],[]);self.assertTrue(p['hide_on_owner_profile'])
            self.assertEqual(p['definition']['prompt_template'],None)
            self.assertTrue(audit(p)['structure_ok'])
    def test_same_ids_distinct_state(self):
        a,b=make_lab()['playbooks'];self.assertEqual([v['id'] for v in a['definition']['variables']],[v['id'] for v in b['definition']['variables']])
        self.assertNotEqual(a['definition']['variables'][-1]['default'],b['definition']['variables'][-1]['default'])
    def test_no_extra_model_calls(self):
        for p in make_lab()['playbooks']:
            rules=p['definition']['rules'];self.assertEqual(set(rules),{'phase_1','phase_2'})
            for phase in rules.values():
                self.assertEqual(len(phase),1);self.assertEqual(phase[0]['type'],'logic')
                self.assertEqual(phase[0]['actions'][0]['type'],'run_code')
    def test_before_only_exact_domain(self):
        s={'counter':0,'after_count':0,'flag':False,'note':'A_IDLE'}
        self.assertEqual(expected_update('A','phase_1',s,'[spaice-lab:A]'),{'counter':1,'flag':True,'note':'A_UPDATED'})
        self.assertEqual(expected_update('B','phase_1',s,'[spaice-lab:A]'),{})
        self.assertEqual(expected_update('A','phase_1',s,'quoted [spaice-lab:A]'),{})
    def test_after_is_separate(self):
        s={'counter':1,'after_count':0,'flag':True,'note':'A_UPDATED'}
        self.assertEqual(expected_update('A','phase_2',s,'[spaice-lab:A]'),{'after_count':1})
    def test_bound_and_invalid(self):
        self.assertEqual(expected_update('A','phase_1',{'counter':10},'[spaice-lab:A]'),{})
        self.assertEqual(expected_update('A','phase_1',{'counter':True},'[spaice-lab:A]'),{})
        with self.assertRaises(ValueError):expected_update('C','phase_1',{},'')
    def test_regeneration_and_visibility_not_claimed(self):
        r=make_lab();self.assertIsNone(r['observations']['regeneration']);self.assertIsNone(r['observations']['visibility']);self.assertIsNone(r['observations']['status_display']);self.assertEqual(r['additional_llm_rules'],0)
