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
   f=Path(t)/'card.json';f.write_text(json.dumps(create(dict(name='Ada',description='Archivist',first_mes='A bell rings.'))));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);a=json.loads(r.stdout);self.assertEqual(a['platform'],'CharacterVault');self.assertEqual(a['platform_review'],['Review visibility and creator rights before sharing or exporting cards.', 'Keep vault library metadata, private notes and reusable lorebooks separate.', 'Verify imported fields and re-export comparison; do not assume vault backup compatibility.']);self.assertFalse(a['native_verified'])


class VaultConservationTests(unittest.TestCase):
 def book(self):
  return {'name':'Harbor','extensions':{},'scan_depth':2,'token_budget':400,'recursive_scanning':True,'entries':[{'id':7,'keys':['harbor'],'secondary_keys':['storm'],'content':'Amber caution.','enabled':False,'insertion_order':10,'extensions':{'position':3},'selective':True},{'id':8,'keys':[],'content':'Ferry moored.','enabled':True,'constant':True,'insertion_order':20,'extensions':{}}]}
 def card(self):
  return create({'name':'Mara','description':'Ledger keeper','first_mes':'Welcome.','physical_description':'Slate-blue coat.','character_book':self.book()})
 def test_embedded_book_and_appearance_conserved(self):
  from copy import deepcopy
  b=self.book();f={'name':'Mara','description':'Keeper','first_mes':'Welcome.','physical_description':'Slate-blue coat.','character_book':b};old=deepcopy(f)
  c=create(f);self.assertEqual(c['data']['character_book'],b);self.assertEqual(c['data']['physical_description'],f['physical_description']);self.assertEqual(validate(c),c);self.assertEqual(f,old)
 def test_bare_book_import_candidate(self):
  from native import build_lorebook
  b=self.book();self.assertEqual(build_lorebook(b),b)
 def test_wrong_book_wrappers_rejected(self):
  from native import build_lorebook
  for x in ({'character_book':self.book()},{'entries':[],'extensions':{}},{'entries':{'0':{}},'extensions':{}}):
   with self.assertRaises(ValueError):build_lorebook(x)
 def test_book_flags_and_opaque_metadata(self):
  from native import build_lorebook
  b=self.book();b['entries'][0]['extensions']['foreign']={'a':True};self.assertEqual(build_lorebook(b),b)
  b['entries'][0]['enabled']=1
  with self.assertRaises(ValueError):build_lorebook(b)
 def test_link_conflict_preserves_both_versions(self):
  from native import review_link
  from copy import deepcopy
  b=self.book();c=self.card();c['data']['character_book']['entries'][0]['content']='Local variant.';q={'library_book':b,'card':c};old=deepcopy(q)
  r=review_link(q);self.assertFalse(r['same_book']);self.assertTrue(r['review_required']);self.assertEqual(r['card_book'],c['data']['character_book']);self.assertEqual(r['library_book'],b);self.assertEqual(q,old);self.assertFalse(r['native_verified']);self.assertIn('/entries/0/content',[x['path'] for x in r['changes']])
 def test_link_equal_not_native_sync(self):
  from native import review_link
  r=review_link({'library_book':self.book(),'card':self.card()});self.assertTrue(r['same_book']);self.assertFalse(r['native_verified']);self.assertFalse(r['link_exported'])
 def test_missing_book_is_not_empty_equivalent(self):
  from native import review_link
  c=create({'name':'Mara','description':'Keeper','first_mes':'Welcome.'})
  r=review_link({'library_book':self.book(),'card':c});self.assertIsNone(r['card_book']);self.assertTrue(r['review_required'])
 def test_cli_build_lorebook_and_readback(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'book.json';o=Path(t)/'out.json';f.write_text(json.dumps(self.book()))
   r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'build-lorebook',str(f),'--output',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(o.read_text()),self.book())
 def test_card_audit_does_not_count_private_metadata_as_core(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'card.json';f.write_text(json.dumps(self.card()))
   r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);a=json.loads(r.stdout);self.assertEqual(a['embedded_book']['entries'],2);self.assertEqual(a['embedded_book']['disabled'],1);self.assertFalse(a['native_verified'])
