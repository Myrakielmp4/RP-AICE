import json, tempfile, subprocess, sys, shutil, unittest
from pathlib import Path
from advanced import plan_merge, build_merge, test_cases as run_cases
from script_template import build_counter
ROOT=Path(__file__).resolve().parents[1]
class AdvancedCLI(unittest.TestCase):
 def call(self,cmd,payload,out=None):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'request.json';p.write_text(json.dumps(payload));args=[sys.executable,str(ROOT/'tool.py'),cmd,str(p)];args+=['--output',str(out)] if out else [];r=subprocess.run(args,capture_output=True,text=True);return r,json.loads(r.stdout)
 def test_cli_budget(self):
  r,p=self.call('context-budget',{'capacity':1000,'required':{'last_action':100}});self.assertEqual(r.returncode,0,p);self.assertEqual(p['story_cards'],225)
 def test_cli_test_failure(self):
  r,p=self.call('test-cards',{'cards':[{'keys':'Archive','value':'Lore'}],'cases':[{'actions':['Quiet'],'card_budget':50,'costs':[10],'expect_candidates':[0]}]});self.assertEqual(r.returncode,2);self.assertFalse(p['passed'])
 def test_build_merge_integrity(self):
  a=[{'keys':'A','value':'Alpha'}];b=[{'keys':'B','value':'Beta'}];p=plan_merge(a,b);kw=dict(existing=a,incoming=b,source_sha256=p['source_sha256'],cards_sha256=p['cards_sha256'],reviewed=True,replacement_acknowledged=True);self.assertEqual(build_merge(**kw),a+b)
  for extra in ({'reviewed':False},{'source_sha256':'invalid'},{'replacement_acknowledged':False}):
   with self.assertRaises(ValueError):build_merge(**dict(kw,**extra))
  with tempfile.TemporaryDirectory() as d:
   o=Path(d)/'cards.json';r,p=self.call('build-merge',kw,o);self.assertEqual(r.returncode,0,p);self.assertEqual(json.loads(o.read_text()),a+b);self.assertEqual(self.call('build-merge',kw,o)[0].returncode,1)
 @unittest.skipUnless(shutil.which('node'),'Node not available: generated-script test skipped')
 def test_generated_counter(self):
  js=build_counter('scene',3);harness='const state={};const info={};let text="Go";function run(){\n'+js.rsplit('modifier(text)',1)[0]+'\n return modifier(text);}\nlet counts=[];for(const n of [0,0,1,1,2,3,1]){info.actionCount=n;let r=run();if(r.text!==text)throw Error("modified");counts.push(state.rpAiceCounters.scene.count)};console.log(JSON.stringify(counts));';r=subprocess.run(['node','-e',harness],capture_output=True,text=True,timeout=5);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout),[1,1,2,2,3,3,3])
 def test_script_cli(self):
  with tempfile.TemporaryDirectory() as d:
   o=Path(d)/'input.js';r,p=self.call('build-counter',{'name':'scene','maximum':3},o);self.assertEqual(r.returncode,0,p);self.assertEqual(o.read_text(),build_counter('scene',3));self.assertEqual(self.call('build-counter',{'name':'scene','maximum':3},o)[0].returncode,1)
