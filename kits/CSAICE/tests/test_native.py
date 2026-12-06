import unittest,subprocess,sys,json,tempfile,copy
from pathlib import Path
from native import validate_draft,new_draft
from json_io import strict_load
from review_metrics import scorecard
ROOT=Path(__file__).resolve().parents[1]
class DraftTests(unittest.TestCase):
 def drafts(self):return [json.loads(p.read_text()) for p in (ROOT/'templates').glob('*.editor.json')]
 def test_all_templates(self):
  for d in self.drafts():self.assertEqual(validate_draft(d),d)
 def test_unknown_field(self):
  d=self.drafts()[0];d['sections']['unsupported']=1
  with self.assertRaises(ValueError):validate_draft(d)
 def test_empty_title_and_bad_type(self):
  for bad in ('',12):
   d=self.drafts()[0];d['sections']['title']=bad
   with self.assertRaises(ValueError):validate_draft(d)
 def test_private_metadata_and_no_extensions(self):
  d=self.drafts()[0];d['review_only']['extensions']={'script':'never run'}
  with self.assertRaises(ValueError):validate_draft(d)
 def test_duplicate_json_and_score(self):
  with self.assertRaises(ValueError):strict_load('{"a":1,"a":2}')
  self.assertEqual(scorecard('bot',{'compliance':'partial'},[])['reviewed_coverage'],20)
 def test_cli_build_audit_and_no_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'draft.json';o=Path(t)/'out.json';d=self.drafts()[0];f.write_text(json.dumps(d));cmd=[sys.executable,str(ROOT/'tool.py'),'build',str(f),'--output',str(o)];self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text()),d);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)['native_verified'])
 def test_target_mismatch(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'draft.json';d=self.drafts()[0];d=new_draft('dreamgen' if d['target']!='dreamgen' else 'fictionlab','scenario',{'title':'A','premise':'B','openings':['C'],**({'mode':'roleplay'} if d['target']!='dreamgen' else {'player_role':'character'})});f.write_text(json.dumps(d));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True);self.assertNotEqual(r.returncode,0)

 def test_platform_specific_field(self):
  d=self.drafts()[0];field='formatting';d['sections'][field]=42
  with self.assertRaises(ValueError):validate_draft(d)


class CharSnapEditorTests(unittest.TestCase):
 def request(self):
  d=new_draft('charsnap','character',{'title':'Harbor','character_name':'Neris','description':'Lookout.','personality':'Calm.','premise':'Ferry moored.','openings':['Go.','Stay.'],'examples':['{{char}}: Not yet.'],'publication':'Public blurb','visibility':'private'})
  books={k:{'name':k,'entries':[{'name':'Seal','triggers':['seal'],'description':'Weather only.','type':'Item'}]} for k in ('a','b','c','d','e')}
  return {'draft':d,'selected_opening':1,'books':books,'creator_books':['a','b','c'],'player_book':'d'}
 def test_field_and_opening_conservation(self):
  from native import plan_charsnap
  q=self.request();before=copy.deepcopy(q);r=plan_charsnap(q);f=r['editor_fields']
  self.assertEqual(f['name'],'Neris');self.assertEqual(f['description'],'Lookout.');self.assertEqual(f['personality'],'Calm.');self.assertEqual(f['scenario'],'Ferry moored.');self.assertEqual(f['first_message'],'Stay.');self.assertEqual(r['alternative_openings'],['Go.']);self.assertEqual(f['creator_memo'],'Public blurb');self.assertEqual(q,before);self.assertFalse(r['native_verified'])
 def test_separate_association_scopes(self):
  from native import plan_charsnap
  r=plan_charsnap(self.request());self.assertEqual(r['creator_books'],['a','b','c']);self.assertEqual(r['player_book'],'d');self.assertEqual(r['unassigned_books'],['e']);self.assertEqual(r['context_inventory']['creator']['entries'],3);self.assertEqual(r['context_inventory']['optional_player']['entries'],1);self.assertIsNone(r['context_inventory']['selected'])
 def test_bad_associations(self):
  from native import plan_charsnap
  for patch in ({'creator_books':['a','b','c','d']},{'creator_books':['a','a']},{'player_book':'a'},{'player_book':'unknown'}):
   q=self.request();q.update(patch)
   with self.assertRaises(ValueError):plan_charsnap(q)
 def test_lore_limits_no_truncation(self):
  from native import plan_charsnap
  q=self.request();q['books']['a']['entries'][0]['description']='😀'*751;q['books']['e']['entries']*=201
  r=plan_charsnap(q);self.assertIn('a/0:description_length',r['delivery_blockers']);self.assertNotIn('e:entry_count',r['delivery_blockers']);self.assertIn('e:entry_count',r['source_findings']);self.assertEqual(r['source_books'],q['books'])
 def test_condition_is_not_active(self):
  from native import plan_charsnap
  q=self.request();q['books']['a']['entries'][0]['trigger_condition']='Only at dawn.'
  r=plan_charsnap(q);self.assertIn('a/0:trigger_condition_unverified',r['delivery_blockers']);self.assertEqual(r['source_books']['a']['entries'][0]['trigger_condition'],'Only at dawn.')
 def test_private_and_example_format_review(self):
  from native import plan_charsnap
  q=self.request();q['draft']['sections']['examples']=['Visitor: Hi.'];q['private_markers']=['Weather only.']
  r=plan_charsnap(q);self.assertIn('example_format_review',r['review_required']);self.assertIn('books/a/0/description',r['private_marker_fields']);self.assertFalse(r['complete_prompt_budget'])
 def test_cli_and_legacy(self):
  q=self.request()
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'request.json';f.write_text(json.dumps(q));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'plan-charsnap',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['player_book'],'d')
  self.assertEqual(validate_draft(q['draft']),q['draft'])
