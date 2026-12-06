import unittest
from VFAICE_CORE.native import audit_native
from VFAICE_CORE.editor import audit
from VFAICE_CORE.character_workflow import review_character, editor_fields

def native(**fields):
 return {'schema':'vflip_character_v1','schema_version':1,'avatar':{'name':'Example',**fields}}
def plan(**fields):
 return {'schema':'vfaice.editor-plan/v1','kind':'character','fields':{'name':'Example',**fields}}
def codes(r):return {x['code'] for x in r['findings']}
class CurrentCharacter(unittest.TestCase):
 def test_native_caps(self):
  for key,cap in {'bio':20000,'personality':140000,'scenario':40000,'greeting':80000,'systemPrompt':20000,'postHistoryInstructions':8000,'characterNote':4000}.items():
   with self.subTest(key=key):
    self.assertNotIn('source_limit',codes(audit_native(native(**{key:'x'*cap}))))
    self.assertIn('source_limit',codes(audit_native(native(**{key:'x'*(cap+1)}))))
 def test_advanced_caps(self):
  for key in ('sexuality','intimacy'):
   self.assertIn('source_limit',codes(audit_native(native(definitionSections={key:'x'*16001}))))
 def test_tags(self):
  self.assertNotIn('source_limit',codes(audit_native(native(tags=['tag']*80))))
  self.assertIn('source_limit',codes(audit_native(native(tags=['tag']*81))))
 def test_alternative(self):
  self.assertNotIn('source_limit',codes(audit_native(native(firstMessages=[{'text':'x'*80000,'setup':''}]))))
  self.assertIn('source_limit',codes(audit_native(native(firstMessages=[{'text':'x'*80001}]))))
 def test_internal_caps(self):
  for key,cap in {'bio':20000,'personality':140000,'scenario':40000,'system_override':20000,'post_history_instructions':8000,'character_note':4000,'sexuality':16000,'intimacy':16000}.items():
   self.assertNotIn('historical_limit',codes(audit(plan(**{key:'x'*cap}))))
   self.assertIn('historical_limit',codes(audit(plan(**{key:'x'*(cap+1)}))))
 def test_age(self):
  self.assertNotIn('historical_limit',codes(audit(plan(age=120))))
  self.assertEqual(audit(plan(age=17))['status'],'blocked')
 def test_structured_openings(self):
  r=review_character(plan(first_messages=[{'text':'The bell rings.','setup':'You walk into the room.'}]))
  self.assertEqual(r['status'],'reviewable');self.assertIn('agency',codes(r));self.assertEqual(len(r['openings']),1)
 def test_structured_handoff(self):
  r=editor_fields(plan(first_messages=[{'text':'The bell rings.','setup':'Private direction.'}]))
  self.assertIn({'label':'First message 1','value':'The bell rings.'},r['fields'])
  self.assertIn({'label':'First message setup 1','value':'Private direction.'},r['fields'])
 def test_bad_setup(self):
  self.assertEqual(audit(plan(first_messages=[{'text':'Hi','setup':12}]))['status'],'blocked')
 def test_options(self):
  r=audit(plan(visibility='private',content_rating='limited',visitor_persona_locked=False,automatic_controls=True,story_director={'progression_mode':'rules_only'},gallery=['a'],story_visuals=[{'trigger':'bell'}],bio_image_spacing=0,soundcloud_url='https://soundcloud.com/example',voice_description='Warm'))
  self.assertNotIn('unknown_field',codes(r));self.assertEqual(r['status'],'reviewable')
 def test_native_character_note_type(self):
  self.assertEqual(audit_native(native(characterNote=12))['status'],'blocked')
 def test_internal_gallery(self):
  self.assertIn('historical_limit',codes(audit(plan(gallery=['x']*9))))
 def test_internal_opening_caps(self):
  self.assertIn('historical_limit',codes(audit(plan(first_messages=['x'*80001]))))
 def test_internal_bool(self):
  self.assertEqual(audit(plan(visitor_persona_locked='false'))['status'],'blocked')
