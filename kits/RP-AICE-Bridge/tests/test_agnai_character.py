import unittest, copy
from bridge_core.agnai_character import plan_character,build_character
from bridge_core.portable_contract import validate

def native():return {'kind':'character','name':'Unit','description':'Public note','persona':{'kind':'text','attributes':{'text':['Core facts']}},'scenario':'Scene','greeting':'Hello','sampleChat':'Unit: Hi','alternateGreetings':['Other'],'appearance':'Visual cue','prefill':'Lead','insert':{'prompt':'Depth','depth':3},'voice':{},'sprite':None,'json':{},'voiceDisabled':False,'userId':'','culture':'en-us','createdAt':'2026-01-01T00:00:00Z','tags':['tag'],'creator':'Creator','characterVersion':'1'}
def req(target='agnai-v2'):return {'source':native(),'target':target}
def approve(r):
 p=plan_character(r);return dict(r,reviewed=True,classification_reviewed=True,source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],accepted_losses=[x['path'] for x in p['losses']])
class BridgeAgnai(unittest.TestCase):
 def test_native_to_v2(self):
  p=plan_character(req());c=p['candidate'];self.assertEqual(c['data']['description'],'Core facts');self.assertEqual(c['data']['creator_notes'],'Public note');self.assertEqual(c['description'],c['data']['description']);self.assertEqual(c['data']['extensions']['agnai']['appearance'],'Visual cue');self.assertEqual(c['data']['extensions']['depth_prompt']['depth'],3);self.assertIn('/prefill',[x['path'] for x in p['losses']]);self.assertEqual(build_character(approve(req()))['payload'],c)
 def test_portable(self):
  p=plan_character(req('portable-v2'));validate(p['candidate']);self.assertEqual(p['candidate']['data']['alternate_greetings'],['Other']);self.assertIn('/appearance',[x['path'] for x in p['losses']])
 def test_legacy_loss(self):
  p=plan_character(req('agnai-legacy'));self.assertEqual(p['candidate']['char_persona'],'Core facts');self.assertEqual(len(p['candidate']),5);self.assertIn('/alternateGreetings/0',[x['path'] for x in p['losses']])
 def test_v2_native(self):
  c=plan_character(req())['candidate'];p=plan_character({'source':c,'target':'agnai-native'});self.assertEqual(p['candidate']['persona']['attributes']['text'],['Core facts']);self.assertEqual(p['candidate']['description'],'Public note');self.assertNotIn('createdAt',p['candidate']);self.assertEqual(p['candidate']['alternateGreetings'],['Other'])
 def test_legacy_rich(self):
  c=plan_character(req('agnai-legacy'))['candidate'];p=plan_character({'source':c,'target':'agnai-native'});self.assertEqual(p['candidate']['persona']['attributes']['text'],['Core facts']);self.assertNotIn('alternateGreetings',p['candidate'])
 def test_relay(self):
  r=req('agnai-native');r['source']['future']={'k':1};self.assertEqual(build_character(approve(r))['payload'],r['source'])
 def test_unreviewed(self):
  with self.assertRaises(ValueError):build_character(req())
 def test_tamper(self):
  r=approve(req());r['source']['name']='Other';self.assertRaises(ValueError,build_character,r)
 def test_loss_exact(self):
  r=approve(req());r['accepted_losses'].pop();self.assertRaises(ValueError,build_character,r)
 def test_unknown_loss(self):
  r=req();r['source']['future']={'a':[1]};p=plan_character(r);self.assertIn('/future/a/0',[x['path'] for x in p['losses']])
 def test_opaque_persona(self):
  r=req();r['source']['persona']={'kind':'attributes','attributes':{'looks':['blue']}};self.assertRaises(ValueError,plan_character,r)
 def test_mirror_conflict(self):
  c=plan_character(req())['candidate'];c['description']='Different';self.assertRaises(ValueError,plan_character,{'source':c,'target':'agnai-native'})
 def test_nonempty_personality(self):
  c=plan_character(req())['candidate'];c['personality']=c['data']['personality']='Extra';self.assertRaises(ValueError,plan_character,{'source':c,'target':'agnai-native'})
