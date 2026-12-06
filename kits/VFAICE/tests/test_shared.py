import json, tempfile, unittest, subprocess, sys
from pathlib import Path
from VFAICE_CORE.review_metrics import scorecard,context_budget
from VFAICE_CORE.dialogue_naturalness import check_dialogue_revision
from VFAICE_CORE.trace_audit import audit_trace
from vfaice import load
class Shared(unittest.TestCase):
    def test_unscored(self):self.assertIsNone(scorecard('bot',{},[])['strict_score'])
    def test_blocker(self):
        r=scorecard('bot',{'compliance':'full'},[{'id':'x','dimension':'compliance','severity':'blocker','status':'open'}]);self.assertEqual(r['strict_score'],59)
    def test_coverage(self):self.assertTrue(scorecard('bot',{'compliance':'partial'},[])['provisional'])
    def test_budget_unknown(self):self.assertIsNone(context_budget({},[],4000)['scenarios']['typical']['overflow'])
    def test_budget_overflow(self):self.assertTrue(context_budget({'bot':5000},[],4000)['scenarios']['worst']['overflow'])
    def test_json_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json';p.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError):load(p)
    def test_json_nonfinite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json';p.write_text('{"a":1e999}')
            with self.assertRaises(ValueError):load(p)
    def test_cli(self):
        p=subprocess.run([sys.executable,'vfaice.py','audit','templates/character.json.example'],capture_output=True,text=True)
        self.assertEqual(p.returncode,0); self.assertFalse(json.loads(p.stdout)['native_validated'])
    def test_templates(self):
        from VFAICE_CORE.editor import audit
        for p in Path('templates').glob('*.json.example'):
            with self.subTest(p=p):self.assertEqual(audit(load(p))['status'],'reviewable')
if __name__=='__main__': unittest.main()
