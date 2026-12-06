import json, tempfile, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class TestTavernCLI(unittest.TestCase):
    def run_cli(self,*args):return subprocess.run([sys.executable,str(ROOT/'bridge.py'),*map(str,args)],capture_output=True,text=True,cwd=ROOT)
    def test_inspect(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'book.json';p.write_text('{"entries":{}}');r=self.run_cli('inspect-tavern-json',p);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['format'],'st-world-info')
    def test_compare(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'book.json';p.write_text('{"entries":{}}');q=Path(d)/'after.json';q.write_text('{"entries":{},"originalData":{}}');r=self.run_cli('compare-tavern-json',p,'--after',q);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['changes'],[{'path':'/originalData','kind':'added'}])
    def test_batch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'book.json';p.write_text('{"entries":{}}');e=Path(d)/'evidence.json';e.write_text('{"target":null}');r=self.run_cli('plan-tavern-reuse',p,'--evidence',e,'--today','2026-11-29');self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['targets']['target']['status'],'review_required')
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'book.json';p.write_text('{"entries":{}}');r=self.run_cli('inspect-tavern-json',p,'--output',p);self.assertNotEqual(r.returncode,0);self.assertEqual(p.read_text(),'{"entries":{}}')
