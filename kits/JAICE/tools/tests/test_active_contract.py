import ast
import json
import tempfile
import unittest
from pathlib import Path
from JAICE_CORE.audit import analyze_text
from JAICE_CORE.tools import COMMANDS, registry
from JAICE_CORE.workspace import Workspace
from JAICE_CORE.memory_trace import trace_memory
from JAICE_CORE.avatar import inspect_avatar

ROOT = Path(__file__).resolve().parents[2]

class ActiveContract(unittest.TestCase):
    def test_retired_systems_absent(self):
        for path in ('Imports','Export','references/patterns','references/history','EDITION.json','RECOVERY_REPORT.md','modules'):
            self.assertFalse((ROOT/path).exists(), path)
        for command in COMMANDS:
            self.assertFalse(command.startswith(('bank_','user_','modularity_')), command)
        self.assertFalse(set(COMMANDS) & {'functions','function','compose_functions','import_functions','import_lore','compose_lore','compile_script','compile_worldinfo','bundle','compile_bot','ure_suite'})

    def test_internal_imports_exist(self):
        for path in (ROOT/'JAICE_CORE').glob('*.py'):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf8'))):
                if isinstance(node,ast.ImportFrom) and node.level and node.module:
                    self.assertTrue((ROOT/'JAICE_CORE'/(node.module+'.py')).is_file(), (path,node.module))

    def test_lorebook_template_reachable(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=registry(Workspace(tmp))
            item=r.call('template',{'template_id':'lorebook.static'})
            self.assertIsInstance(json.loads(item['source']),list)
            self.assertTrue(any(x['id']=='lorebook.static' for x in r.call('templates')['templates']))

    def test_lorebook_size_uses_utf8_and_not_bot_size(self):
        book=json.dumps({'entries':{'0':{'uid':0,'content':'é'*200000}}},ensure_ascii=False)
        self.assertIn('LOREBOOK_SIZE_LIMIT',{f['rule'] for f in analyze_text('book.json',book)['findings']})
        bot=json.dumps({'name':'Archivist','personality':'é'*200000,'scenario':'Room','first_mes':'*The archivist waits.*'},ensure_ascii=False)
        self.assertNotIn('LOREBOOK_SIZE_LIMIT',{f['rule'] for f in analyze_text('bot.json',bot)['findings']})

    def test_lorebook_entry_duplicate_uid(self):
        book=json.dumps({'entries':{'0':{'uid':1,'content':'One'},'1':{'uid':1,'content':'Two'}}})
        self.assertIn('LOREBOOK_DUPLICATE_UID',{f['rule'] for f in analyze_text('book.json',book)['findings']})

    def test_memory_trace_uses_simulator_turn(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws=Workspace(tmp);ws.write('s.js','context.character.scenario += "X";')
            result=trace_memory(ws,['s.js'],['a','b'],'Canon',True)
            self.assertEqual([t['number'] for t in result['turns']],[1,2])
            self.assertTrue(result['ready'])

    def test_avatar_direct_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws=Workspace(tmp)
            (Path(tmp)/'portrait.png').write_bytes((ROOT/'templates/assets/avatar_placeholder.png').read_bytes())
            result=inspect_avatar(ws,'portrait.png')
            self.assertTrue(result['valid'])
            self.assertEqual(result['format'],'PNG')

if __name__=='__main__':unittest.main()
