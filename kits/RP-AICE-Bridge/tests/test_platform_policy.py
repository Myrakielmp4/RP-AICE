import unittest
from bridge_core.platform_policy import plan, merge_lore

class PlatformPolicy(unittest.TestCase):
    def test_forward_universe_collection_and_strict_tags(self):
        r=plan({'source':'janitor','target':'saucepan','universe':'Terra','tags':['Terra','original','Custom'],'tag_map':{'original':'oc'}})
        self.assertEqual(r['tags']['selected'],['oc']);self.assertEqual(r['tags']['unmapped'],['Custom']);self.assertEqual(r['collection']['name'],'Terra')
    def test_reverse_reserves_universe_slot(self):
        r=plan({'source':'saucepan','target':'janitor','universe':'Terra','tags':['x'+str(i) for i in range(11)]})
        self.assertEqual(len(r['tags']['selected']),10);self.assertEqual(r['tags']['selected'][0],'Terra');self.assertEqual(len(r['tags']['overflow']),2)
    def test_cw_not_guessed(self):
        r=plan({'source':'janitor','target':'saucepan','tags':['unrecognized'],'cw_tags':['unrecognized']})
        self.assertEqual(r['tags']['selected'],[]);self.assertEqual(r['tags']['unmapped'],['unrecognized'])
    def test_announcement_not_companion(self):
        r=plan({'source':'janitor','target':'saucepan','resource_kind':'announcement','title':'Update','body':'Hello'})
        self.assertEqual(r['delivery'],{'kind':'post','title':'Update','body':'Hello','mode':'editor'})
    def test_reverse_post_is_bio(self):
        r=plan({'source':'saucepan','target':'janitor','resource_kind':'post','title':'Update','body':'Hello'})
        self.assertEqual(r['delivery']['kind'],'announcement_bot_bio')
    def test_oversized_module_cannot_be_parallelized(self):
        r=plan({'source':'janitor','target':'saucepan','mechanics':[{'name':'A','variables':10,'rules':8,'scripts':2,'llm_rules':0,'lorebooks':2},{'name':'B','variables':10,'rules':8,'scripts':2,'llm_rules':0,'lorebooks':2}]})
        self.assertFalse(r['playbooks']['single_budget_ok']);self.assertEqual(len(r['playbooks']['alternative_groups']),2);self.assertFalse(r['playbooks']['simultaneous_verified'])
    def test_individual_overflow(self):
        r=plan({'source':'janitor','target':'saucepan','mechanics':[{'name':'A','variables':16,'rules':0,'scripts':0,'llm_rules':0,'lorebooks':0}]})
        self.assertEqual(r['playbooks']['unallocated'],['A'])
    def test_merge_keeps_duplicate_titles_and_body(self):
        r=merge_lore({'name':'Merged','books':[{'key':'a','content':[{'title':'Same','text':'first'}]},{'key':'b','content':[{'title':'Same','text':'second'}]}]})
        self.assertEqual([c['text'] for c in r['draft']['content']],['first','second']);self.assertEqual(len(r['mapping']),2)
    def test_merge_rejects_unknown_gating_metadata(self):
        with self.assertRaises(ValueError):merge_lore({'name':'X','books':[{'key':'a','content':[{'title':'T','text':'B','enable_if':{}}]}]})
    def test_no_universe_reverse_needs_review(self):
        r=plan({'source':'saucepan','target':'janitor','tags':['a']});self.assertFalse(r['tags']['ready'])
