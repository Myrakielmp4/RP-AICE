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
  d=self.drafts()[0];field='definition';d['sections'][field]=42
  with self.assertRaises(ValueError):validate_draft(d)

 def test_new_platform_constraints(self):
  d=new_draft('xchar','persona',{'title':'Player','description':'Explorer'});d['sections']['openings']=['Hi']
  with self.assertRaises(ValueError):validate_draft(d)

class XcharDefinitionTests(unittest.TestCase):
 def test_advanced_definition_is_valid_core(self):
  sections={'title':'Archivist','definition':'A precise archivist who protects the archive.','openings':['The bell rings.']}
  d=new_draft('xchar','character',sections);self.assertEqual(d['sections'],sections)
 def test_blank_advanced_definition_not_core(self):
  with self.assertRaisesRegex(ValueError,'Character core'):new_draft('xchar','character',{'title':'Archivist','definition':'  ','openings':['The bell rings.']})
 def test_description_only_remains_valid(self):
  sections={'title':'Archivist','description':'Archivist','openings':['The bell rings.']};self.assertEqual(new_draft('xchar','character',sections)['sections'],sections)
 def test_advanced_definition_build_preserves_source(self):
  with tempfile.TemporaryDirectory() as t:
   d={'schema':'rp-aice.editor-draft/v1','target':'xchar','kind':'character','sections':{'title':'A','definition':'Facts and OOC rules.','openings':['Hello.','Welcome.']},'review_only':{'creator_notes':'Private note'}}
   f=Path(t)/'source.json';o=Path(t)/'out.json';f.write_text(json.dumps(d));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'build',str(f),'--output',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout);self.assertEqual(json.loads(o.read_text()),d)

class XcharContextInventoryTests(unittest.TestCase):
 def draft(self,**extra):
  return new_draft('xchar','character',{'title':'Neris','definition':'Café ⚓','publication':'Public','description':'Profile','openings':['Opening A','Opening B longer'],'response_settings':'Short','voice':'Quiet','memory_plan':'Review','examples':['Voice'],**extra},{'creator_notes':'Private'})
 def inventory(self,d):
  from native import context_inventory
  return context_inventory(d)
 def test_definition_profile_and_review_separate(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['groups']['definition'],{'characters':6,'utf8_bytes':9})
  self.assertEqual(r['groups']['profile_candidate']['characters'],7)
  self.assertEqual(r['groups']['public_presentation']['characters'],6)
  self.assertEqual(r['groups']['review_only']['characters'],7)
 def test_persona_description_has_separate_scope(self):
  d=new_draft('xchar','persona',{'title':'Player','description':'Explorer'})
  r=self.inventory(d)
  self.assertEqual(r['groups']['persona']['characters'],8)
  self.assertEqual(r['groups']['profile_candidate']['characters'],0)
  self.assertEqual(r['opening_variants'],[])
 def test_openings_independent(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['opening_variants'],[{'index':0,'characters':9,'utf8_bytes':9},{'index':1,'characters':16,'utf8_bytes':16}])
  self.assertIsNone(r['selected_opening'])
 def test_memory_plan_is_not_actual_memory(self):
  r=self.inventory(self.draft())
  self.assertEqual(r['groups']['memory_plan']['characters'],6)
  self.assertEqual(r['groups']['configuration']['characters'],10)
  self.assertIsNone(r['native_memory_scope'])
  self.assertIsNone(r['native_context_limit'])
  self.assertIsNone(r['native_token_count'])
  self.assertFalse(r['native_verified'])
 def test_duplicate_candidates_and_preservation(self):
  d=self.draft(description='Café ⚓',personality='  CAFÉ ⚓  ')
  original=copy.deepcopy(d)
  r=self.inventory(d)
  self.assertIn(['sections.definition','sections.description'],r['exact_duplicates'])
  self.assertIn(['sections.definition','sections.description','sections.personality'],r['normalized_matches'])
  self.assertEqual(d,original)
 def test_total_covers_all_text_leaves(self):
  d=self.draft()
  r=self.inventory(d)
  vals=[v for area in ('sections','review_only') for raw in d[area].values() for v in (raw if isinstance(raw,list) else [raw]) if isinstance(v,str)]
  self.assertEqual(r['stored_text'],{'characters':sum(map(len,vals)),'utf8_bytes':sum(len(v.encode('utf-8')) for v in vals)})
 def test_cli_retains_previous_fields_for_both_routes(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'draft.json'
   for d,kind in ((self.draft(),'character'),(new_draft('xchar','persona',{'title':'Player','description':'Explorer'}),'persona')):
    f.write_text(json.dumps(d),encoding='utf-8')
    result=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True)
    self.assertEqual(result.returncode,0,result.stdout)
    r=json.loads(result.stdout)
    self.assertEqual(r['kind'],kind)
    self.assertIn('section_sizes',r)
    self.assertEqual(r['context_inventory']['kind'],kind)
