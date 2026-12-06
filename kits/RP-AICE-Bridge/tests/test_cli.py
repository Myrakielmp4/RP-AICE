import unittest,subprocess,sys,tempfile,json
from pathlib import Path
from test_conversion import tavern,meta
ROOT=Path(__file__).resolve().parents[1]
class CLI(unittest.TestCase):
    def run_cli(self,*args):return subprocess.run([sys.executable,str(ROOT/'bridge.py'),*map(str,args)],capture_output=True,text=True)
    def test_independent_conversion_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'source.json';out=Path(tmp)/'plan.json';src.write_text(json.dumps(tavern()))
            r=self.run_cli('convert',src,'--output',out);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            plan=json.loads(out.read_text());self.assertEqual(plan['target_platform'],'saucepan')
            self.assertNotEqual(self.run_cli('convert',src,'--output',out).returncode,0);self.assertEqual(json.loads(out.read_text()),plan)
            request=Path(tmp)/'request.json';candidate=Path(tmp)/'candidate.json';request.write_text(json.dumps({'draft':plan['draft'],'metadata':meta(),'reviewed':True}))
            self.assertEqual(self.run_cli('build-saucepan',request,'--output',candidate).returncode,0);self.assertEqual(json.loads(candidate.read_text())['access_level'],'private')
    def test_invalid_request_does_not_emit_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'source.json';out=Path(tmp)/'candidate.json';src.write_text('{}');self.assertNotEqual(self.run_cli('build-saucepan',src,'--output',out).returncode,0);self.assertFalse(out.exists())
