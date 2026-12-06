import json
import tempfile
import unittest
from pathlib import Path
from JAICE_CORE.workspace import Workspace
from JAICE_CORE.tools import Registry
from JAICE_CORE.janitor_review import review_bot

TEXT = 'The archivist maintains an independent schedule and protects the records entrusted to the library by its visitors.'
OTHER = 'The librarian maintains a separate schedule and protects the records entrusted to the library by its visitors.'

class ResourceOverlapTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.ws=Workspace(self.tmp.name)
        self.write('bot.json', {'name':'Archivist','personality':TEXT,'scenario':'A library.','first_mes':'The librarian waits.'})
    def write(self,path,value):
        Path(self.tmp.name,path).write_text(value if isinstance(value,str) else json.dumps(value),encoding='utf-8')
    def run_overlap(self,**kwargs):
        return Registry(self.ws).call('resource_overlap',{'bot':'bot.json',**kwargs})
    def test_cross_resource_duplicate(self):
        self.write('book.json', {'entries':[{'content':TEXT,'constant':True,'enabled':True}]})
        r=self.run_overlap(lorebooks=['book.json']);g=r['groups'][0]
        self.assertEqual(r['group_count'],1);self.assertEqual(g['scope'],'cross_resource')
        self.assertEqual({x['kind'] for x in g['locations']},{'bot_field','lore_constant'})
        self.assertEqual(r['cross_resource_repeated_normalized_bytes'],len(TEXT.encode()))
        self.assertIsNone(r['token_savings'])
    def test_disabled_and_uncertain_entries(self):
        self.write('book.json',{'entries':[{'content':TEXT,'disable':True},{'content':TEXT,'disable':True,'enabled':True}]})
        r=self.run_overlap(lorebooks=['book.json']);self.assertEqual(r['group_count'],0)
        self.assertEqual(r['unresolved_entries'],1)
    def test_embedded_and_standalone(self):
        self.write('bot.json',{'spec':'chara_card_v2','data':{'name':'Archivist','personality':OTHER,'character_book':{'entries':[{'content':TEXT,'keys':['archive']}]}}})
        self.write('book.json',{'entries':{'7':{'content':TEXT,'key':['archive']}}})
        r=self.run_overlap(lorebooks=['book.json']);self.assertEqual(r['group_count'],1)
        self.assertEqual(r['groups'][0]['scope'],'cross_resource')
        self.assertTrue(any('character_book' in x['field'] for x in r['groups'][0]['locations']))
    def test_script_static_vs_dynamic(self):
        self.write('static.js','context.character.scenario += '+json.dumps(TEXT)+';')
        self.write('dynamic.js','context.character.scenario += '+json.dumps(TEXT)+' + suffix;')
        self.write('comment.js','// context.character.scenario += '+json.dumps(TEXT)+';')
        r=self.run_overlap(scripts=['static.js','dynamic.js','comment.js']);self.assertEqual(r['group_count'],1)
        self.assertEqual({x['file'] for x in r['groups'][0]['locations']},{'bot.json','static.js'})
        self.assertEqual(r['unresolved_script_writes'],1)
    def test_no_opening_example_or_public_bio_cost(self):
        self.write('bot.json',{'name':'Archivist','personality':TEXT,'first_mes':TEXT,'mes_example':TEXT,'bio_html':TEXT})
        self.assertEqual(self.run_overlap()['group_count'],0)
    def test_whitespace_and_within_bot(self):
        self.write('bot.json',{'name':'Archivist','personality':TEXT,'scenario':TEXT.replace('independent ','independent\n')})
        r=self.run_overlap();self.assertEqual(r['groups'][0]['scope'],'within_resource')
        self.assertEqual(r['cross_resource_repeated_normalized_bytes'],0)
    def test_short_text_and_case_not_equivalent(self):
        self.write('bot.json',{'name':'Archivist','personality':'Hello.\n\n'+TEXT,'scenario':'Hello.\n\n'+TEXT.upper()})
        self.assertEqual(self.run_overlap()['group_count'],0)
    def test_duplicate_paths_do_not_duplicate_attachment(self):
        self.write('book.json',{'entries':[{'content':TEXT,'constant':True}]})
        r=self.run_overlap(lorebooks=['book.json','./book.json']);self.assertEqual(r['groups'][0]['occurrences'],2)
    def test_invalid_lore_reported_not_silent(self):
        self.write('bad.json','<!doctype html>');self.write('data.json',{'entries':[{'id':1}]})
        r=self.run_overlap(lorebooks=['bad.json','data.json']);self.assertEqual(len(r['unreadable_resources']),2)
    def test_review_integration(self):
        self.write('book.json',{'entries':[{'content':TEXT,'constant':True}]})
        r=review_bot(self.ws,'bot.json',lorebooks=['book.json']);self.assertEqual(r['resource_overlap']['group_count'],1)
    def test_common_trigger_across_books(self):
        self.write('a.json',{'entries':[{'content':TEXT,'keys':['archive','archive'],'constant':False}]})
        self.write('b.json',{'entries':[{'content':OTHER,'key':['archive'],'constant':False},{'content':TEXT,'key':['archive'],'disable':True}]})
        r=self.run_overlap(lorebooks=['a.json','b.json'])
        self.assertEqual(r['cross_resource_trigger_count'],1)
        g=r['cross_resource_triggers'][0]
        self.assertEqual((g['key'],g['entries'],g['resource_count']),('archive',2,2))
        self.assertEqual(g['payload_bytes'],len(TEXT.encode())+len(OTHER.encode()))
    def test_conflicting_trigger_aliases_and_constants_excluded(self):
        self.write('a.json',{'entries':[{'content':TEXT,'keys':['archive'],'key':['other']},{'content':OTHER,'key':['archive'],'constant':True}]})
        self.write('b.json',{'entries':[{'content':OTHER,'key':['archive']}]})
        r=self.run_overlap(lorebooks=['a.json','b.json'])
        self.assertEqual(r['cross_resource_trigger_count'],0);self.assertEqual(r['unresolved_trigger_entries'],1)
    def test_prompt_fields_not_assumed_mirrors(self):
        self.write('bot.json',{'name':'Archivist','system_prompt':TEXT,'advanced_prompt':TEXT})
        r=self.run_overlap();self.assertEqual(r['group_count'],1)
    def test_script_paragraph_line_is_literal_source_line(self):
        self.write('static.js','\ncontext.character.scenario += '+json.dumps('Prefix.\n\n'+TEXT)+';')
        r=self.run_overlap(scripts=['static.js']);g=r['groups'][0]
        location=next(x for x in g['locations'] if x['file']=='static.js');self.assertEqual(location['line'],2)
        self.assertEqual(location['line_basis'],'script_literal')

    def native_entry(self,content=TEXT,**kw):
        return dict({'category':'general','content':content,'enabled':True,'id':'6a61da2e-e7e0-4b79-95b3-225601e32e31','key':['archive'],'keysRaw':'archive','minMessages':0,'priority':100,'probability':100,'insertion_order':0,'keywordsRaw':''},**kw)

    def test_native_root(self):
        self.write('a.json',[self.native_entry()])
        r=self.run_overlap(lorebooks=['a.json'])
        self.assertFalse(r['unreadable_resources']);self.assertEqual(r['group_count'],1)
        self.assertTrue(any(x['field']=='[0].content' for x in r['groups'][0]['locations']))
        self.assertEqual(r['resources'][1]['entry_shape'],'standalone_array')

    def test_mixed_native_wrapped(self):
        self.write('a.json',[self.native_entry()])
        self.write('b.json',{'entries':{'7':{'key':['archive'],'content':OTHER,'constant':False}}})
        r=self.run_overlap(lorebooks=['a.json','b.json'])
        self.assertEqual(r['cross_resource_trigger_count'],1)
        self.assertEqual(r['cross_resource_triggers'][0]['entries'],2)

    def test_flag_partition(self):
        self.write('a.json',[self.native_entry('é',constant=True),self.native_entry('abc',constant=False),self.native_entry('xyz'),self.native_entry('off',enabled=False),self.native_entry('bad',disable=True),self.native_entry(5),{'content':'unknown','key':['archive']}])
        v=self.run_overlap(lorebooks=['a.json'])['lore_volume']
        self.assertEqual(v['inventory'],{'entries':7,'known_text_entries':6,'characters':20,'utf8_bytes':21})
        self.assertEqual(v['enabled_constant']['utf8_bytes'],2)
        for k in ('enabled_nonconstant','enabled_constant_unknown','disabled','enablement_unknown'):
            self.assertEqual(v[k]['entries'],1)
        self.assertEqual(v['unresolved']['entries'],2)
        self.assertEqual(v['unresolved']['known_text_entries'],1)

    def test_unknown_not_coerced(self):
        self.write('a.json',[self.native_entry('abc')])
        v=self.run_overlap(lorebooks=['a.json'])['lore_volume']
        self.assertEqual(v['enabled_constant_unknown']['entries'],1)
        self.assertEqual(v['enabled_nonconstant']['entries'],0)

    def test_resource_sum(self):
        self.write('a.json',[self.native_entry('abc')])
        self.write('b.json',{'entries':[{'content':'def','enabled':True,'constant':False}]})
        r=self.run_overlap(lorebooks=['a.json','b.json','./a.json'])
        self.assertEqual(r['lore_volume']['inventory']['entries'],2)
        self.assertEqual(r['lore_volume']['inventory']['characters'],6)
        self.assertEqual([x['lore_volume']['inventory']['characters'] for x in r['resources'] if x['kind']=='lorebook'],[3,3])

    def test_invalid_array_not_lore(self):
        self.write('a.json',[{'quantity':3}]);self.write('b.json',[])
        r=self.run_overlap(lorebooks=['a.json','b.json'])
        self.assertEqual(len(r['unreadable_resources']),2)

    def test_native_review_integration(self):
        self.write('book.json',[self.native_entry()])
        r=review_bot(self.ws,'bot.json',lorebooks=['book.json'])['resource_overlap']
        self.assertEqual(r['group_count'],1);self.assertEqual(r['lore_volume']['inventory']['entries'],1)
        self.assertFalse(r['unreadable_resources'])

    def test_script_source_and_literal_volumes_separate(self):
        source='context.character.scenario += "é";\ncontext.character.personality = "abc";\ncontext.character.scenario = next;'
        self.write('mixed.js',source)
        self.write('book.json',[self.native_entry('abc')])
        r=self.run_overlap(scripts=['mixed.js'],lorebooks=['book.json'])
        script=next(x for x in r['resources'] if x['kind']=='script')
        self.assertEqual(script['source_bytes'],len(source.encode('utf-8')))
        self.assertEqual(script['literal_write_volume']['append'],{'writes':1,'characters':1,'utf8_bytes':2})
        self.assertEqual(script['literal_write_volume']['assignment'],{'writes':1,'characters':3,'utf8_bytes':3})
        self.assertEqual(script['unresolved_script_writes'],1)
        self.assertEqual(r['lore_volume']['inventory']['characters'],3)
        self.assertIsNone(r['token_savings'])
