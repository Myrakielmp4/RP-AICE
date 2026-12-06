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
   f=Path(t)/'card.json';f.write_text(json.dumps(create(dict(name='Ada',description='Archivist',first_mes='A bell rings.'))));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);a=json.loads(r.stdout);self.assertEqual(a['platform'],'TavernAI');self.assertEqual(a['platform_review'],['Record legacy v1 or TavernAI 2 edition and exact version.', 'Review room roles, story mode, prompt placement and model context independently.', 'Compare retained fields after import; do not claim TAI pack or lorebook compatibility.']);self.assertFalse(a['native_verified'])


class TaiCardAuthoringTests(unittest.TestCase):
 def source(self):
  return {'name':'Iona','description':'Mechanic at the harbor.','metadata':{'author':'Example author','note':'Public note'},'prompts':[{'name':'Identity','content':'Iona is a mechanic. Preserve player agency.'},{'name':'Advisory','content':'Amber means caution.','activationConfig':{'conditions':[{'type':'keyword','pattern':'amber','caseSensitive':False}],'matchLogic':'any','scanScope':'last_n','scanDepth':4}},{'name':'Inactive fact','content':'The engine has not been inspected.','isEnabled':False}],'openings':[{'name':'Quay','text':'The ferry is moored.'},{'name':'Workshop','text':'Iona closes her toolbox.'}]}
 def test_native_card_set_link_and_prompt_conservation(self):
  from native import build_tai_card
  from copy import deepcopy
  s=self.source();before=deepcopy(s);p=build_tai_card(s);c=p['cards'][0];m=p['promptManagers'][0];g=p['promptManagerSets'][0]
  self.assertEqual(p['format'],'tavernai');self.assertEqual(p['version'],'1.0');self.assertEqual(p['pack']['primaryAssetId'],c['assetId'])
  self.assertEqual(c['promptManagerSetAssetId'],g['assetId']);self.assertEqual(g['activePromptManagerAssetId'],m['assetId']);self.assertEqual(m['setAssetId'],g['assetId'])
  self.assertEqual([x['content'] for x in m['items']],[x['content'] for x in s['prompts']]);self.assertEqual(c['metadata'],s['metadata']);self.assertEqual(s,before)
  self.assertNotIn('uid',c);self.assertEqual(c['description'],s['description'])
 def test_conditional_and_disabled_controls(self):
  from native import build_tai_card
  s=self.source();items=build_tai_card(s)['promptManagers'][0]['items']
  self.assertFalse(items[0]['hasRules']);self.assertTrue(items[1]['hasRules']);self.assertEqual(items[1]['activationConfig'],s['prompts'][1]['activationConfig']);self.assertEqual(items[1]['contentAction'],'insert');self.assertFalse(items[2]['isEnabled'])
 def test_independent_presets_and_roles(self):
  from native import build_tai_card
  from uuid import UUID
  s=self.source();p=build_tai_card(s);c=p['cards'][0];messages={m['assetId']:m for m in p['messages']};participants={m['assetId']:m for m in p['participants']}
  self.assertEqual(c['chatPresetAssetIds'],[x['assetId'] for x in p['chatPresets']]);self.assertEqual(len(messages),2)
  ids=[]
  for x,o in zip(p['chatPresets'],s['openings']):
   self.assertEqual(x['name'],o['name']);link=x['chatCards'][0];self.assertEqual(link['cardAssetId'],c['assetId']);self.assertTrue(link['isSelectedForGenerated']);self.assertFalse(link['isSelectedForInput']);self.assertTrue(link['isSelectedForContext'])
   own=x['messageOwnerships'][0];mid=own['messageAssetId'];self.assertEqual(x['activeRootMessageAssetId'],mid);self.assertEqual(x['activeEndMessageAssetId'],mid);self.assertIsNone(own['structuralParentMessageAssetId']);UUID(own['siblingGroupId']);ids.append(mid)
   m=messages[mid];self.assertEqual(m['chatRolePlaceholder'],'AI');self.assertEqual(m['activeContentAssetId'],m['contents'][0]['assetId']);self.assertEqual(m['contents'][0]['blocks'][0]['content'],o['text']);self.assertEqual(participants[m['participantAssetIds'][0]]['chatAssetId'],x['assetId'])
  self.assertEqual(len(set(ids)),2)
 def test_unsupported_content_fails_without_silent_loss(self):
  from native import build_tai_card
  for key,value in [('scriptCode','x'),('contentAction','replace'),('extra',True),('content','Read ![[file.png]]')]:
   s=self.source();s['prompts'][0][key]=value
   with self.assertRaises(ValueError):build_tai_card(s)
 def test_invalid_activation_rejected(self):
  from native import build_tai_card
  for key,value in [('scanDepth',True),('scanDepth',0),('matchLogic','unknown'),('conditions',[])]:
   s=self.source();s['prompts'][1]['activationConfig'][key]=value
   with self.assertRaises(ValueError):build_tai_card(s)
 def test_context_inventory_distinguishes_alternatives_and_public_metadata(self):
  from native import audit_tai_source
  s=self.source();r=audit_tai_source(s);v=r['prompt_inventory']
  self.assertEqual(v['stored']['entries'],3);self.assertEqual(v['enabled_fixed']['entries'],1);self.assertEqual(v['enabled_conditional']['entries'],1);self.assertEqual(v['disabled']['entries'],1)
  self.assertEqual([o['body_chars'] for o in r['opening_inventory']],[len(o['text']) for o in s['openings']]);self.assertFalse(r['native_verified']);self.assertFalse(r['complete_prompt_budget']);self.assertIn('CARD PROMPTS',r['required_chat_nodes'])
 def test_cli_build_tai_and_legacy_card_unchanged(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'source.json';o=Path(t)/'card.tai.json';f.write_text(json.dumps(self.source()))
   cmd=[sys.executable,str(ROOT/'tool.py'),'build-tai-card',str(f),'--output',str(o)];r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(o.read_text())['format'],'tavernai');self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
   c=create({'name':'Iona','description':'Mechanic','first_mes':'Hello'});self.assertEqual(validate(c),c)
