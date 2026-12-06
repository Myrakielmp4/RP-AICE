import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from native import create
from fragments import plan_card, reconcile_import, audit_bundle, build_bundle, plan_branch, compare_stories
from test_fragments import story,bundle,fragment
ROOT=Path(__file__).resolve().parents[1]
class ReconcileTests(unittest.TestCase):
 def setUp(self):
  self.card=create(dict(name='Ada',description='Archivist.',first_mes='Bell rings.',system_prompt='Stay grounded.'))
  self.plan=plan_card(self.card)
  self.observed=copy.deepcopy(self.plan['items'])
 def request(self):return {'card':self.card,'source_sha256':self.plan['source_sha256'],'observed':self.observed}
 def test_exact(self):
  r=reconcile_import(self.request());self.assertTrue(r['same']);self.assertFalse(r['native_verified'])
 def test_changed_missing_unexpected(self):
  self.observed[0]['content']='Historian.';self.observed.pop(1);self.observed.append(dict(self.observed[0],source_path='local.extra'))
  r=reconcile_import(self.request());self.assertFalse(r['same']);self.assertEqual(r['missing'],['data.first_mes']);self.assertEqual(r['unexpected'],['local.extra']);self.assertEqual(r['changed'][0]['fields'],['content'])
 def test_stale_source(self):
  self.card['data']['description']='Other';self.assertRaises(ValueError,reconcile_import,self.request())
 def test_duplicate_observation(self):
  self.observed.append(self.observed[0]);self.assertRaises(ValueError,reconcile_import,self.request())
 def test_unselected_lore_not_expected(self):
  self.card['data']['character_book']={'entries':[dict(keys=['map'],content='Map',enabled=False)]};self.plan=plan_card(self.card)
  r=reconcile_import(self.request());self.assertTrue(r['same'])
 def test_placement_change(self):
  self.observed[-1]['placement']='user';r=reconcile_import(self.request());self.assertEqual(r['changed'][0]['fields'],['placement'])
 def test_bundle_limits_disclosed(self):
  r=audit_bundle(build_bundle(bundle(fragment())));self.assertTrue(any('placement' in x for x in r['warnings']))
class CLITests(unittest.TestCase):
 def test_templates(self):
  commands={'build-bundle':'bundle-request','audit-bundle':'fragment-bundle','audit-story':'story','plan-branch':'branch-request','compare-stories':'compare-request','context-budget':'context-request','plan-card':'card-import','reconcile-import':'observation-request'}
  with tempfile.TemporaryDirectory() as tmp:
   for command,template in commands.items():
    with self.subTest(command=command):
     dest=Path(tmp)/f'{command}.json';cmd=[sys.executable,str(ROOT/'tool.py'),command,str(ROOT/'templates'/f'{template}.json'),'--output',str(dest)]
     p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(json.loads(p.stdout),json.loads(dest.read_text()));self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
if __name__=='__main__':unittest.main()
