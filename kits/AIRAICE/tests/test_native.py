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
   f=Path(t)/'card.json';f.write_text(json.dumps(create(dict(name='Ada',description='Archivist',first_mes='A bell rings.'))));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);a=json.loads(r.stdout);self.assertEqual(a['platform'],'AI Revival');self.assertEqual(a['platform_review'],['Review persona prompt compilation, macro expansion and import preview for truncation.', 'Preserve all independent greetings; keep lorebook and assets in the original, not silently deleted.', 'Verify rights, private workspace, model settings and public Persona Hub metadata separately.']);self.assertFalse(a['native_verified'])

 def test_target_policy_matches_bridge(self):
  from portable_limits import check_target
  c=create(dict(name='Ada',description='Archivist',first_mes='Hello'));self.assertEqual(check_target('airevival',c),c)

 def test_budget_policy(self):
  with self.assertRaisesRegex(ValueError,'30000'):create(dict(name='Ada',description='x'*30001,first_mes='Hello'))

 def test_target_rejects_over_limit(self):
  f=dict(name='Ada',description='Archivist',first_mes='Hello');f['first_mes']='x'*4001
  with self.assertRaises(ValueError):create(f)
  with tempfile.TemporaryDirectory() as t:
   from native import TEXT
   d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(f);o=Path(t)/'card.json';o.write_text(json.dumps({'spec':'chara_card_v2','spec_version':'2.0','data':d}));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(o)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0)
