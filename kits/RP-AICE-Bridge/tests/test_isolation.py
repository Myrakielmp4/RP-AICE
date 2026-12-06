import unittest
from bridge_core import conversion
from test_conversion import tavern,meta,ID,ID2

class Isolation(unittest.TestCase):
    def test_plan_uses_independent_contract(self):
        p=conversion.convert(tavern())
        self.assertEqual(p['schema'],'rp-aice-bridge.conversion-plan/v1')
        self.assertEqual(p['target_platform'],'saucepan')
    def test_uuid_case_does_not_hide_duplicate_chapters(self):
        d={'name':'Harbor','content':[{'title':'A','text':'Gate'},{'title':'B','text':'Tower'}]}
        m={'short_description':'Harbor','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[],'chapter_ids':[ID2,ID2.upper()]}
        self.assertFalse(conversion.build({'draft':d,'metadata':m,'reviewed':True})['ready'])
    def test_reject_empty_lore_text(self):
        d={'name':'Harbor','content':[{'title':'A','text':'   '}]}
        m={'short_description':'Harbor','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[],'chapter_ids':[ID2]}
        self.assertFalse(conversion.build({'draft':d,'metadata':m,'reviewed':True})['ready'])
