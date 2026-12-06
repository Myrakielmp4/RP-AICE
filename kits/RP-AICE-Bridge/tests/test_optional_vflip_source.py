"""Regression tests: optional native opening/name fields, no fabricated personality."""
import unittest
from test_conversion import vflip
from test_new_targets import request
from bridge_core.import_formats import inspect_external
from bridge_core.conversion import convert
from bridge_core.static_targets import plan_st_character, build_st_character

class OptionalVflipSource(unittest.TestCase):
    def test_blank_chat_name_st(self):
        s=vflip();s['avatar']['chatName']='  '
        p=plan_st_character(s)
        self.assertEqual(p['draft']['name'],s['avatar']['name'])
        self.assertIn({'source':'/avatar/name','target':'name'},p['mapping'])
    def test_blank_chat_name_saucepan(self):
        s=vflip();s['avatar']['chatName']=''
        self.assertEqual(convert(s)['draft']['name'],s['avatar']['name'])
    def test_absent_chat_name(self):
        s=vflip();del s['avatar']['chatName']
        self.assertTrue(inspect_external(s)['shape_ok'])
        self.assertEqual(plan_st_character(s)['draft']['name'],s['avatar']['name'])
        self.assertEqual(convert(s)['draft']['name'],s['avatar']['name'])
    def test_absent_alternates(self):
        s=vflip();del s['avatar']['firstMessages']
        self.assertTrue(inspect_external(s)['shape_ok'])
        self.assertEqual(plan_st_character(s)['draft']['alternate_greetings'],[])
        self.assertEqual(len(convert(s)['draft']['starting_scenarios']),1)
    def test_absent_sections(self):
        s=vflip();del s['avatar']['definitionSections']
        self.assertTrue(inspect_external(s)['shape_ok'])
        self.assertIn('Methodical.',plan_st_character(s)['draft']['personality'])
        self.assertIn('Methodical.',convert(s)['draft']['card'])
    def test_present_wrong_types_rejected(self):
        for k in ('chatName','firstMessages','definitionSections'):
            with self.subTest(field=k):
                s=vflip();s['avatar'][k]=42
                self.assertFalse(inspect_external(s)['shape_ok'])
                self.assertRaises(ValueError,plan_st_character,s)
                self.assertRaises(ValueError,convert,s)
    def test_no_empty_heading_only(self):
        s=vflip();s['avatar'].update(personality=' ',definitionSections={'voice':''})
        p=plan_st_character(s)
        self.assertEqual(p['draft']['personality'],'')
        self.assertFalse(build_st_character(request(s,p,'data'))['ready'])
    def test_empty_core_uses_no_personality_heading_when_sections_present(self):
        s=vflip();s['avatar']['personality']=''
        p=plan_st_character(s)
        self.assertNotIn('# Personality',p['draft']['personality'])
        self.assertIn('# voice',p['draft']['personality'])
