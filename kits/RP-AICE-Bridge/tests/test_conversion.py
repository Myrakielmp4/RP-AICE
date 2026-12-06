import unittest,copy
from bridge_core import conversion
from bridge_core.native import audit

ID='12345678-1234-4234-8234-123456789abc'
ID2='12345678-1234-4234-8234-123456789abd'
def tavern():
 return {'spec':'chara_card_v2','spec_version':'2.0','data':{'name':'Mara','description':'Lighthouse keeper.','personality':'Methodical.','scenario':'Storm at the harbor.','first_mes':'"The light failed."','mes_example':'"Check the tide."','alternate_greetings':['"The boat returned."'],'creator_notes':'Private editorial notes.','system_prompt':'Maintain continuity.','post_history_instructions':'Use short replies.','tags':['female','bad_tag'],'extensions':{'x':1},'character_book':{'entries':[{'content':'The gate closes at dusk.'}]}}}
def vflip():
 return {'schema':'vflip_character_v1','schema_version':1,'avatar':{'name':'Mara of the Harbor','chatName':'Mara','bio':'A coastal mystery with a lighthouse keeper.','personality':'Methodical.','definitionSections':{'psychology':'Methodical.','voice':'Dry humor.'},'scenario':'Storm at the harbor.','greeting':'"Hello."','firstMessages':['"Hello."','"Good evening."'],'exampleDialogue':'"Check the tide."','tags':['mystery'],'creatorControls':{'user_agency':'strict'},'contentRating':'sfw'}}
def meta():
 return {'short_description':'Harbor mystery','full_description':'A coastal mystery with an independent lighthouse keeper.','tags':['female'],'fandom_tags':[],'sus':False,'very_sus':False,'image_id':ID}
class Conversion(unittest.TestCase):
 def test_tavern_fields_and_alternates(self):
  p=conversion.convert(tavern());d=p['draft'];self.assertIn('Lighthouse keeper.',d['card']);self.assertIn('Storm at the harbor.',d['card']);self.assertEqual(len(d['starting_scenarios']),2);self.assertEqual(d['example_dialogue'],'"Check the tide."')
 def test_private_notes_not_public(self):
  p=conversion.convert(tavern());self.assertNotIn('Private editorial notes.',p['draft'].get('full_description',''));self.assertTrue(any(x['path']=='data.creator_notes' for x in p['review']))
 def test_invalid_tag_explicit(self):
  p=conversion.convert(tavern());self.assertEqual(p['draft']['tags'],['female']);self.assertEqual(p['unmapped_tags'],['bad_tag'])
 def test_source_unchanged_and_hash(self):
  s=tavern();old=copy.deepcopy(s);p=conversion.convert(s);self.assertEqual(s,old);self.assertEqual(p['source_sha256'],conversion.convert(s)['source_sha256']);self.assertFalse(p['replacement_allowed'])
 def test_vflip_duplicate_greeting(self):
  d=conversion.convert(vflip())['draft'];self.assertEqual([x['message'] for x in d['starting_scenarios']], [vflip()['avatar']['greeting']]+vflip()['avatar']['firstMessages']);self.assertEqual(d['name'],'Mara');self.assertEqual(d['display_name'],'Mara of the Harbor');self.assertEqual(d['card'].count('Methodical.'),2)
 def test_authoring_only_accepted_as_draft(self):
  p=conversion.convert({'warning':'not native','name':'Mara','chat_name':'Mara','bio':'A keeper.','scenario':'Storm.','first_message':'Hello.','alternate_first_messages':['Wait.']});self.assertEqual(p['source_kind'],'vflip_authoring_only');self.assertEqual(len(p['draft']['starting_scenarios']),2);self.assertNotIn('full_description',p['draft'])
 def test_unsupported_persona(self):
  with self.assertRaises(ValueError):conversion.convert({'schema':'vflip_persona_v1','schema_version':1,'persona':{}})
 def test_st_missing_name(self):
  with self.assertRaises(ValueError):conversion.convert({'entries':{'0':{'content':'A','key':[]}}})
 def test_st_hooks_and_disabled(self):
  p=conversion.convert({'entries':{'0':{'comment':'Gate','content':'The gate closes.','key':['gate'],'constant':True},'1':{'content':'Hidden.','key':[],'disable':True}}},name='Harbor');self.assertEqual(len(p['draft']['content']),1);self.assertIn('gate',p['draft']['content'][0]['text']);self.assertTrue(any(x['path']=='entries.1' for x in p['review']));self.assertNotIn('id',p['draft']['content'][0])
 def test_vflip_lore_gates_reported(self):
  p=conversion.convert({'schema':'vflip_lorebook_v1','schema_version':1,'name':'Harbor','entries':[{'title':'Gate','content':'Closed at dusk.','keys':['gate'],'enabled':True,'probability':30,'revealMinCloseness':4}]});self.assertTrue(any(x['path'].endswith('revealMinCloseness') for x in p['review']))
 def test_build_requires_review(self):
  r=conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':meta()});self.assertFalse(r['ready']);self.assertIsNone(r['payload'])
 def test_build_valid_private(self):
  r=conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':meta(),'reviewed':True});self.assertTrue(r['ready']);self.assertTrue(audit(r['payload'])['structure_ok']);self.assertEqual(r['payload']['id'],ID);self.assertEqual(r['payload']['image']['id'],ID);self.assertFalse(r['native_verified']);self.assertEqual(r['payload']['access_level'],'private')
 def test_build_missing_flags_no_guess(self):
  m=meta();del m['sus'];r=conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':m,'reviewed':True});self.assertFalse(r['ready'])
 def test_build_invalid_tags(self):
  m=meta();m['tags']=['Female'];self.assertFalse(conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':m,'reviewed':True})['ready'])
 def test_lore_generates_chapters_unless_supplied(self):
  d=conversion.convert({'entries':{'0':{'content':'A gate.','key':['gate']}}},name='Harbor')['draft'];m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]};self.assertTrue(conversion.build({'draft':d,'metadata':m,'reviewed':True})['ready']);m['chapter_ids']=[ID2];r=conversion.build({'draft':d,'metadata':m,'reviewed':True});self.assertTrue(r['ready']);self.assertEqual(r['payload']['content'][0]['id'],ID2)
 def test_lore_rejects_duplicate_refs(self):
  d=conversion.convert({'entries':{'0':{'content':'A gate.','key':[]},'1':{'content':'A tower.','key':[]}}},name='Harbor')['draft'];m={'short_description':'Harbor lore','image_id':ID,'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[],'chapter_ids':[ID2,ID2]};self.assertFalse(conversion.build({'draft':d,'metadata':m,'reviewed':True})['ready'])
 def test_object_starter_setup_needs_review(self):
  s=vflip();s['avatar']['firstMessages']=[{'text':'"Good evening."','setup':'At the pier.'}];p=conversion.convert(s);self.assertEqual(p['draft']['starting_scenarios'][1]['message'],'"Good evening."');self.assertTrue(any(x['path']=='avatar.firstMessages[0].setup' for x in p['review']))
 def test_malformed_object_starter(self):
  s=vflip();s['avatar']['firstMessages']=[{'text':42,'setup':'At the pier.'}];self.assertRaises(ValueError,conversion.convert,s)

class PlaceholderUUID(unittest.TestCase):
 def test_new_companion_uses_one_generated_uuid(self):
  from uuid import UUID
  m=meta();m.pop('image_id',None);req={'draft':conversion.convert(tavern())['draft'],'metadata':m,'reviewed':True}
  a=conversion.build(req);z=conversion.build(req);self.assertTrue(a['ready'],a['errors']);p=a['payload'];self.assertEqual(UUID(p['id']).version,4);self.assertEqual(p['id'],p['image']['id']);self.assertNotEqual(p['id'],z['payload']['id']);self.assertIn('id',a['generated_uuid_fields']);self.assertNotIn('author_id',p)
 def test_explicit_object_uuid_replicated(self):
  m=meta();m.pop('image_id',None);m['object_id']=ID2;r=conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':m,'reviewed':True});self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['id'],ID2);self.assertEqual(r['payload']['image']['id'],ID2)
 def test_explicit_distinct_image_preserved(self):
  m=meta();m['object_id']=ID2;r=conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':m,'reviewed':True});self.assertTrue(r['ready']);self.assertEqual(r['payload']['id'],ID2);self.assertEqual(r['payload']['image']['id'],ID)
 def test_invalid_explicit_uuid_blocks(self):
  m=meta();m['object_id']='invalid';self.assertFalse(conversion.build({'draft':conversion.convert(tavern())['draft'],'metadata':m,'reviewed':True})['ready'])
 def test_new_lorebook_uuid_and_unique_chapters(self):
  from uuid import UUID
  d={'name':'Harbor','content':[{'title':'A','text':'Gate.'},{'title':'B','text':'Tower.'}]};m={'short_description':'Harbor lore','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  r=conversion.build({'draft':d,'metadata':m,'reviewed':True});self.assertTrue(r['ready'],r['errors']);p=r['payload'];self.assertEqual(p['id'],p['image_id']);ids=[p['id']]+[c['id'] for c in p['content']];self.assertEqual(len(set(ids)),3);self.assertTrue(all(UUID(x).version==4 for x in ids));self.assertNotIn('author_id',p)
 def test_chapter_cannot_reuse_object_id(self):
  d={'name':'Harbor','content':[{'title':'A','text':'Gate.'}]};m={'short_description':'Harbor lore','object_id':ID,'chapter_ids':[ID],'nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
  self.assertFalse(conversion.build({'draft':d,'metadata':m,'reviewed':True})['ready'])
