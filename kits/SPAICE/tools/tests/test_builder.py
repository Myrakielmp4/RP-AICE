import unittest,json
from pathlib import Path
from SPAICE_CORE.builder import build
from SPAICE_CORE.native import audit
ROOT=Path(__file__).resolve().parents[2]
ID='12345678-1234-1234-1234-123456789abc'
ID2='12345678-1234-1234-1234-123456789abd'
def request():return json.loads((ROOT/'templates/builder/companion.request.json').read_text())
def draft():return request()['draft']
def meta():
 m=request()['metadata'];m['image_id']=ID;return m
def lore_draft(two=False):
 d={'name':'Harbor','content':[{'title':'Gate','text':'A gate.'}]}
 if two:d['content'].append({'title':'Tower','text':'A tower.'})
 return d
class Builder(unittest.TestCase):
 def test_build_requires_review(self):
  r=build({'draft':draft(),'metadata':meta()});self.assertFalse(r['ready']);self.assertIsNone(r['payload'])
 def test_build_valid_private(self):
  r=build({'draft':draft(),'metadata':meta(),'reviewed':True});self.assertTrue(r['ready']);self.assertTrue(audit(r['payload'])['structure_ok']);self.assertEqual(r['payload']['id'],ID);self.assertEqual(r['payload']['image']['id'],ID);self.assertFalse(r['native_verified']);self.assertEqual(r['payload']['access_level'],'private')
 def test_build_missing_flags_no_guess(self):
  m=meta();del m['sus'];r=build({'draft':draft(),'metadata':m,'reviewed':True});self.assertFalse(r['ready'])
 def test_build_invalid_tags(self):
  m=meta();m['tags']=['Female'];self.assertFalse(build({'draft':draft(),'metadata':m,'reviewed':True})['ready'])
 def test_lore_generates_chapters_unless_supplied(self):
  d=lore_draft();m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]};self.assertTrue(build({'draft':d,'metadata':m,'reviewed':True})['ready']);m['chapter_ids']=[ID2];r=build({'draft':d,'metadata':m,'reviewed':True});self.assertTrue(r['ready']);self.assertEqual(r['payload']['content'][0]['id'],ID2)
 def test_lore_rejects_duplicate_refs(self):
  d=lore_draft(two=True);m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[],'chapter_ids':[ID2,ID2]};self.assertFalse(build({'draft':d,'metadata':m,'reviewed':True})['ready'])

class PlaceholderUUID(unittest.TestCase):
 def test_new_companion_uses_one_generated_uuid(self):
  from uuid import UUID
  m=meta();m.pop('image_id',None);req={'draft':draft(),'metadata':m,'reviewed':True}
  a=build(req);z=build(req);self.assertTrue(a['ready'],a['errors']);p=a['payload'];self.assertEqual(UUID(p['id']).version,4);self.assertEqual(p['id'],p['image']['id']);self.assertNotEqual(p['id'],z['payload']['id']);self.assertIn('id',a['generated_uuid_fields']);self.assertNotIn('author_id',p)
 def test_explicit_object_uuid_replicated(self):
  m=meta();m.pop('image_id',None);m['object_id']=ID2;r=build({'draft':draft(),'metadata':m,'reviewed':True});self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['id'],ID2);self.assertEqual(r['payload']['image']['id'],ID2)
 def test_explicit_distinct_image_preserved(self):
  m=meta();m['object_id']=ID2;r=build({'draft':draft(),'metadata':m,'reviewed':True});self.assertTrue(r['ready']);self.assertEqual(r['payload']['id'],ID2);self.assertEqual(r['payload']['image']['id'],ID)
 def test_invalid_explicit_uuid_blocks(self):
  m=meta();m['object_id']='invalid';self.assertFalse(build({'draft':draft(),'metadata':m,'reviewed':True})['ready'])
 def test_new_lorebook_uuid_and_unique_chapters(self):
  from uuid import UUID
  d={'name':'Harbor','content':[{'title':'A','text':'Gate.'},{'title':'B','text':'Tower.'}]};m={'short_description':'Harbor lore','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  r=build({'draft':d,'metadata':m,'reviewed':True});self.assertTrue(r['ready'],r['errors']);p=r['payload'];self.assertEqual(p['id'],p['image_id']);ids=[p['id']]+[c['id'] for c in p['content']];self.assertEqual(len(set(ids)),3);self.assertTrue(all(UUID(x).version==4 for x in ids));self.assertNotIn('author_id',p)
 def test_chapter_cannot_reuse_object_id(self):
  d={'name':'Harbor','content':[{'title':'A','text':'Gate.'}]};m={'short_description':'Harbor lore','object_id':ID,'chapter_ids':[ID],'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  self.assertFalse(build({'draft':d,'metadata':m,'reviewed':True})['ready'])

class ReviewedFieldConservation(unittest.TestCase):
 def test_companion_conflicting_public_text_blocks(self):
  d=draft();d['full_description']='The lighthouse keeper seeks her missing brother.'
  r=build({'draft':d,'metadata':meta(),'reviewed':True})
  self.assertFalse(r['ready']);self.assertIsNone(r['payload']);self.assertTrue(any('full_description' in e for e in r['errors']))
 def test_companion_unknown_attachment_blocks(self):
  d=draft();d['lorebook_ids']=[ID2]
  r=build({'draft':d,'metadata':meta(),'reviewed':True})
  self.assertFalse(r['ready']);self.assertTrue(any('lorebook_ids' in e for e in r['errors']))
 def test_lorebook_preserves_supplied_chapter_ids_and_text(self):
  d=lore_draft();d['content'][0]['id']=ID2
  m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  r=build({'draft':d,'metadata':m,'reviewed':True})
  self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['content'],d['content']);self.assertNotIn('content[0].id',r['generated_uuid_fields'])
 def test_lorebook_conflicting_chapter_id_blocks(self):
  d=lore_draft();d['content'][0]['id']=ID2
  m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[],'chapter_ids':['12345678-1234-1234-1234-123456789abe']}
  r=build({'draft':d,'metadata':m,'reviewed':True});self.assertFalse(r['ready']);self.assertTrue(any('content[0].id' in e for e in r['errors']))
 def test_lorebook_unknown_chapter_field_blocks(self):
  d=lore_draft();d['content'][0]['activation']='Only after the flood.'
  m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  r=build({'draft':d,'metadata':m,'reviewed':True});self.assertFalse(r['ready']);self.assertTrue(any('activation' in e for e in r['errors']))
 def test_equal_public_fields_and_all_openers_preserved(self):
  d=draft();m=meta();d['full_description']=m['full_description'];d['locked_starting_message']=True;m['locked_starting_message']=True;d['starting_scenarios'].append({'title':'Morning','message':'Mara opens the shutters.','portrait_id':None})
  r=build({'draft':d,'metadata':m,'reviewed':True});self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['starting_scenarios'],d['starting_scenarios']);self.assertEqual(r['payload']['full_description'],d['full_description']);self.assertTrue(r['payload']['locked_starting_message'])
 def test_unknown_metadata_attachment_blocks(self):
  m=meta();m['lorebook_ids']=[ID2]
  r=build({'draft':draft(),'metadata':m,'reviewed':True});self.assertFalse(r['ready']);self.assertTrue(any('metadata.lorebook_ids' in e for e in r['errors']))
 def test_lorebook_mixed_explicit_and_new_chapter_ids(self):
  d=lore_draft(two=True);d['content'][0]['id']=ID2
  m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  r=build({'draft':d,'metadata':m,'reviewed':True});self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['content'][0],d['content'][0]);self.assertEqual(r['payload']['content'][1]['text'],d['content'][1]['text']);self.assertEqual(r['generated_uuid_fields'],['content[1].id'])
 def test_companion_optional_reviewed_flags_kept_without_metadata_override(self):
  d=draft();d['open_definition']=True;d['locked_starting_message']=True
  r=build({'draft':d,'metadata':meta(),'reviewed':True});self.assertTrue(r['ready'],r['errors']);self.assertTrue(r['payload']['open_definition']);self.assertTrue(r['payload']['locked_starting_message'])
