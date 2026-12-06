import unittest, copy, json, tempfile, subprocess, sys
from pathlib import Path
from bridge_core.portable_contract import create
from bridge_core.editor_targets import plan_editor, build_editor
from bridge_core.editor_contract import validate_draft, new_draft

class EditorTargets(unittest.TestCase):
 def source(self):
  return create({'name':'Mara','description':'Cartographer','personality':'Patient','scenario':'A storm approaches','first_mes':'The bell rings.','alternate_greetings':['The door opens.'],'mes_example':'Mara: Wait.','creator_notes':'Private review first','system_prompt':'Respect player choices','post_history_instructions':'Keep continuity','tags':['adventure'],'creator':'Creator','character_version':'1'})
 def request(self,target='dreamgen'):
  s=self.source();p=plan_editor({'source':s,'target':target});return dict(source=s,target=target,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},draft=p['draft'])
 def test_target_specific_drafts_preserve_openings_and_private_metadata(self):
  for t in ('dreamgen','fictionlab','wyvern'):
   r=self.request(t);b=build_editor(r);self.assertTrue(b['ready'],b);d=b['payload'];self.assertEqual(d['target'],t);self.assertFalse(b['native_verified']);self.assertEqual(d['sections']['openings'],['The bell rings.','The door opens.']);self.assertEqual(d['review_only']['creator_notes'],'Private review first');self.assertEqual(d['review_only']['post_history_instructions'],'Keep continuity');self.assertEqual(validate_draft(d),d)
 def test_mapping_covers_every_source_field(self):
  s=self.source();p=plan_editor({'source':s,'target':'dreamgen'});self.assertEqual({x['source'] for x in p['mapping']},{'/data/'+k for k in s['data']})
 def test_draft_tamper_source_tamper_and_target_change_rejected(self):
  for change in (lambda r:r['draft']['sections']['openings'].pop(),lambda r:r['source']['data'].update(name='X'),lambda r:r.update(target='wyvern'),lambda r:r.update(resolutions={})): 
   r=self.request();change(r);self.assertFalse(build_editor(r)['ready'])
 def test_reject_foreign_extensions(self):
  s=self.source();s['data']['character_book']={'entries':[]}
  with self.assertRaises(ValueError):plan_editor({'source':s,'target':'fictionlab'})
 def test_world_and_engine_distinct(self):
  w=new_draft('wyvern','world',{'title':'Port','premise':'Trade','openings':['Bell']});e=new_draft('wyvern','storyengine',{'title':'Clock','host_mode':'world','purpose':'Track time','state_contract':'Hours','test_cases':['Reset']});self.assertEqual(validate_draft(w),w);self.assertEqual(validate_draft(e),e)
  with self.assertRaises(ValueError):new_draft('wyvern','character',{'title':'Port','openings':['Bell'],'host_mode':'world'})
 def test_fictionlab_role_and_tag_limits(self):
  with self.assertRaises(ValueError):new_draft('fictionlab','scenario',{'title':'A','premise':'B','player_role':'unknown','openings':['C']})
  with self.assertRaises(ValueError):new_draft('fictionlab','scenario',{'title':'A','premise':'B','player_role':'character','openings':['C'],'tags':['a','b','c','d','e','f']})
 def test_cli_build(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'request.json';o=Path(t)/'draft.json';r=self.request();p.write_text(json.dumps(r));cmd=[sys.executable,'bridge.py','build-editor-draft',str(p),'--output',str(o)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertEqual(json.loads(o.read_text()),r['draft']);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
