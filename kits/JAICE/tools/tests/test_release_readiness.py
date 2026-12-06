import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from JAICE_CORE.workspace import Workspace
from JAICE_CORE.tools import registry
from JAICE_CORE.release import validate_release
from JAICE_CORE.janitor_review import review_bot

class ReleaseReadiness(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.ws=Workspace(self.tmp.name)
        self.bot={'name':'Archivist','personality':'Independent archivist.','scenario':'Library.','first_mes':'*The archivist opens the ledger.* "Welcome."'}
        self.put('bot.json',json.dumps(self.bot))
    def put(self,name,source):
        (Path(self.tmp.name)/name).write_text(source,encoding='utf8')
    def test_oversize_lore_blocks_gate(self):
        self.put('book.json',json.dumps({'entries':[{'id':1,'keys':['atlas'],'content':'x'*400000}]}))
        r=registry(self.ws).call('gate',{'bot':'bot.json','scripts':[],'lorebooks':['book.json']})
        self.assertFalse(r['ready']);self.assertTrue(any('LOREBOOK_SIZE_LIMIT' in x for x in r['blockers']))
    def test_review_propagates_lore_blocker(self):
        self.put('book.json','{"entries": [}')
        r=review_bot(self.ws,'bot.json',lorebooks=['book.json'])
        self.assertFalse(r['local_gate']['ready']);self.assertTrue(any('JSON_SYNTAX' in x for x in r['local_gate']['blockers']))
    def test_wrong_shape_not_a_valid_lorebook(self):
        self.put('book.json','{"name":"Not a book"}')
        r=registry(self.ws).call('gate',{'bot':'bot.json','scripts':[],'lorebooks':['book.json']})
        self.assertFalse(r['ready'])
    def test_valid_lore_is_reported(self):
        self.put('book.json','{"entries":[{"id":1,"keys":["atlas"],"content":"A map."}]}')
        r=registry(self.ws).call('gate',{'bot':'bot.json','scripts':[],'lorebooks':['book.json']})
        self.assertTrue(r['ready']);self.assertEqual(r['lorebooks'][0]['file'],'book.json')
    def test_json_declared_script_not_ignored(self):
        self.bot['linked_scripts']=['broken.js'];self.put('bot.json',json.dumps(self.bot))
        self.put('broken.js','const = ;')
        r=review_bot(self.ws,'bot.json')
        self.assertFalse(r['local_gate']['ready']);self.assertTrue(any('broken.js' in x for x in r['local_gate']['blockers']))
    def test_simulation_is_opt_in(self):
        self.put('safe.js','context.character.scenario += "Note";')
        with patch('JAICE_CORE.release.simulate') as sim:
            r=validate_release(self.ws,'bot.json',['safe.js'])
        sim.assert_not_called();self.assertTrue(r['ready'])

    def test_missing_linked_script_reports_blocker_and_keeps_bot_review(self):
        self.bot['linked_scripts']=['missing.js','safe.js'];self.put('bot.json',json.dumps(self.bot))
        self.put('safe.js','context.character.scenario += "Note";')
        with patch('JAICE_CORE.release.simulate') as sim:
            r=review_bot(self.ws,'bot.json',simulate_scripts=True)
        sim.assert_not_called()
        self.assertFalse(r['local_gate']['ready'])
        self.assertEqual(len(r['openings']),1)
        self.assertEqual(r['script_contract']['linked_scripts'],['missing.js','safe.js'])
        self.assertTrue(any('SCRIPT_UNAVAILABLE' in b and 'missing.js' in b for b in r['local_gate']['blockers']))
        self.assertEqual(r['script_contract']['context_coupling']['script_count'],1)
        self.assertEqual(r['script_contract']['unavailable_scripts'],['missing.js'])
        self.assertFalse(r['script_contract']['coverage_complete'])
        self.assertEqual(r['resource_overlap']['unreadable_resources'][0]['resource'],'missing.js')
    def test_malformed_declared_link_blocks_instead_of_disappearing(self):
        for invalid in ('missing.js',[None], [{}], ['../outside.js'], ['notes.md']):
            with self.subTest(invalid=invalid):
                self.bot['linked_scripts']=invalid;self.put('bot.json',json.dumps(self.bot))
                r=review_bot(self.ws,'bot.json')
                self.assertFalse(r['local_gate']['ready'])
                self.assertTrue(any('SCRIPT_LINK_INVALID' in b for b in r['local_gate']['blockers']))
                self.assertEqual(len(r['openings']),1)
    def test_oversized_script_does_not_abort_review(self):
        self.bot['linked_scripts']=['large.js'];self.put('bot.json',json.dumps(self.bot))
        self.put('large.js','//'+('x'*400000))
        r=review_bot(self.ws,'bot.json')
        self.assertFalse(r['local_gate']['ready'])
        self.assertEqual(r['script_contract']['unavailable_scripts'],['large.js'])
        self.assertEqual(len(r['openings']),1)
    def test_missing_script_in_numbered_folder_keeps_all_openings(self):
        from JAICE_CORE.bot_folders import create_bot_directory
        create_bot_directory(self.ws,'bot.single','archive',{'name':'Archivist','first_messages':['The door opens.','The archivist sets down the ledger.'],'linked_scripts':['missing.js']})
        r=review_bot(self.ws,'archive')
        self.assertFalse(r['local_gate']['ready'])
        self.assertEqual(len(r['openings']),2)
        self.assertEqual(r['script_contract']['unavailable_scripts'],['missing.js'])

    def test_supply_missing_resource_restores_review_without_rewriting_bot(self):
        from JAICE_CORE.bot_folders import create_bot_directory,read_bot_directory
        create_bot_directory(self.ws,'bot.single','archive',{
            'name':'Archivist','first_messages':['The door opens.','The archivist sets down the ledger.'],
            'linked_scripts':['clue.js']})
        original={p:self.ws.hash(p) for p in self.ws.list_files()}
        r=review_bot(self.ws,'archive')
        self.assertFalse(r['local_gate']['ready'])
        self.put('clue.js','context.character.scenario += "The atlas is on the desk.";')
        r=review_bot(self.ws,'archive')
        self.assertTrue(r['local_gate']['ready'])
        self.assertTrue(r['script_contract']['coverage_complete'])
        self.assertEqual(r['script_contract']['unavailable_scripts'],[])
        self.assertEqual(read_bot_directory(self.ws,'archive')['compiled']['first_messages'],['The door opens.\n','The archivist sets down the ledger.\n'])
        self.assertEqual({p:self.ws.hash(p) for p in original},original)
