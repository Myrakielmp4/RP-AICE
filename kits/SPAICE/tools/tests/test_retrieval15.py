import unittest
from copy import deepcopy
from SPAICE_CORE.recipes import recipe
from SPAICE_CORE.retrieval import inventory, preview, run_cases


def plan():
    r=recipe('reputation');p=r['plan']
    for c,source in zip(p['lorebooks'][0]['chapters'],r['lorebook_draft']['content']):c['text']=source['text']
    return p

def book():
    return {'name':'Harbor','content':[{'id':'a','title':'Harbor','text':'Hook: ferry departures\nThe ferry departs at noon.\n\n# Heading\n\nThe ferry departs at noon.'},{'id':'b','title':'Workshop','text':'The smith repairs tools.'}]}

class RetrievalTests(unittest.TestCase):
    def test_inventory_distinguishes_chunks_and_orphan(self):
        r=inventory({'books':{'harbor':book()}})
        self.assertEqual(r['metrics']['chunks'],4)
        self.assertIn('ORPHAN_HEADER',{f['rule'] for f in r['findings']})
    def test_exact_duplicates_not_semantic(self):
        b=book();b['content'][1]['text']='The ferry departs at noon.';b['content'][1]['title']='Harbor'
        r=inventory({'books':{'harbor':b}})
        self.assertEqual(r['metrics']['duplicate_groups'],1)
    def test_title_and_body_match(self):
        r=preview({'books':{'harbor':book()},'query':'ferry departures','budget_bytes':1000})
        self.assertEqual(r['selected'][0]['chapter'],'a')
        self.assertFalse(r['native_verified'])
    def test_zero_overlap_does_not_select(self):
        self.assertEqual(preview({'books':{'harbor':book()},'query':'unicorn','budget_bytes':1000})['selected'],[])
    def test_budget_whole_chunks(self):
        r=preview({'books':{'harbor':book()},'query':'ferry','budget_bytes':5})
        self.assertEqual(r['selected'],[]);self.assertGreater(len(r['omitted']),0)
    def test_unicode_normalization(self):
        b=book();b['content'][1]['text']='Épée'
        r=preview({'books':{'h':b},'query':'E\u0301PE\u0301E','budget_bytes':100})
        self.assertEqual(r['selected'][0]['chapter'],'b')
    def test_duplicate_ids_rejected(self):
        b=book();b['content'][1]['id']='a'
        with self.assertRaises(ValueError):inventory({'books':{'h':b}})
    def test_bad_budget_rejected(self):
        with self.assertRaises(ValueError):preview({'books':{'h':book()},'query':'ferry','budget_bytes':True})
    def test_gate_off_excludes_exact_match(self):
        p=plan();p['lorebooks'][0]['chapters'][0]['default_enabled']=False
        p['lorebooks'][0]['chapters'][0]['text']='uniquekeyword'
        r=preview({'plan':p,'query':'uniquekeyword','budget_bytes':1000})
        self.assertEqual(r['selected'],[]);self.assertGreater(r['metrics']['unavailable_chunks'],0)
    def test_state_controls_gate(self):
        p=plan();c=p['lorebooks'][0]['chapters'][-1];c['text']='uniquekeyword'
        r=preview({'plan':p,'state':{'notoriety':90,'threat':'critical'},'query':'uniquekeyword','budget_bytes':1000})
        self.assertEqual(r['selected'][0]['chapter'],c['key'])
    def test_mixed_sources_rejected(self):
        with self.assertRaises(ValueError):preview({'plan':plan(),'books':{'h':book()},'query':'ferry','budget_bytes':100})
    def test_cases_pass_and_fail(self):
        r=run_cases({'books':{'h':book()},'cases':[{'id':'ok','query':'ferry','budget_bytes':1000,'must_select':['h/a']},{'id':'fail','query':'unicorn','budget_bytes':1000,'must_select':['h/a']}]})
        self.assertEqual(r['passed'],1);self.assertFalse(r['ready'])
    def test_source_unchanged(self):
        b=book();old=deepcopy(b);preview({'books':{'h':b},'query':'ferry','budget_bytes':100});self.assertEqual(b,old)
    def test_no_state_without_plan(self):
        with self.assertRaises(ValueError):preview({'books':{'h':book()},'state':{'x':True},'query':'ferry','budget_bytes':100})
    def test_repeated_chunk_skipped_in_budget(self):
        b=book();b['content'][1]['text']='The ferry departs at noon.';b['content'][1]['title']='Harbor'
        r=preview({'books':{'h':b},'query':'ferry','budget_bytes':1000})
        self.assertEqual(len(r['selected']),2)
