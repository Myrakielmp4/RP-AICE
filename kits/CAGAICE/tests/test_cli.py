import json, tempfile, subprocess, sys, unittest
from pathlib import Path
from test_resources import bundle,book
ROOT=Path(__file__).resolve().parents[1]
class Cli(unittest.TestCase):
 def invoke(self,*args):return subprocess.run([sys.executable,str(ROOT/'tool.py'),*map(str,args)],capture_output=True,text=True)
 def test_build_audit_compare_and_no_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   t=Path(t);f=t/'fields.json';o=t/'card.json';b=t/'book.json';b.write_text(json.dumps(book()));f.write_text(json.dumps({'name':'Ada','description':'Archivist','first_mes':'Hello'}));args=['build-card',f,'--card-version','v3','--book',b,'--output',o];r=self.invoke(*args);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertNotEqual(self.invoke(*args).returncode,0);a=self.invoke('audit-card',o);self.assertEqual(a.returncode,0,a.stdout);self.assertTrue(json.loads(self.invoke('compare',o,o).stdout)['same'])
 def test_failed_simulation_nonzero(self):
  with tempfile.TemporaryDirectory() as t:
   t=Path(t);f=t/'bundle.json';c=t/'cases.json';f.write_text(json.dumps(bundle()));c.write_text(json.dumps([{'launcher':'one','messages':['quiet'],'window':1,'expected':['card:mara:1']} ]));r=self.invoke('simulate',f,c);self.assertNotEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)['cases'][0]['pass'])
 def test_duplicate_json_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'fields.json';f.write_text('{"name":"A","name":"B"}');self.assertNotEqual(self.invoke('build-card',f).returncode,0)
