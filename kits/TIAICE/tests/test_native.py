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
  d=self.drafts()[0];field='character_type';d['sections'][field]=42
  with self.assertRaises(ValueError):validate_draft(d)

 def test_tipsy_explicit_mode(self):
  d=self.drafts()[0];del d['sections']['character_type']
  with self.assertRaisesRegex(ValueError,'single or multi'):validate_draft(d)
 def test_tipsy_background_only_core_preserved(self):
  sections={'title':'Mara and Iona','character_type':'multi','background':'Mara keeps the ledger. Iona repairs engines. Neither has a clearance report.','openings':['Mara opens the ledger.','Iona puts down her toolbox.'],'publication':'Two harbor workers and a mystery.'}
  d=new_draft('tipsy','character',sections)
  self.assertEqual(d['sections'],sections)
 def test_tipsy_public_synopsis_not_core(self):
  with self.assertRaisesRegex(ValueError,'Character core'):new_draft('tipsy','character',{'title':'Mara','character_type':'single','publication':'A mystery.','openings':['Hello.']})

class TipsyContextInventoryTests(unittest.TestCase):
 def draft(self,**extra):
  return new_draft('tipsy','character',{'title':'Harbor','character_type':'multi','background':'Café ⚓','publication':'Public','cast':['Mara','Iona'],'openings':['Opening A','Opening B longer'],'examples':['Voice'],'tags':['sea'],**extra},{'creator_notes':'Private'})
 def inventory(self,d):
  from native import context_inventory
  return context_inventory(d)
 def test_background_public_and_review_are_distinct(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['groups']['background'],{'characters':6,'utf8_bytes':9})
  self.assertEqual(r['groups']['public_presentation'],{'characters':9,'utf8_bytes':9})
  self.assertEqual(r['groups']['review_only'],{'characters':7,'utf8_bytes':7})
 def test_modes_and_openings_remain_independent(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['character_type'],'multi')
  self.assertEqual(self.inventory(self.draft(character_type='single'))['character_type'],'single')
  self.assertEqual(r['opening_variants'],[{'index':0,'characters':9,'utf8_bytes':9},{'index':1,'characters':16,'utf8_bytes':16}])
  self.assertIsNone(r['selected_opening'])
 def test_cast_and_examples_do_not_count_as_background(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['groups']['authoring_source']['characters'],8)
  self.assertEqual(r['groups']['examples']['characters'],5)
 def test_duplicate_candidates_and_preservation(self):
  d=self.draft(description='Café ⚓',personality='  CAFÉ ⚓  ')
  original=copy.deepcopy(d)
  r=self.inventory(d)
  self.assertIn(['sections.background','sections.description'],r['exact_duplicates'])
  self.assertIn(['sections.background','sections.description','sections.personality'],r['normalized_matches'])
  self.assertEqual(d,original)
 def test_total_covers_all_text_leaves(self):
  d=self.draft()
  r=self.inventory(d)
  values=[v for area in ('sections','review_only') for raw in d[area].values() for v in (raw if isinstance(raw,list) else [raw]) if isinstance(v,str)]
  self.assertEqual(r['stored_text'],{'characters':sum(map(len,values)),'utf8_bytes':sum(len(v.encode('utf-8')) for v in values)})
 def test_native_limits_and_attachments_unknown(self):
  r=self.inventory(self.draft())
  self.assertIsNone(r['native_token_count'])
  self.assertIsNone(r['native_context_limit'])
  self.assertIsNone(r['attachment_activation'])
  self.assertFalse(r['native_verified'])
 def test_cli_retains_previous_fields(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'draft.json';f.write_text(json.dumps(self.draft()),encoding='utf-8')
   result=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True)
   self.assertEqual(result.returncode,0)
   r=json.loads(result.stdout)
   self.assertEqual(r['section_sizes']['background'],6)
   self.assertEqual(r['context_inventory']['groups']['background']['utf8_bytes'],9)
