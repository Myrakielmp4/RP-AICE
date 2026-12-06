import unittest
from JAICE_CORE.tags import analyze_tags, recommend_tags, separate_rating

class TagInventory(unittest.TestCase):
    def test_over_capacity_preserves_inventory(self):
        tags=['OC']+['topic '+str(i) for i in range(11)]
        r=analyze_tags({'tags':tags})
        self.assertFalse(r['ready']); self.assertEqual(r['tags'],tags)
        self.assertEqual(r['used'],12); self.assertEqual(r['remaining'],-2)
    def test_over_capacity_proposal_keeps_inventory(self):
        tags=['OC']+['topic '+str(i) for i in range(10)]
        r=recommend_tags({'tags':tags,'bot_kind':'world'})
        self.assertEqual(r['proposed_tags'],tags)
        self.assertIn('Scenario',r['not_added'])
        self.assertTrue(r['proposal_requires_review'])
    def test_invalid_tag_does_not_erase_valid_tags(self):
        r=analyze_tags({'tags':['oc',None,'Fantasy']})
        self.assertFalse(r['ready']); self.assertEqual(r['tags'],['OC','Fantasy'])
        self.assertEqual(r['raw_tags'],['oc',None,'Fantasy'])
    def test_conflicting_rating_does_not_invent_resolution(self):
        r=analyze_tags({'tags':['Limited','OC'],'content_rating':'Limitless'})
        self.assertFalse(r['ready']); self.assertEqual(r['tags'],['OC']); self.assertEqual(r['content_rating'],'Unspecified')
    def test_duplicate_keeps_distinct_inventory(self):
        r=analyze_tags({'tags':['OC','oc','Fantasy']})
        self.assertFalse(r['ready']); self.assertEqual(r['tags'],['OC','Fantasy'])
    def test_pov_conflict_visible_even_with_overflow(self):
        r=analyze_tags({'tags':['AnyPOV','MalePOV']+['topic '+str(i) for i in range(9)]})
        self.assertIn('TAG_POV_CONFLICT',[f['rule'] for f in r['findings']])
    def test_whitespace_rating_migration(self):
        r=analyze_tags({'tags':[' Limited ','OC']})
        self.assertEqual(r['content_rating'],'Limited'); self.assertIn('TAG_RATING_IN_TAGS',[f['rule'] for f in r['findings']])
    def test_warning_themes_not_overwritten_by_editorial_themes(self):
        r=recommend_tags({'tags':['OC'],'scenario':'The kingdom is at war.','themes':['Mystery']})
        self.assertEqual(r['warning_themes'],['war']); self.assertIn('Mystery',r['recommended_custom'])
    def test_strict_authoring_still_rejects_overflow(self):
        with self.assertRaises(ValueError): separate_rating(['tag '+str(i) for i in range(11)],'Limited')
