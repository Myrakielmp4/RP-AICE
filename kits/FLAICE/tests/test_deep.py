import copy,json,unittest
from pathlib import Path
from fictionlab import audit_project,plan_editor,audit_memory,plan_branch,plan_memory_command,compare_observed,source_digest
ROOT=Path(__file__).resolve().parents[1]
def draft():
 d=json.loads((ROOT/'templates/scenario.editor.json').read_text());d['sections'].update(title='Archives',cast=['Ada, archivist'],openings=['The door opens.','A bell sounds.'],story_cards=['Old draft lore'],publication='A mystery',tags=['Drama']);d['review_only']={'creator_notes':'SECRET NOTE','tags':['SourceTag']};return d
def project():return {'draft':draft(),'opening_index':1,'story_cards':[{'id':'port','name':'Port','content':'A harbor.','triggers':['port'],'pinned':True},{'id':'guild','name':'Guild','content':'A guild.','triggers':['guild','port'],'pinned':False}],'chat':{'plan':'free','instructions':'Follow the clues.','user_character':'An investigator'},'private_markers':['SECRET NOTE'],'tag_options':['Drama','Mystery']}
def history():return [{'id':'m1','role':'user','text':'Ask Ada.'},{'id':'m2','role':'assistant','text':'Ada opens the door.'},{'id':'m3','role':'user','text':'Enter the archive.'}]
def memory():
 h=history();return {'history':h,'cards':[{'id':'a','summary':'Ada opened the door.','source_ids':['m1','m2'],'source_sha256':source_digest(h[:2])},{'id':'b','summary':'Entered archive.','source_ids':['m3'],'source_sha256':source_digest(h[2:])}]}
class ProjectTests(unittest.TestCase):
 def test_valid(self):self.assertTrue(audit_project(project())['valid'])
 def test_collision(self):self.assertIn('trigger_collision',[x['code'] for x in audit_project(project())['findings']])
 def test_duplicate_opening(self):
  p=project();p['draft']['sections']['openings']=['Same','Same'];self.assertIn('duplicate_opening',[x['code'] for x in audit_project(p)['findings']])
 def test_tag_dropdown(self):
  p=project();p['tag_options']=['Mystery'];self.assertIn('tag_not_in_supplied_options',[x['code'] for x in audit_project(p)['findings']])
 def test_chat_limit(self):
  p=project();p['chat']['instructions']='x'*301
  with self.assertRaises(ValueError):audit_project(p)
  p['chat']['plan']='plus';self.assertTrue(audit_project(p)['valid'])
 def test_astral_limit_conservative(self):
  p=project();p['chat']['instructions']='😀'*151
  with self.assertRaises(ValueError):audit_project(p)
 def test_no_private_metadata_in_editor(self):
  r=plan_editor(project());self.assertNotIn('SECRET NOTE',json.dumps(r['editor']));self.assertEqual(r['editor']['opening'],'A bell sounds.');self.assertEqual(r['unplaced']['alternate_openings'],['The door opens.']);self.assertEqual(r['unplaced']['story_cards_text'],['Old draft lore']);self.assertNotIn('chat',r['editor'])
 def test_leak_blocks_editor(self):
  p=project();p['draft']['sections']['publication']='SECRET NOTE'
  with self.assertRaises(ValueError):plan_editor(p)
 def test_card_id_duplicate(self):
  p=project();p['story_cards'][1]['id']='port'
  with self.assertRaises(ValueError):audit_project(p)
 def test_bad_index(self):
  p=project();p['opening_index']=True
  with self.assertRaises(ValueError):audit_project(p)
 def test_observations(self):
  r=compare_observed({'project':project(),'cases':[{'id':'x','expected_active':['port'],'expected_inactive':['guild'],'observed_active':['guild']}]});self.assertFalse(r['passed']);self.assertEqual(r['cases'][0]['missing'],['port']);self.assertEqual(r['cases'][0]['unexpected'],['guild'])
 def test_observations_missing(self):
  r=compare_observed({'project':project(),'cases':[{'id':'x','expected_active':['port'],'expected_inactive':[],'observed_active':None}]});self.assertFalse(r['passed']);self.assertEqual(r['cases'][0]['status'],'unobserved')
 def test_no_trigger_simulation_claim(self):self.assertFalse(audit_project(project())['native_verified'])
class MemoryTests(unittest.TestCase):
 def test_valid(self):self.assertEqual(audit_memory(memory())['cards'][0]['status'],'source_unchanged')
 def test_edit_invalidates(self):
  m=memory();m['history'][0]['text']='Different';self.assertEqual(audit_memory(m)['cards'][0]['status'],'source_changed')
 def test_missing_source(self):
  m=memory();m['history'].pop();self.assertEqual(audit_memory(m)['cards'][1]['status'],'source_missing')
 def test_branch(self):
  r=plan_branch({'memory':memory(),'through':'m2'});self.assertEqual(r['keep'],['a']);self.assertEqual(r['review'],['b']);self.assertEqual(len(r['history']),2)
 def test_branch_retains_stale_for_review(self):
  m=memory();m['history'][0]['text']='changed';r=plan_branch({'memory':m,'through':'m2'});self.assertEqual(r['keep'],[]);self.assertEqual(r['review'],['a','b'])
 def test_source_discontinuous(self):
  m=memory();m['cards'][0]['source_ids']=['m1','m3'];self.assertEqual(audit_memory(m)['cards'][0]['status'],'source_not_contiguous')
 def test_duplicate_message(self):
  m=memory();m['history'][1]['id']='m1'
  with self.assertRaises(ValueError):audit_memory(m)
 def test_command(self):
  r=plan_memory_command({'history':history(),'count':2});self.assertEqual(r['command'],'/memory-cards 2');self.assertEqual(r['source_ids'],['m2','m3']);self.assertEqual(r['source_sha256'],source_digest(history()[1:]))
 def test_command_out_of_bounds(self):
  with self.assertRaises(ValueError):plan_memory_command({'history':history(),'count':4})
if __name__=='__main__':unittest.main()

class BudgetTests(unittest.TestCase):
 def test_no_assumption_on_retrieval(self):
  from fictionlab import context_budget
  r=context_budget({'capacity':1000,'response_reserve':200,'technical_reserve':50,'fixed':300,'history':250,'cards':[{'id':'a','tokens':100,'status':'active'},{'id':'b','tokens':200,'status':'unknown'}]});self.assertEqual(r['history_headroom_certain'],350);self.assertEqual(r['history_headroom_worst_case'],150);self.assertEqual(r['history_overflow_worst_case'],100)
 def test_invalid_budget(self):
  from fictionlab import context_budget
  with self.assertRaises(ValueError):context_budget({'capacity':1000,'response_reserve':True,'technical_reserve':0,'fixed':0,'history':0,'cards':[]})
 def test_inactive_cost_excluded(self):
  from fictionlab import context_budget
  r=context_budget({'capacity':1000,'response_reserve':200,'technical_reserve':0,'fixed':100,'history':0,'cards':[{'id':'a','tokens':900,'status':'inactive'}]});self.assertEqual(r['history_headroom_worst_case'],700)

class CommandTests(unittest.TestCase):
 def test_all_new_templates(self):
  import subprocess,sys
  for path in sorted((ROOT/'templates').glob('*.request.json')):
   with self.subTest(path=path.name):
    cmd=path.name.removesuffix('.request.json');r=subprocess.run([sys.executable,str(ROOT/'tool.py'),cmd,str(path)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertFalse(json.loads(r.stdout)['native_verified'])
 def test_refuse_overwrite(self):
  import subprocess,sys,tempfile
  with tempfile.TemporaryDirectory() as t:
   path=Path(t)/'output.json';path.write_text('unchanged');r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'plan-editor',str(ROOT/'templates/plan-editor.request.json'),'--output',str(path)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertEqual(path.read_text(),'unchanged')

class OpeningPrivacyTests(unittest.TestCase):
 def test_selected_opening_private_marker_blocks_transfer(self):
  p=project();p['draft']['sections']['openings'][1]='Secret note: the door opens.'
  self.assertTrue(any(f['code']=='private_marker_public' and f['where']=='openings/1' for f in audit_project(p)['findings']))
  with self.assertRaises(ValueError):plan_editor(p)
 def test_unselected_opening_retained_and_flagged(self):
  p=project();p['draft']['sections']['openings'][0]='SECRET NOTE'
  r=plan_editor(p);self.assertEqual(r['editor']['opening'],'A bell sounds.');self.assertEqual(r['unplaced']['alternate_openings'],['SECRET NOTE'])
  self.assertTrue(any(f['code']=='private_marker_unplaced_opening' for f in r['findings']))
