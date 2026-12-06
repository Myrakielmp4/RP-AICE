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
  d=self.drafts()[0];field='lore';d['sections'][field]=42
  with self.assertRaises(ValueError):validate_draft(d)

 def test_audit_distinguishes_worksheet_from_studio_identity_and_visibility(self):
  d=new_draft('animegf','character',{'title':'The Harbor Relay','personality':'Cautious archivist','openings':['The bell rings.'],'visibility':'friends only'})
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'draft.json';f.write_text(json.dumps(d));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);report=json.loads(r.stdout)
  self.assertIn('character_name',report['studio_mapping_pending']);self.assertIn('description',report['studio_mapping_pending']);self.assertIn('visibility',report['studio_mapping_pending'])
 def test_audit_recognizes_documented_visibility(self):
  for visibility in ('Public','unlisted','private'):
   d=new_draft('animegf','character',{'title':'The Harbor Relay','character_name':'Iona','description':'Cautious archivist','openings':['The bell rings.'],'visibility':visibility})
   with tempfile.TemporaryDirectory() as t:
    f=Path(t)/'draft.json';f.write_text(json.dumps(d));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);report=json.loads(r.stdout)
   self.assertEqual(report['studio_mapping_pending'],[]);self.assertFalse(report['native_verified'])


class StudioTransferTests(unittest.TestCase):
 def source(self):
  return new_draft('animegf','character',{'title':'The Harbor Relay','character_name':'Iona','description':'Mechanic.','personality':'Cautious.','premise':'Ferry moored.','lore':'Amber advisory.','openings':['Go.','Stay.'],'examples':['Visitor: Ready?\\nIona: Not yet.'],'visibility':'private','tagline':'Harbor story','tags':['harbor']},{'creator_notes':'Private notes','system_prompt':'Preserve agency.'})
 def test_combined_core_and_independent_openings(self):
  from native import plan_studio
  d=self.source();old=copy.deepcopy(d);r=plan_studio({'draft':d,'selected_opening':1})
  f=r['editor_fields'];self.assertEqual(f['name'],'Iona');self.assertEqual(f['title'],'The Harbor Relay')
  self.assertEqual(f['description'],'Mechanic.\n\nCautious.');self.assertEqual(f['greeting'],'Stay.');self.assertEqual(f['alternate_greetings'],['Go.']);self.assertEqual(f['visibility'],'Private');self.assertEqual(r['unplaced_sections'],['premise']);self.assertEqual(r['review_only'],d['review_only']);self.assertEqual(d,old)
 def test_explicit_placement_no_lost_text(self):
  from native import plan_studio
  d=self.source();r=plan_studio({'draft':d,'selected_opening':0,'placements':{'premise':'lore','review_only/system_prompt':'description'}})
  self.assertEqual(r['editor_fields']['lore'],'Amber advisory.\n\nFerry moored.');self.assertEqual(r['editor_fields']['description'],'Mechanic.\n\nCautious.\n\nPreserve agency.')
  self.assertEqual(r['unplaced_sections'],[]);self.assertEqual(r['unplaced_review_only'],['creator_notes']);self.assertFalse(r['native_verified'])
 def test_missing_identity_not_filled_by_title(self):
  from native import plan_studio
  d=self.source();del d['sections']['character_name'];r=plan_studio({'draft':d,'selected_opening':0})
  self.assertEqual(r['editor_fields']['name'],'');self.assertIn('character_name',r['delivery_blockers'])
 def test_placements_not_allowed_to_publish_private_metadata(self):
  from native import plan_studio
  for mapping in ({'review_only/creator_notes':'description'},{'premise':'tagline'},{'openings':'lore'},{'unknown':'description'}):
   with self.assertRaises(ValueError):plan_studio({'draft':self.source(),'selected_opening':0,'placements':mapping})
 def test_counter_per_opening_and_public_metadata_excluded(self):
  from native import plan_studio
  d=self.source();r=plan_studio({'draft':d,'selected_opening':1})
  inv=r['context_inventory'];self.assertEqual(inv['permanent']['body_chars'],len('Iona')+len('Mechanic.\n\nCautious.'))
  self.assertEqual(inv['opening_totals'][1]['body_chars']-inv['opening_totals'][0]['body_chars'],2)
  self.assertEqual(inv['opening_totals'][1]['body_chars'],inv['permanent']['body_chars']+len('Stay.')+len(d['sections']['lore'])+sum(map(len,d['sections']['examples'])))
  self.assertFalse(r['complete_prompt_budget']);self.assertIsNone(r['native_free_fit'])
 def test_examples_are_not_native_structured_exchanges(self):
  from native import plan_studio
  d=self.source();r=plan_studio({'draft':d,'selected_opening':0})
  self.assertEqual(r['editor_fields']['message_examples'],d['sections']['examples']);self.assertIn('structured_examples_review',r['review_required'])
 def test_public_marker_in_combined_fields(self):
  from native import plan_studio
  d=self.source();d['sections']['visibility']='Unlisted';r=plan_studio({'draft':d,'selected_opening':0,'private_markers':['Mechanic.\n\nCautious.']})
  self.assertIn('description',r['private_marker_fields']);self.assertTrue(r['publication_blocked_by_markers'])
 def test_cli_plan_and_existing_worksheet(self):
  d=self.source()
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'request.json';f.write_text(json.dumps({'draft':d,'selected_opening':0}));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'plan-studio',str(f)],capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['editor_fields']['name'],'Iona')
  self.assertEqual(validate_draft(d),d)
