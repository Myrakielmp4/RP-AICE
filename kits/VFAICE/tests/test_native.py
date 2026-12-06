import unittest, copy
from VFAICE_CORE.native import audit_native

def character(**kw):
 return {'schema':'vflip_character_v1','schema_version':1,'avatar':{'name':'Example',**kw}}
def lore(**kw):
 return {'schema':'vflip_lorebook_v1','schema_version':1,'name':'Example','entries':[{'title':'Library','content':'The library opens at dawn.','activation':'auto','keys':['library'],**kw}]}
def codes(r):return {x['code'] for x in r['findings']}
class NativeTests(unittest.TestCase):
 def test_character(self):
  r=audit_native(character(bio='a'*6000,age='25',firstMessages=[{'text':'The bell rings.','setup':'At dawn.'}]))
  self.assertEqual(r['status'],'reviewable'); self.assertFalse(r['native_validated']);self.assertNotIn('source_limit',codes(r))
 def test_bio(self):self.assertIn('source_limit',codes(audit_native(character(bio='x'*20001))))
 def test_sections(self):self.assertIn('source_limit',codes(audit_native(character(definitionSections={'guidance':'x'*16001}))))
 def test_current_sexuality_limit(self):self.assertIn('source_limit',codes(audit_native(character(definitionSections={'sexuality':'x'*17000}))))
 def test_openers(self):self.assertIn('legacy_opener',codes(audit_native(character(firstMessages=['The bell rings.']))))
 def test_openers_agency(self):self.assertIn('agency',codes(audit_native(character(firstMessages=[{'text':'You walk into the room.','setup':''}]))))
 def test_setup_limit(self):self.assertIn('source_limit',codes(audit_native(character(firstMessages=[{'text':'Hi','setup':'x'*4001}]))))
 def test_rating(self):self.assertIn('rating',codes(audit_native(character(contentRating='other'))))
 def test_schema(self):self.assertEqual(audit_native({'schema':'chara_card_v2'})['status'],'blocked')
 def test_version(self):self.assertEqual(audit_native({**character(),'schema_version':True})['status'],'blocked')
 def test_unknown_preserved(self):
  d=character(extra={'x':1});before=copy.deepcopy(d);audit_native(d);self.assertEqual(d,before)
 def test_missing_wrapper(self):self.assertEqual(audit_native({'schema':'vflip_character_v1','schema_version':1,'name':'x'})['status'],'blocked')
 def test_persona(self):self.assertIn('source_limit',codes(audit_native({'schema':'vflip_persona_v1','schema_version':1,'persona':{'name':'x','likes':'x'*6001}})))
 def test_world(self):self.assertIn('publication_room_count',codes(audit_native({'schema':'vflip_world_v1','schema_version':1,'world':{'name':'x','rooms':[],'cast':[]}})))
 def test_lore(self):self.assertEqual(audit_native(lore(secondary={'any':[],'all':[],'none':[],'notAll':[]},probability=100,minMessages=0))['status'],'reviewable')
 def test_lore_probability(self):self.assertEqual(audit_native(lore(probability=101))['status'],'blocked')
 def test_lore_boolean(self):self.assertEqual(audit_native(lore(probability=True))['status'],'blocked')
 def test_lore_secondary(self):self.assertEqual(audit_native(lore(secondary={'any':'bad'}))['status'],'blocked')
 def test_lore_metadata(self):self.assertIn('non_export_metadata',codes(audit_native({**lore(),'is_public':True})))
 def test_media(self):self.assertIn('media_reference',codes(audit_native(character(imageUrl='data:image/png;base64,abc'))))
 def test_non_object(self):self.assertEqual(audit_native([])['status'],'blocked')

 def test_cli_templates(self):
  import subprocess,sys,json
  from pathlib import Path
  for path in Path('templates/native').glob('*.json.example'):
   with self.subTest(path=path):
    p=subprocess.run([sys.executable,'vfaice.py','audit-native',str(path)],capture_output=True,text=True)
    self.assertEqual(p.returncode,0,p.stderr)
    self.assertFalse(json.loads(p.stdout)['native_validated'])
 def test_utf16(self):
  r=audit_native(character(chatName='😀'*21));self.assertIn('source_limit',codes(r));self.assertEqual(r['inventory']['avatar.chatName']['utf16_units'],42)
