import unittest, copy
from bridge_core.portable_contract import create
from bridge_core.editor_targets import plan_editor,build_editor
from bridge_core.editor_contract import new_draft
from bridge_core.crushon_world import plan_world,build_world
from bridge_core.crushon_contract import validate_world

class Wave4(unittest.TestCase):
 def source(self):
  return create({'name':'Ada','description':'Archivist','personality':'Curious','scenario':'A missing map','first_mes':'A bell rings.','alternate_greetings':['The door opens.'],'mes_example':'Ada: Look.','creator_notes':'Private','system_prompt':'Keep agency','tags':['mystery']})
 def test_editor_targets(self):
  for t in ('spicychat','moescape','crushon'):
   s=self.source();p=plan_editor({'source':s,'target':t});d=p['draft'];self.assertEqual(d['sections']['description'],'Archivist');self.assertEqual(d['sections']['openings'],['A bell rings.','The door opens.']);self.assertEqual(d['review_only']['creator_notes'],'Private');self.assertEqual({x['source'] for x in p['mapping']},{'/data/'+k for k in s['data']})
   r=dict(source=s,target=t,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},draft=d);self.assertTrue(build_editor(r)['ready']);r['draft']['sections']['openings'].pop();self.assertFalse(build_editor(r)['ready'])
 def test_lore_is_separate(self):
  for t in ('spicychat','moescape'):
   self.assertEqual(new_draft(t,'lorebook',{'title':'Port','entries':[{'name':'Port','keywords':['port'],'content':'harbor'}],'activation_plan':'Keyword port'})['kind'],'lorebook')
   with self.assertRaises(ValueError):new_draft(t,'lorebook',{'title':'Port','entries':[],'activation_plan':'Keyword port'})
 def world(self):
  return {'spec':'crushon_world_card','spec_version':'1.0','name':'Port','introduction':'A harbor','notes':[{'note_type':'locations','items':[{'name':'Harbor','description':'A safe harbor','trigger_mode':'keyword','key_words':['harbor'],'priority_level':3}]}]}
 def test_world_roundtrip(self):
  s=self.world();p=plan_world({'source':s});r=dict(source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},world=p['draft']);self.assertEqual(build_world(r)['payload'],s);r['world']['notes'][0]['items'][0]['description']='Changed';self.assertFalse(build_world(r)['ready'])
 def test_world_reject_invalid(self):
  for k,v in [('priority_level',True),('priority_level',6),('key_words',[]),('trigger_mode','regex'),('script','x')]:
   s=self.world();s['notes'][0]['items'][0][k]=v
   with self.assertRaises(ValueError):validate_world(s)
 def test_world_info_explicit_mapping(self):
  s={'entries':{'1':{'key':['port'],'content':'A harbor','comment':'Harbor','constant':False,'disable':False}}};r={'source':s,'name':'Port','introduction':'A harbor','placements':{'1':{'note_type':'locations','priority_level':3}}};p=plan_world(r);self.assertEqual(p['draft']['notes'][0]['items'][0]['key_words'],['port']);self.assertEqual(p['draft']['notes'][0]['note_type'],'locations');r['source']['entries']['1']['probability']=50
  with self.assertRaises(ValueError):plan_world(r)
 def test_no_inferred_category_or_priority(self):
  r={'source':{'entries':{'1':{'key':['port'],'content':'A harbor','comment':'Harbor'}}},'name':'Port','introduction':'A harbor','placements':{}}
  with self.assertRaises(ValueError):plan_world(r)
 def test_always_on_and_character_age(self):
  s=self.world();s['notes'][0]['items'][0].update(trigger_mode='always_on',key_words=[]);self.assertEqual(validate_world(s),s);s['notes'][0]['note_type']='characters';s['notes'][0]['items'][0].update(age=17,gender='female')
  with self.assertRaises(ValueError):validate_world(s)
 def test_lore_mapping_and_limits(self):
  source={'entries':{'A':{'key':['port'],'content':'A harbor','comment':'Harbor'}}}
  for target in ('spicychat','moescape'):
   p=plan_editor({'source':source,'target':target,'name':'Port'});d=p['draft'];self.assertEqual(d['sections']['entries'],[{'name':'Harbor','keywords':['port'],'content':'A harbor'}]);self.assertEqual(d['kind'],'lorebook')
   r=dict(source=source,target=target,name='Port',source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},draft=d);self.assertTrue(build_editor(r)['ready'])
  source['entries']['A']['content']='x'*1001
  with self.assertRaises(ValueError):plan_editor({'source':source,'target':'spicychat','name':'Port'})
  source['entries']['A']['content']='A harbor';source['entries']['A']['constant']=True
  with self.assertRaises(ValueError):plan_editor({'source':source,'target':'moescape','name':'Port'})
 def test_cli_world_output_and_failed_review(self):
  import tempfile,subprocess,sys,json
  from pathlib import Path
  s=self.world();p=plan_world({'source':s});r=dict(source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},world=p['draft'])
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'request.json';o=Path(t)/'world.json';f.write_text(json.dumps(r));cmd=[sys.executable,'bridge.py','build-crushon-world-card',str(f),'--output',str(o)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertEqual(json.loads(o.read_text()),s);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
   o.unlink();r['reviewed']=False;f.write_text(json.dumps(r));self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertFalse(o.exists())
