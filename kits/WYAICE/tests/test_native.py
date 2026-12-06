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

class CharacterScenarioGreetingsTests(unittest.TestCase):
 def draft(self):
  return {'schema':'rp-aice.editor-draft/v1','target':'wyvern','kind':'character_scenario','sections':{'title':'The tide gate','premise':'{{scenarioChar "keeper"}} and {{scenarioChar "courier"}} shelter at the gate.','slots':[{'label':'Keeper','key':'keeper'},{'label':'Courier','key':'courier','pool':'Player choice'}],'openings':[{'name':'Storm','description':'The gate is closed.','messages':[{'sender':'keeper','content':'*{{char}} checks the latch.* "Wait here if you wish."'},{'sender':'courier','content':'"The road is flooded."'}]},{'name':'Clear sky','description':'The gate is open.','messages':[{'sender':'keeper','content':'"The path is open."'}],'linked_personas':['Traveler']}]},'review_only':{}}
 def test_structured_greetings_preserve_variants_senders_and_order(self):
  d=self.draft();self.assertEqual(validate_draft(d),d)
 def test_unknown_sender_refused(self):
  d=self.draft();d['sections']['openings'][0]['messages'][1]['sender']='other'
  with self.assertRaisesRegex(ValueError,'sender'):validate_draft(d)
 def test_duplicate_slot_key_refused(self):
  d=self.draft();d['sections']['slots'][1]['key']='keeper'
  with self.assertRaisesRegex(ValueError,'Duplicate slot key'):validate_draft(d)
 def test_greeting_message_limit(self):
  d=self.draft();d['sections']['openings'][0]['messages']=[{'sender':'keeper','content':f'Message {i}'} for i in range(20)]
  self.assertEqual(validate_draft(d),d)
  d['sections']['openings'][0]['messages'].append({'sender':'keeper','content':'Extra'})
  with self.assertRaisesRegex(ValueError,'20'):validate_draft(d)
 def test_mixed_legacy_structured_format_refused(self):
  d=self.draft();d['sections']['slots']=['Keeper','Courier']
  with self.assertRaisesRegex(ValueError,'structured'):validate_draft(d)
 def test_cli_build_and_review(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'scenario.json';o=Path(t)/'out.json';d=self.draft();f.write_text(json.dumps(d));base=[sys.executable,str(ROOT/'tool.py')]
   r=subprocess.run(base+['build',str(f),'--output',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout);self.assertEqual(json.loads(o.read_text()),d)
   r=subprocess.run(base+['audit',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout);self.assertFalse(json.loads(r.stdout)['native_verified'])
   r=subprocess.run(base+['audit-character',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout);result=json.loads(r.stdout);self.assertEqual(result['findings'],[]);self.assertEqual(result['host_mode'],'character')
 def test_legacy_flat_worksheet_still_reviewable(self):
  d=self.draft();d['sections']['slots']=['Keeper','Courier'];d['sections']['openings']=['The gate opens.'];self.assertEqual(validate_draft(d),d)
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'scenario.json';f.write_text(json.dumps(d));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit-character',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout);self.assertIn('unstructured_greeting_plan',[x['code'] for x in json.loads(r.stdout)['findings']])
