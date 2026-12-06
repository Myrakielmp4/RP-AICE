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


class PersonaWindowTests(unittest.TestCase):
 def source(self):
  return {'name':'Mara','system_message':'Respect player agency. Record amber as caution.','greetings':['Hello.','Welcome.'],'essential_spans':{'agency':'Respect player agency.','canon':'amber as caution'}}
 def test_direct_fields_conserve_source(self):
  from native import plan_persona
  from copy import deepcopy
  s=self.source();old=deepcopy(s);r=plan_persona(s)
  self.assertEqual(r['editor_fields'],{k:s[k] for k in ('name','system_message','greetings')})
  self.assertTrue(r['free_reference_fit']);self.assertTrue(r['storage_reference_fit'])
  self.assertEqual(r['span_status'],{'agency':'within_free_prefix','canon':'within_free_prefix'});self.assertEqual(r['free_blockers'],[])
  self.assertFalse(r['native_verified']);self.assertEqual(s,old)
 def test_stored_tail_not_available_on_free_reference(self):
  from native import plan_persona
  s=self.source();s['system_message']='Respect player agency. '+'x'*4000+'amber as caution'
  r=plan_persona(s);self.assertTrue(r['storage_reference_fit']);self.assertFalse(r['free_reference_fit']);self.assertEqual(r['span_status']['canon'],'outside_free_prefix')
  self.assertIn('system_message_exceeds_free_reference',r['free_blockers']);self.assertEqual(r['editor_fields']['system_message'],s['system_message'])
 def test_utf16_boundary_and_full_span(self):
  from native import plan_persona
  s=self.source();s['system_message']='😀'*1999+'abcd';s['essential_spans']={'whole':'abcd','partial':'ab','absent':'not here'}
  r=plan_persona(s);self.assertEqual(r['system_message_volume']['utf16_units'],4002)
  self.assertEqual(r['span_status'],{'whole':'outside_free_prefix','partial':'within_free_prefix','absent':'absent'})
 def test_storage_and_opening_limits_no_truncation(self):
  from native import plan_persona
  s=self.source();s['system_message']='x'*140001;s['greetings']=['x'*4001]+['Hi']*11
  r=plan_persona(s);self.assertFalse(r['storage_reference_fit']);self.assertFalse(r['greeting_reference_fit'])
  self.assertIn('too_many_alternate_greetings',r['delivery_blockers']);self.assertEqual(r['editor_fields']['greetings'],s['greetings'])
 def test_public_marker_checks_and_unknown_fields(self):
  from native import plan_persona
  s=self.source();s['private_markers']=['Welcome'];r=plan_persona(s);self.assertIn('greetings/1',r['private_marker_fields'])
  s['character_book']={}
  with self.assertRaises(ValueError):plan_persona(s)
 def test_empty_critical_spans_not_accepted(self):
  from native import plan_persona
  s=self.source();s['essential_spans']={}
  with self.assertRaises(ValueError):plan_persona(s)
 def test_card_source_inventory_is_not_compiled_preview(self):
  from native import audit_import_card
  c=create({'name':'Mara','description':'x'*5000,'first_mes':'Hello {{user}}','system_prompt':'{{original}} {{char}}','creator_notes':'Private note','post_history_instructions':'Preserve evidence.'})
  r=audit_import_card(c);self.assertIsNone(r['native_free_fit']);self.assertIn('system_prompt',r['original_macro_fields'])
  self.assertTrue(r['post_history_relocated']);self.assertNotIn('creator_notes',r['compiled_source_fields']);self.assertEqual(r['greeting_inventory'][0]['body_chars'],14)
 def test_cli_direct_plan(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'persona.json';f.write_text(json.dumps(self.source()))
   r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'plan-persona',str(f)],capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertTrue(json.loads(r.stdout)['free_reference_fit'])
 def test_legacy_transport_unchanged(self):
  c=create({'name':'Mara','description':'x'*5000,'first_mes':'Hello'});self.assertEqual(validate(c),c)
