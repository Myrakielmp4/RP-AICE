import unittest,subprocess,sys,json,tempfile,copy
from pathlib import Path
from native import validate_draft,new_draft
from json_io import strict_load
from review_metrics import scorecard
ROOT=Path(__file__).resolve().parents[1]
class DraftTests(unittest.TestCase):
 def drafts(self):return [json.loads(p.read_text()) for p in sorted((ROOT/'templates').glob('*.editor.json'))]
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
  d=self.drafts()[0];field='core_data';d['sections'][field]=42
  with self.assertRaises(ValueError):validate_draft(d)

 def test_new_platform_constraints(self):
  d=new_draft('muahai','xcard',{'title':'A','core_data':'B','look_like':'C'});d['sections']['core_data']=''
  with self.assertRaises(ValueError):validate_draft(d)

 def test_muah_core_data_is_character_definition(self):
  sections={'title':'Archivist','core_data':"Ada's duty is to protect the archive.",'openings':['Ada waits.'],'look_like':'Grey hair'}
  self.assertEqual(new_draft('muahai','character',sections)['sections'],sections)
 def test_muah_look_like_alone_not_definition(self):
  with self.assertRaises(ValueError):new_draft('muahai','character',{'title':'A','look_like':'Grey hair','openings':['Hello.']})

class MuahContextInventoryTests(unittest.TestCase):
 def draft(self,**extra):
  return new_draft('muahai','character',{'title':'Iona','core_data':'Café ⚓','look_like':'Grey hair','openings':['Opening A','Opening B longer'],**extra},{'creator_notes':'Private note'})
 def inventory(self,d):
  from native import context_inventory
  return context_inventory(d)
 def test_core_and_visual_are_separate(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['groups']['core_data'],{'characters':6,'utf8_bytes':9})
  self.assertEqual(r['groups']['visual'],{'characters':9,'utf8_bytes':9})
  self.assertEqual(r['groups']['review_only']['characters'],12)
 def test_openings_are_independent_candidates(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['opening_variants'],[{'index':0,'characters':9,'utf8_bytes':9},{'index':1,'characters':16,'utf8_bytes':16}])
  self.assertIsNone(r['selected_opening'])
  self.assertIsNone(r['native_token_count'])
  self.assertFalse(r['native_verified'])
 def test_exact_and_normalized_duplicates_are_distinct(self):
  r=self.inventory(self.draft(description='Café ⚓',personality='  CAFÉ ⚓  '))
  self.assertIn(['sections.core_data','sections.description'],r['exact_duplicates'])
  self.assertIn(['sections.core_data','sections.description','sections.personality'],r['normalized_matches'])
 def test_stored_total_counts_all_text_once(self):
  d=self.draft(examples=['One','Two'],tags=['tag'],publication='Public')
  r=self.inventory(d)
  vals=[v for area in ('sections','review_only') for raw in d[area].values() for v in (raw if isinstance(raw,list) else [raw]) if isinstance(v,str)]
  self.assertEqual(r['stored_text'],{'characters':sum(map(len,vals)),'utf8_bytes':sum(len(v.encode('utf-8')) for v in vals)})
 def test_xcard_has_no_invented_opening_or_token_count(self):
  d=new_draft('muahai','xcard',{'title':'Iona','core_data':'Core','look_like':'Visual'})
  r=self.inventory(d)
  self.assertEqual(r['opening_variants'],[])
  self.assertIsNone(r['selected_opening'])
  self.assertFalse(r['native_verified'])
 def test_inventory_preserves_input(self):
  d=self.draft(description='  CAFÉ ⚓  ')
  original=copy.deepcopy(d)
  self.inventory(d)
  self.assertEqual(d,original)
 def test_cli_audit_includes_inventory_without_replacing_old_fields(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'draft.json';f.write_text(json.dumps(self.draft()),encoding='utf-8')
   result=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True)
   self.assertEqual(result.returncode,0)
   r=json.loads(result.stdout)
   self.assertEqual(r['section_sizes']['core_data'],6)
   self.assertEqual(r['context_inventory']['groups']['core_data']['utf8_bytes'],9)
