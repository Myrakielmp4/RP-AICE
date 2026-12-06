import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from crushon_engine import audit_world,simulate,compare_worlds,audit_character,audit_bundle,plan_editor,context_budget,check_cases
ROOT=Path(__file__).resolve().parents[1]
def world():return json.loads((ROOT/'templates/world_card.native.json').read_text())
def char():
 d=json.loads((ROOT/'templates/character.editor.json').read_text());d['sections'].update(title='Ada',character_name='Ada',description='Ada repairs boats.',personality='Calm and meticulous.',premise='A storm approaches.',openings=['Ada waves.','Ada checks the ropes.'],publication='A harbor adventure.');return d
def add(w,name,key,priority=3,desc='Extra lore.'):
 w['notes'][0]['items'].append(dict(name=name,description=desc,trigger_mode='keyword',key_words=[key],priority_level=priority));return w
class EngineTests(unittest.TestCase):
 def test_literal_substring_case_and_punctuation(self):
  w=add(world(),'Iron','iron');self.assertEqual(simulate(w,'NORTH PIER! ironing')['candidates'],['rules/Harbor law','locations/North Pier','locations/Iron'])
 def test_phrase_and_width(self):
  w=add(world(),'Letter','A');self.assertNotIn('locations/North Pier',simulate(w,'north old pier')['candidates']);self.assertNotIn('locations/Letter',simulate(w,'Ａ')['candidates'])
 def test_always_on_no_recursion(self):
  w=add(world(),'Storm','storm');self.assertEqual(simulate(w,'Hello')['candidates'],['rules/Harbor law'])
 def test_normalized_empty_key(self):
  w=add(world(),'Bad','...');self.assertRaises(ValueError,simulate,w,'Hello')
 def test_priority_and_whole_note(self):
  w=add(world(),'Low','pier',1);costs={'rules/Harbor law':8,'locations/North Pier':10,'locations/Low':2};r=simulate(w,'North Pier',budget=10,costs=costs);self.assertEqual(r['selected'],['rules/Harbor law','locations/Low']);self.assertEqual(r['dropped'],['locations/North Pier']);self.assertEqual(r['used'],10);self.assertFalse(r['native_verified']);self.assertTrue(r['selection_uncertain'])
 def test_tie_is_uncertain(self):
  w=add(world(),'Tie','pier');costs={'rules/Harbor law':1,'locations/North Pier':3,'locations/Tie':3};r=simulate(w,'North Pier',budget=4,costs=costs);self.assertTrue(r['selection_uncertain']);self.assertNotEqual(r['selected'],r['reverse_tie_selected'])
 def test_exact_costs_and_types(self):
  for costs in ({},{'rules/Harbor law':True,'locations/North Pier':3},{'rules/Harbor law':1,'locations/North Pier':3,'extra':1}):self.assertRaises(ValueError,simulate,world(),'hi',budget=5,costs=costs)
 def test_audit_collision_and_duplicate(self):
  w=add(world(),'Dup','pier',desc=world()['notes'][0]['items'][0]['description']);codes={f['code'] for f in audit_world(w)['findings']};self.assertTrue({'keyword_overlap','duplicate_body'}<=codes)
 def test_audit_short_and_always_on(self):
  w=add(world(),'Short','a');self.assertIn('short_keyword',{f['code'] for f in audit_world(w)['findings']})
 def test_compare_body_change(self):
  w=world();v=copy.deepcopy(w);v['notes'][0]['items'][0]['description']='New information.';r=compare_worlds(w,v,['North Pier','hello']);self.assertEqual(r['changed'],['locations/North Pier']);self.assertEqual(r['turns'][0]['changed_candidates'],['locations/North Pier'])
 def test_compare_removal(self):
  w=world();v=copy.deepcopy(w);v['notes'].pop(0);r=compare_worlds(w,v,['North Pier']);self.assertEqual(r['turns'][0]['lost'],['locations/North Pier'])
 def test_cases_positive_negative_and_bad_expected(self):
  c=[{'text':'North Pier','required':['locations/North Pier'],'forbidden':[]},{'text':'Hello','required':[],'forbidden':['locations/North Pier']}];self.assertTrue(check_cases(world(),c)['passed']);c[1]['required']=['locations/North Pier'];c[1]['forbidden']=[];self.assertFalse(check_cases(world(),c)['passed']);c[1]['required']=['typo'];self.assertRaises(ValueError,check_cases,world(),c)
 def test_character_duplicates_and_agency(self):
  d=char();d['sections']['openings']=['{{user}} says hello.']*2;codes={f['code'] for f in audit_character(d)['findings']};self.assertTrue({'duplicate_opening','player_agency_hint'}<=codes)
 def test_bundle_private_world_and_confidentiality(self):
  d=char();w=world();r=audit_bundle(d,[w],character_visibility='public',world_visibility='private',private_literals=['Ada repairs boats.']);self.assertIn('private_world_attachment',{f['code'] for f in r['findings']});d['sections']['publication']='Ada repairs boats.';r=audit_bundle(d,[w],private_literals=['Ada repairs boats.']);self.assertIn('private_literal_exposed',{f['code'] for f in r['findings']});self.assertRaises(ValueError,audit_bundle,d,[w,w])
 def test_bundle_world_duplication(self):
  d=char();w=world();d['sections']['description']=w['notes'][0]['items'][0]['description'];self.assertIn('core_lore_duplicate',{f['code'] for f in audit_bundle(d,[w])['findings']})
 def test_editor_preserves_unmapped_and_alternates(self):
  d=char();d['review_only']['system_prompt']='Private instruction';d['sections']['history']='Old history';r=plan_editor(d,[world()],opening_index=1);self.assertEqual(r['editor_fields']['greeting'],d['sections']['openings'][1]);self.assertEqual(r['alternate_openings'],[d['sections']['openings'][0]]);self.assertEqual(r['review_only'],d['review_only']);self.assertEqual(r['unmapped_sections']['history'],'Old history');self.assertNotIn('Private instruction',json.dumps(r['editor_fields']));self.assertFalse(r['native_verified']);self.assertRaises(ValueError,plan_editor,d,[],opening_index=True)
 def test_editor_explicit_appearance(self):
  d=char();d['sections']['appearance']='Tall, with a scar over the left eyebrow.'
  r=plan_editor(d,[])
  self.assertEqual(r['editor_fields']['appearance'],d['sections']['appearance'])
  self.assertEqual(r['mapped_sections']['appearance'],'appearance')
  self.assertNotIn('appearance',r['unmapped_sections'])
  self.assertNotIn(d['sections']['appearance'],r['editor_fields']['personality'])
 def test_editor_blank_name_falls_back_to_title(self):
  d=char();d['sections']['character_name']='   '
  self.assertEqual(plan_editor(d,[])['editor_fields']['name'],'Ada')
 def test_editor_distinct_title_not_marked_transferred(self):
  d=char();d['sections']['title']='Storm at the harbor'
  r=plan_editor(d,[])
  self.assertEqual(r['editor_fields']['name'],'Ada')
  self.assertNotIn('title',r['mapped_sections'])
  self.assertEqual(r['unmapped_sections']['title'],'Storm at the harbor')
 def test_editor_world_candidate_not_free_runtime(self):
  w=world();r=plan_editor(char(),[w])
  self.assertEqual(r['world_candidate'],w)
  self.assertEqual(r['world_candidate_status'],'archival_only_pending_free_evidence')
  self.assertFalse(r['free_runtime_verified'])
 def test_editor_without_world_has_no_attachment_dependency(self):
  r=plan_editor(char(),[])
  self.assertIsNone(r['world_candidate'])
  self.assertEqual(r['world_candidate_status'],'not_requested')
  self.assertFalse(r['free_runtime_verified'])
 def test_budget(self):
  r=context_budget(1000,{'definition':300,'history':200,'response':100,'overhead':50},200);self.assertEqual(r['remaining'],150);self.assertRaises(ValueError,context_budget,1000,{'definition':-1},200)
 def test_cli_and_failed_case(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'request.json';p.write_text(json.dumps({'world':world(),'cases':[{'text':'hello','required':['locations/North Pier'],'forbidden':[]}]}));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'test-world',str(p)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)['passed'])
 def test_editor_core_and_nonruntime_intro(self):
  d=char();r=plan_editor(d,[]);self.assertIn(d['sections']['description'],r['editor_fields']['personality']);self.assertIn(d['sections']['personality'],r['editor_fields']['personality']);self.assertNotIn(d['sections']['publication'],r['editor_fields']['personality']);self.assertEqual(r['mapped_sections']['description'],'personality')
 def test_public_definition_list_leaks(self):
  d=char();d['sections']['examples']=['Sensitive content'];r=audit_bundle(d,[],definition_visible=True,private_literals=['Sensitive content']);self.assertIn('private_literal_exposed',{f['code'] for f in r['findings']});self.assertNotIn('Sensitive content',json.dumps(r))
 def test_budget_regression(self):
  w=world();v=copy.deepcopy(w);v['notes'][0]['items'][0]['priority_level']=5;c={'locations/North Pier':3,'rules/Harbor law':3};r=compare_worlds(w,v,['North Pier'],budget=3,before_costs=c,after_costs=c);self.assertEqual(r['turns'][0]['selection_gained'],['locations/North Pier']);self.assertEqual(r['turns'][0]['selection_lost'],['rules/Harbor law']);self.assertTrue(r['turns'][0]['selection_uncertain'])
 def test_observation_review(self):
  from crushon_engine import compare_observed
  w=world();r=compare_observed(w,[{'text':'North Pier','active':['rules/Harbor law'],'model':'Example model','context':'new private chat; chip observed'}]);self.assertEqual(r['turns'][0]['candidate_not_observed'],['locations/North Pier']);self.assertFalse(r['native_verified']);self.assertRaises(ValueError,compare_observed,w,[{'text':'hi','active':['not a note'],'model':'x','context':'x'}])
