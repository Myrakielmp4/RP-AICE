import unittest
from character_profiles import inspect_character, revise_character
from copy import deepcopy

def native():
 return {'kind':'character','name':'Unit','description':'Public note','persona':{'kind':'text','attributes':{'text':['Stable facts.']}},'appearance':'Visual cue','scenario':'Scene','greeting':'Hello','sampleChat':'Unit: Hi','alternateGreetings':['Other'], 'prefill':'Lead','insert':{'prompt':'Depth','depth':3}, 'voiceDisabled':False,'voice':{},'sprite':None,'json':{},'userId':'','culture':'en-us','createdAt':'2026-01-01T00:00:00Z','updatedAt':'2026-01-01T00:00:00Z','visualType':'avatar','tags':['tag'],'creator':'Creator','characterVersion':'1'}
def legacy():
 return {'char_name':'Unit','char_persona':'Stable facts.','char_greeting':'Hello','world_scenario':'Scene','example_dialogue':'Unit: Hi'}
def extended():
 d={'name':'Unit','description':'Stable facts.','personality':'','first_mes':'Hello','scenario':'Scene','mes_example':'Unit: Hi','creator_notes':'Public note','alternate_greetings':['Other'],'extensions':{'depth_prompt':{'prompt':'Depth','depth':3},'agnai':{'persona':native()['persona'],'appearance':'Visual cue','voice':{},'json':{},'sprite':None}}}
 return {**{k:d[k] for k in ('name','description','personality','first_mes','scenario','mes_example')},'spec':'chara_card_v2','spec_version':'2.0','data':d}
class Profiles(unittest.TestCase):
 def test_native(self):
  p=inspect_character(native());self.assertEqual(p['format'],'agnai-native');self.assertEqual(p['fields']['character_core'],'Stable facts.');self.assertEqual(p['fields']['creator_notes'],'Public note');self.assertEqual(p['fields']['prefill'],'Lead')
 def test_legacy(self):self.assertEqual(inspect_character(legacy())['format'],'agnai-legacy')
 def test_extended(self):
  p=inspect_character(extended());self.assertEqual(p['format'],'agnai-v2');self.assertEqual(p['fields']['character_core'],'Stable facts.');self.assertFalse(p['conflicts'])
 def test_mirror_conflict(self):
  d=extended();d['name']='Different';self.assertTrue(inspect_character(d)['conflicts']);self.assertRaises(ValueError,revise_character,d,{'scenario':'Next'})
 def test_persona_conflict(self):
  d=extended();d['description']=d['data']['description']='Other facts';self.assertTrue(inspect_character(d)['conflicts'])
 def test_native_revision(self):
  d=native();d['futureField']={'data':[1]};r=revise_character(d,{'character_core':'New','scenario':'Next'});self.assertEqual(r['futureField'],d['futureField']);self.assertEqual(r['persona']['attributes']['text'],['New']);self.assertEqual(r['description'],'Public note');self.assertEqual(d['scenario'],'Scene')
 def test_v2_revision_sync(self):
  r=revise_character(extended(),{'character_core':'New','greeting':'New opening'});self.assertEqual(r['description'],r['data']['description']);self.assertEqual(r['data']['extensions']['agnai']['persona']['attributes']['text'],['New']);self.assertEqual(r['first_mes'],'New opening');self.assertEqual(r['data']['first_mes'],'New opening')
 def test_legacy_no_silent_add(self):self.assertRaises(ValueError,revise_character,legacy(),{'alternate_greetings':['New']})
 def test_attributes_preserved(self):
  d=native();d['persona']={'kind':'attributes','attributes':{'looks':['blue']}};p=inspect_character(d);self.assertNotIn('character_core',p['fields']);self.assertRaises(ValueError,revise_character,d,{'character_core':'Flattened'})
 def test_empty_greeting(self):
  d=native();d['greeting']='';self.assertEqual(inspect_character(d)['fields']['greeting'],'')
 def test_malformed(self):
  d=native();d['alternateGreetings']='not array';self.assertRaises(ValueError,inspect_character,d)
 def test_unknown_not_mutated(self):
  d=extended();d['data']['extensions']['other']={'x':1};r=revise_character(d,{'scenario':'Next'});self.assertEqual(r['data']['extensions']['other'],{'x':1})

 def test_native_depth_metadata_cannot_be_overwritten(self):
  d=native();d['insert']['future']={'mode':'original'}
  with self.assertRaises(ValueError):revise_character(d,{'depth_prompt':{'prompt':'New','depth':2,'future':{'mode':'changed'}}})
  self.assertEqual(d['insert']['future'],{'mode':'original'})
 def test_v2_depth_metadata_cannot_be_inserted(self):
  d=extended()
  with self.assertRaises(ValueError):revise_character(d,{'depth_prompt':{'prompt':'New','depth':2,'unknown':True}})
 def test_depth_metadata_retained_on_revision(self):
  for d,path in [(native(),lambda c:c['insert']),(extended(),lambda c:c['data']['extensions']['depth_prompt'])]:
   path(d)['future']={'mode':'original'}
   r=revise_character(d,{'depth_prompt':{'prompt':'New','depth':2}})
   self.assertEqual(path(r),{'prompt':'New','depth':2,'future':{'mode':'original'}})
   self.assertEqual(path(d)['prompt'],'Depth')
 def test_v2_competing_personality_cannot_be_added(self):
  d=extended()
  with self.assertRaises(ValueError):revise_character(d,{'character_core':'New','personality_extra':'Competing definition'})
 def test_v2_existing_personality_cannot_be_silently_removed(self):
  d=extended();d['personality']=d['data']['personality']='Separate information'
  with self.assertRaises(ValueError):revise_character(d,{'personality_extra':''})
 def test_opaque_persona_cannot_gain_competing_personality(self):
  d=extended();d['data']['extensions']['agnai']['persona']={'kind':'attributes','attributes':{'looks':['blue']}}
  with self.assertRaises(ValueError):revise_character(d,{'personality_extra':'Flattened'})
 def test_v2_unrelated_edit_retains_competing_personality(self):
  d=extended();d['personality']=d['data']['personality']='Separate information'
  r=revise_character(d,{'scenario':'Next'})
  expected=deepcopy(d);expected['scenario']=expected['data']['scenario']='Next'
  self.assertEqual(r,expected)
 def test_portable_v2_personality_edit_still_supported(self):
  d=extended();d={'spec':d['spec'],'spec_version':d['spec_version'],'data':d['data']};d['data']['extensions'].pop('agnai')
  r=revise_character(d,{'personality_extra':'Independent personality'})
  self.assertEqual(r['data']['personality'],'Independent personality')

 def test_depth_metadata_readback_roundtrip(self):
  d=native();d['insert']['future']={'mode':'original'}
  v=inspect_character(d)['fields']['depth_prompt'];v['prompt']='Next'
  r=revise_character(d,{'depth_prompt':v})
  self.assertEqual(r['insert'],v)
 def test_competing_personality_noop_preserves_original(self):
  d=extended();d['personality']=d['data']['personality']='Separate information'
  self.assertEqual(revise_character(d,{'personality_extra':'Separate information'}),d)
