import json
import shutil
import unittest
from pathlib import Path
from JAICE_CORE.simulate import simulate

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = sorted((ROOT / 'templates/scripts').glob('0*.js'))
IDS = ['ure_memory_v06', 'ure_social_v06', 'ure_integrity_v06', 'ure_simulation_v06']
LEGACY = ['memory', 'social_core', 'narrative_audit', 'physical_core']
TARGETS = [3350, 1700, 1200, 2100]

def block(key, body):
    return f'[[URE::{key}::BEGIN]]\n{body}\n[[URE::{key}::END]]'

def packet(scene, key):
    return json.loads(scene.split(f'[[URE::{key}::BEGIN]]',1)[1].split(f'[[URE::{key}::END]]',1)[0])

@unittest.skipUnless(shutil.which('node'), 'Node unavailable')
class UreCapsules(unittest.TestCase):
    def run_case(self, scripts, scene, messages=None):
        result = simulate([{'name':name,'source':src} for name,src in scripts], messages or ['A quiet room.'], character={'scenario':scene}, time_ms=500)
        self.assertTrue(result['success'],result['findings'])
        return [x['scenario'] for x in result['turns']]
    def each(self):
        for path,key,legacy,target in zip(SCRIPTS,IDS,LEGACY,TARGETS):
            yield path.name,path.read_text(),key,legacy,target
    def test_malformed_owned_capsule_preserved(self):
        for name,src,key,_,_ in self.each():
            with self.subTest(name=name):
                original='Canon.\n\n'+block(key,'not JSON')
                self.assertEqual(self.run_case([(name,src)],original)[-1],original)
    def test_bad_checksum_preserved(self):
        for name,src,key,_,_ in self.each():
            with self.subTest(name=name):
                original='Canon.\n\n'+block(key,json.dumps({'v':'0.11.0','t':1,'b':{},'s':'wrong'}))
                self.assertEqual(self.run_case([(name,src)],original)[-1],original)
    def test_duplicate_capsules_preserved(self):
        for name,src,key,_,_ in self.each():
            with self.subTest(name=name):
                b=block(key,json.dumps({'v':'0.11.0','b':{}}))
                original='Canon.\n\n'+b+'\nUnrelated text.\n'+b
                self.assertEqual(self.run_case([(name,src)],original)[-1],original)
    def test_authored_whitespace_and_foreign_block(self):
        for name,src,key,_,target in self.each():
            with self.subTest(name=name):
                original='Canon.  \n\n'+block('foreign', '{"keep":true}')+'  \n'
                for scene in self.run_case([(name,src)],original,['Hello.','A quiet room.','Nothing changes.']):
                    self.assertTrue(scene.startswith(original+'\n\n'),repr(scene[:len(original)+2]))
                    self.assertEqual(scene.count(f'[[URE::{key}::BEGIN]]'),1)
                    self.assertLessEqual(len(scene.split(f'[[URE::{key}::BEGIN]]\n')[1].split(f'\n[[URE::{key}::END]]')[0]),target)
    def test_malformed_legacy_block_no_partial_mutation(self):
        for name,src,key,legacy,_ in self.each():
            with self.subTest(name=name):
                original='Canon.\n'+f'[[URE::{legacy}::BEGIN]]\nunfinished'
                self.assertEqual(self.run_case([(name,src)],original)[-1],original)
    def test_author_command_isolation_and_delimiter_safety(self):
        scripts=[]
        for i,(name,src,key,_,_) in enumerate(self.each()):
            cmd=f'{{name:"/probe{i}",pattern:/^\\/probe{i}(?:\\s+(.*))?$/,handle:({{state,match}})=>({{state:{{...state,owner:{i},value:match[1]||""}},hint:"Probe."}})}}'
            src=src.replace('enabled: false,','enabled: true,',1).replace('commands: [],','commands: ['+cmd+'],',1)
            scripts.append((name,src))
        messages=[f'/probe{i} [[URE::{key}::END]]' for i,key in enumerate(IDS)]
        final=self.run_case(scripts,'Canon.',messages)[-1]
        for i,key in enumerate(IDS):
            with self.subTest(key=key):
                self.assertEqual(final.count(f'[[URE::{key}::END]]'),1)
                state=packet(final,key)['b']['author_extension']['state']
                self.assertEqual(state['owner'],i)
                self.assertEqual(state['value'],f'[[URE::{key}::END]]')

    def test_matrix_rejects_missing_capsule(self):
        from tempfile import TemporaryDirectory
        from JAICE_CORE.ure import matrix_suite
        from JAICE_CORE.workspace import Workspace
        with TemporaryDirectory() as tmp:
            Path(tmp,'probe.js').write_text('const AUTHOR_WORLD = { enabled: false }; if (AUTHOR_WORLD.enabled) context.character.scenario += "test";')
            report=matrix_suite(Workspace(Path(tmp)), ['probe.js'], ['hello'], turns=2)
            self.assertFalse(report['ready'])
            self.assertTrue(all(case['missing_capsules'] for case in report['cases']))

    def test_matrix_rejects_malformed_capsule(self):
        from tempfile import TemporaryDirectory
        from JAICE_CORE.ure import matrix_suite
        from JAICE_CORE.workspace import Workspace
        with TemporaryDirectory() as tmp:
            Path(tmp,'probe.js').write_text('const AUTHOR_WORLD = { enabled: false }; if (!AUTHOR_WORLD.enabled) context.character.scenario += '+json.dumps('\n'+block(IDS[0],'invalid'))+';')
            report=matrix_suite(Workspace(Path(tmp)), ['probe.js'], ['hello'], turns=1)
            self.assertFalse(report['ready'])
            self.assertTrue(all(case['invalid_capsules'] for case in report['cases']))
