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


class LorebookAuthoringTests(unittest.TestCase):
 def book(self):
  return {'name':'Harbor','scan_depth':0,'token_budget':400,'recursive_scanning':True,'entries':[{'name':'Port','keys':['port'],'secondary_keys':['storm'],'selective':True,'content':'é','enabled':False,'priority':9,'insertion_order':12,'case_sensitive':False},{'name':'Rule','keys':[],'constant':True,'content':'水'}]}
 def test_build_native_separate_book(self):
  from native import build_lorebook
  from copy import deepcopy
  b=self.book();snapshot=deepcopy(b);r=build_lorebook(b)
  self.assertEqual(r['scan_depth'],0);self.assertEqual(r['token_budget'],400);self.assertTrue(r['recursive_scanning'])
  for k,v in b['entries'][0].items():self.assertEqual(r['entries'][0][k],v)
  self.assertEqual(r['entries'][1]['priority'],100);self.assertTrue(r['entries'][1]['case_sensitive']);self.assertEqual(b,snapshot)
  self.assertEqual(build_lorebook(r),r)
 def test_unsupported_not_silently_removed(self):
  from native import build_lorebook
  for k,v in [('extensions',{'sticky':3}),('position','before_char'),('id',42)]:
   b=self.book();b['entries'][0][k]=v
   with self.assertRaises(ValueError):build_lorebook(b)
 def test_invalid_flags_and_keys(self):
  from native import build_lorebook
  for k,v in [('enabled',1),('priority',True),('keys',[]),('secondary_keys',[])]:
   b=self.book();b['entries'][0][k]=v
   with self.assertRaises(ValueError):build_lorebook(b)
 def test_import_mismatch_and_volume_visible(self):
  from native import audit_lorebook
  r=audit_lorebook(self.book())
  self.assertEqual(r['disabled_import_review'],[0]);self.assertTrue(r['import_activates_book']);self.assertFalse(r['native_verified'])
  self.assertEqual(r['context_inventory']['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
  self.assertEqual(r['context_inventory']['disabled']['entries'],1);self.assertEqual(r['context_inventory']['enabled_constant']['entries'],1)
 def observed(self):
  from native import build_lorebook
  b=build_lorebook(self.book());b.update(id=7,active=True)
  for i,e in enumerate(b['entries']):
   e['enable']=e.pop('enabled');e.update(id=i+30,lorebook_id=7)
  return b
 def test_reconcile_native_export_detects_reactivated_entry(self):
  from native import reconcile_lorebook
  o=self.observed();o['entries'][0]['enable']=True
  r=reconcile_lorebook({'expected':self.book(),'observed':o,'expected_active':False})
  self.assertFalse(r['same']);self.assertEqual(r['changed_entries'],{'0':['enabled']});self.assertTrue(r['active_changed'])
 def test_reconcile_preserves_disabled_and_ignores_only_storage_ids(self):
  from native import reconcile_lorebook
  r=reconcile_lorebook({'expected':self.book(),'observed':self.observed(),'expected_active':True})
  self.assertTrue(r['same']);self.assertFalse(r['native_verified'])
 def test_reconcile_incomplete_observation_rejected(self):
  from native import reconcile_lorebook
  o=self.observed();del o['entries'][0]['enable']
  with self.assertRaises(ValueError):reconcile_lorebook({'expected':self.book(),'observed':o,'expected_active':True})
 def test_cli_build_and_audit(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'book.json';o=Path(t)/'native.json';f.write_text(json.dumps(self.book()))
   c=[sys.executable,str(ROOT/'tool.py'),'build-lorebook',str(f),'--output',str(o)]
   r=subprocess.run(c,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
   r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit-lorebook',str(o)],capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['disabled_import_review'],[0])
 def test_existing_card_builder_unchanged(self):
  c=create({'name':'Ada','description':'Keeper','first_mes':'Hello'})
  self.assertEqual(validate(c),c)
  self.assertNotIn('character_book',c['data'])
