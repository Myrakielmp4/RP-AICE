import json
import unittest
from JAICE_CORE.audit import analyze_text


def review(entries, **extra):
    return analyze_text('world.lorebook.json', json.dumps({'entries': entries, **extra}))

class ExternalCorpusReview(unittest.TestCase):
    def test_wrapped_card_and_alternate(self):
        data={'name':'Archivist','personality':'Quiet','scenario':'A library','first_mes':'"Welcome."','alternate_greetings':['You smile.'], 'character_book':{'entries':[{'id':1,'keys':['book'],'content':5}]}}
        r=analyze_text('card.json',json.dumps({'spec':'chara_card_v2','spec_version':'2.0','data':data}))
        self.assertTrue(any(f['source_field'].startswith('data.alternate_greetings[0]') for f in r['findings']))
        self.assertTrue(any(f['rule']=='LOREBOOK_CONTENT_TYPE' and f['source_field']=='data.character_book.entries[0].content' for f in r['findings']))
    def test_alias_only_entries(self):
        r=review([{'id':2,'keys':['','tree','tree'],'enabled':True,'content':'A tree.'},{'id':2,'keys':[],'constant':False,'content':'Forest.'}])
        rules={f['rule'] for f in r['findings']}
        self.assertTrue({'LOREBOOK_DUPLICATE_UID','LOREBOOK_BLANK_TRIGGER','LOREBOOK_DUPLICATE_TRIGGER','LOREBOOK_NO_PRIMARY_TRIGGER'}<=rules)
    def test_conflicting_aliases(self):
        r=review([{'uid':1,'id':2,'key':['a'],'keys':['b'],'disable':False,'enabled':False,'content':'Lore.'}])
        self.assertEqual(sum(f['rule']=='LOREBOOK_ALIAS_CONFLICT' for f in r['findings']),3)
    def test_matching_aliases(self):
        r=review([{'uid':1,'id':1,'key':['a'],'keys':['a'],'disable':False,'enabled':True,'content':'Lore.'}])
        self.assertFalse(any(f['rule']=='LOREBOOK_ALIAS_CONFLICT' for f in r['findings']))
    def test_overlap_metrics_not_findings(self):
        r=review([{'uid':1,'key':['tree','tree'],'content':'Oak.'},{'uid':2,'keys':['tree'],'content':'Fir.'},{'uid':3,'keys':['tree'],'enabled':False,'content':'Disabled.'},{'uid':4,'constant':True,'key':[],'content':'Always.'}])
        p=r['metadata']['lorebook_profile']; self.assertEqual(p['active_entries'],3);self.assertEqual(p['constant_payload_bytes'],7);self.assertEqual(p['shared_exact_keys'][0]['entries'],2);self.assertEqual(p['shared_exact_keys'][0]['payload_bytes'],8)
    def test_embedded_book_no_standalone_limit(self):
        card={'spec':'chara_card_v2','data':{'name':'N','personality':'P','scenario':'S','first_mes':'Hello.','character_book':{'entries':[{'id':1,'keys':['a'],'content':'a'*400001}]}}}
        r=analyze_text('card.json',json.dumps(card));self.assertFalse(any(f['rule']=='LOREBOOK_SIZE_LIMIT' for f in r['findings']));self.assertEqual(r['metadata']['lorebook_profile']['largest_payload_bytes'],400001)
    def test_html_disguised_as_json(self):
        r=analyze_text('world_info.json','<!doctype html><html><title>Unavailable</title></html>');self.assertFalse(r['syntax_ok']); self.assertTrue(any(f['rule']=='JSON_SOURCE_HTML' for f in r['findings']))
    def test_other_json_data_not_card(self):
        r=analyze_text('data.json',json.dumps({'data':{'personality':'x'}}));self.assertFalse(r['findings'])
