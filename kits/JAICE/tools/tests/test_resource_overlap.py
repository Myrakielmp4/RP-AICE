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
