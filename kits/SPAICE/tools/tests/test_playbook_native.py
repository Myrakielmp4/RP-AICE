import unittest,json,copy
from pathlib import Path
from uuid import UUID
from SPAICE_CORE.native import audit
from SPAICE_CORE.builder import build
FIXTURE=Path(__file__).parent/'fixtures/playbook_observed.synthetic.json'
def sample():return json.loads(FIXTURE.read_text())
def codes(d):return {f['rule'] for f in audit(d)['findings']}
def rules(d):return d['definition']['rules']['phase_1']
class NativePlaybook(unittest.TestCase):
 def test_native_null_templates(self):
  r=audit(sample());self.assertTrue(r['structure_ok'],r['findings']);self.assertFalse(r['native_verified']);self.assertNotIn('STATUS_TEMPLATE',codes(sample()))
 def test_counts(self):
  m=audit(sample())['metrics'];self.assertEqual(m['run_code_actions'],3);self.assertEqual(m['expression_actions'],1);self.assertEqual(m['referenced_chapters'],2);self.assertEqual(m['logic_rules'],12)
 def test_missing_action_target(self):
  d=sample();rules(d)[1]['actions'][0]['variable_id']='missing';self.assertIn('ACTION_VARIABLE',codes(d))
 def test_toggle_number(self):
  d=sample();rules(d)[2]['actions'][0]['variable_id']='number_1';self.assertIn('ACTION_TYPE',codes(d))
 def test_set_wrong_type(self):
  d=sample();rules(d)[1]['actions'][0]['value']['value']=1;self.assertIn('ACTION_VALUE',codes(d))
 def test_set_out_of_bounds(self):
  d=sample();rules(d)[2]['actions'][1]['value']['value']=101;self.assertIn('ACTION_VALUE',codes(d))
 def test_condition_target(self):
  d=sample();rules(d)[4]['condition']['condition']['variable_id']='missing';self.assertIn('CONDITION_VARIABLE',codes(d))
 def test_nested_chance(self):
  d=sample();rules(d)[9]['condition']['conditions'][0]['percent']=101;self.assertIn('CHANCE_RANGE',codes(d))
 def test_duplicate_rule(self):
  d=sample();d['definition']['rules']['phase_2'][0]['id']='item';self.assertIn('RULE_ID_DUPLICATE',codes(d))
 def test_code_budget(self):
  d=sample();rules(d)[1]['actions'].append({'type':'run_code','code':'return {}'});self.assertIn('SCRIPT_LIMIT',codes(d))
 def test_unobserved_action(self):
  d=sample();rules(d)[1]['actions'][0]={'type':'future_action'};r=audit(d);self.assertTrue(r['structure_ok']);self.assertIn('ACTION_UNOBSERVED',codes(d))
 def test_placeholder_expression(self):
  d=sample();rules(d)[2]['actions'][2]['expression']='Write a short Luau snippet that returns one value.';self.assertIn('EXPRESSION_PLACEHOLDER',codes(d))
 def test_chapter_reference(self):
  d=sample();d['definition']['starting_context']['lorebooks'][0]['chapters'][0]['chapter_id']='00000000-0000-4000-8000-000000000099';self.assertIn('CHAPTER_REFERENCE',codes(d))
 def test_lorebook_ids_mismatch(self):
  d=sample();d['lorebook_ids']=[];self.assertIn('LOREBOOK_REFERENCE',codes(d))
 def test_bad_nested_types(self):
  d=sample();rules(d)[0]['condition']['type']=[];self.assertFalse(audit(d)['structure_ok'])
 def test_prompt_template_invalid(self):
  d=sample();d['definition']['prompt_template']=123;self.assertIn('PROMPT_TEMPLATE',codes(d))
 def test_builder_new_uuid(self):
  d=sample();before=copy.deepcopy(d);r=build({'draft':d,'metadata':{},'reviewed':True});self.assertTrue(r['ready'],r['errors']);p=r['payload'];self.assertEqual(p['id'],p['image_id']);self.assertEqual(UUID(p['id']).version,4);self.assertEqual(p['lorebooks'],d['lorebooks']);self.assertEqual(d,before);self.assertFalse(r['native_verified'])
 def test_builder_requires_review(self):
  self.assertFalse(build({'draft':sample(),'metadata':{}})['ready'])
 def test_builder_blocks_unknown(self):
  d=sample();rules(d)[1]['actions'][0]={'type':'future_action'};self.assertFalse(build({'draft':d,'metadata':{},'reviewed':True})['ready'])
 def test_builder_explicit_uuid(self):
  id='00000000-0000-4000-8000-000000000099';r=build({'draft':sample(),'metadata':{'object_id':id},'reviewed':True});self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['id'],id);self.assertEqual(r['payload']['image_id'],id)
