import unittest,subprocess,sys,json,tempfile
from pathlib import Path
from native import create,validate,strict_load
from review_metrics import scorecard
ROOT=Path(__file__).resolve().parents[1]
class NativeTests(unittest.TestCase):
 def test_valid(self):
  c=create({'name':'Mara','description':'Cartographer','first_mes':'The harbor bell rings.','alternate_greetings':['The door opens.']});self.assertEqual(validate(c),c)
 def test_reject_unsupported(self):
  for extra in ({'extensions':{'unknown':True}},{'character_book':{}},{'tags':[1]}):
   with self.assertRaises(ValueError):create(dict(name='Mara',description='Cartographer',first_mes='Hello',**extra))
 def test_empty_core_and_opening(self):
  for f in ({'name':'A','first_mes':'Hello'},{'name':'A','description':'A cartographer'}):
   with self.assertRaises(ValueError):create(f)
 def test_duplicate_json(self):
  with self.assertRaises(ValueError):strict_load('{"name":"A","name":"B"}')
 def test_score_coverage(self):
  r=scorecard('bot',{'compliance':'partial'},[]);self.assertEqual(r['reviewed_coverage'],20);self.assertEqual(r['full_coverage'],0)
 def test_cli_no_overwrite_and_roundtrip(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'fields.json';o=Path(t)/'card.json';f.write_text(json.dumps({'name':'A','description':'Cartographer','first_mes':'Hello'}));cmd=[sys.executable,str(ROOT/'tool.py'),'build',str(f),'--output',str(o)];self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)['native_verified'])

 def test_platform_audit_advisories(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'card.json';f.write_text(json.dumps(create(dict(name='Ada',description='Archivist',first_mes='A bell rings.'))));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);a=json.loads(r.stdout);self.assertEqual(a['platform'],'ChatterUI');self.assertEqual(a['platform_review'],['Review mobile context capacity against the selected local or remote model.', 'Review instruct formatting and sampler configuration separately from the character.', 'Verify JSON/PNG import, greeting selection and TTS independently on the installed version.']);self.assertFalse(a['native_verified'])
