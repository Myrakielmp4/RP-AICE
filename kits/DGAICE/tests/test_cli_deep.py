import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class DeepCLI(unittest.TestCase):
 def cli(self,cmd,*args):
  return subprocess.run([sys.executable,str(ROOT/'tool.py'),cmd,*map(str,args)],capture_output=True,text=True,timeout=10)
 def test_all_deep_templates(self):
  for cmd in ('structure-draft','audit-scenario','preview-opening','context-budget','compare-scenario','test-openings','plan-editor','compare-observed'):
   with self.subTest(command=cmd):
    p=ROOT/'templates'/f'{cmd}.request.json';r=self.cli(cmd,p);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertFalse(json.loads(r.stdout)['native_verified'])
 def test_output_exclusive(self):
  with tempfile.TemporaryDirectory() as t:
   p=ROOT/'templates'/'structure-draft.request.json';out=Path(t)/'scenario.json';r=self.cli('structure-draft',p,'--output',out);self.assertEqual(r.returncode,0,r.stdout);original=out.read_bytes();self.assertNotEqual(self.cli('structure-draft',p,'--output',out).returncode,0);self.assertEqual(out.read_bytes(),original)
 def test_negative_case_exit_code(self):
  q=json.loads((ROOT/'templates'/'test-openings.request.json').read_text());q['cases'][0]['player_texts']=[]
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'test.json';p.write_text(json.dumps(q));r=self.cli('test-openings',p);self.assertEqual(r.returncode,1,r.stdout);self.assertFalse(json.loads(r.stdout)['all_passed'])
 def test_version(self):
  self.assertEqual(json.loads(self.cli('version').stdout)['version'], (Path(__file__).resolve().parents[1] / 'VERSION.txt').read_text().splitlines()[0].removeprefix('V '))
