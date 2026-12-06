import unittest
from test_conversion import tavern
from bridge_core.import_formats import inspect_external
from bridge_core.conversion import convert
from bridge_core.vflip_target import plan_vflip

class SourceIntegrity(unittest.TestCase):
    def test_unsupported_v2_version(self):
        for version in ('3.0','2.1',''):
            with self.subTest(version=version):
                d=tavern();d['spec_version']=version
                self.assertFalse(inspect_external(d)['shape_ok'])
                with self.assertRaises(ValueError):convert(d)
                with self.assertRaises(ValueError):plan_vflip(d)
    def test_ambiguous_envelopes(self):
        d=tavern();d.update(schema='vflip_character_v1',schema_version=1)
        self.assertFalse(inspect_external(d)['shape_ok'])
        with self.assertRaises(ValueError):convert(d)
        with self.assertRaises(ValueError):plan_vflip(d)
    def test_unknown_spec_does_not_fall_through(self):
        d={'spec':'unknown','entries':{'0':{'content':'Static lore.','key':[]}}}
        self.assertFalse(inspect_external(d)['shape_ok'])
        with self.assertRaises(ValueError):convert(d,name='Harbor')
    def test_unknown_schema_does_not_fall_through(self):
        d={'schema':'unknown','entries':{'0':{'content':'Static lore.','key':[]}}}
        self.assertFalse(inspect_external(d)['shape_ok'])
        with self.assertRaises(ValueError):convert(d,name='Harbor')
    def test_unknown_content_kind_not_flattened(self):
        d={'schema':'vflip_lorebook_v1','schema_version':1,'name':'Harbor','entries':[{'title':'Logic','content':'not verified static lore','keys':[],'contentKind':'future_kind'}]}
        p=convert(d);self.assertEqual(p['draft']['content'],[]);self.assertTrue(any('kind' in r['reason'].lower() for r in p['review']))
    def test_valid_v2(self):
        self.assertTrue(inspect_external(tavern())['shape_ok']);self.assertEqual(convert(tavern())['source_kind'],'chara_card_v2')
