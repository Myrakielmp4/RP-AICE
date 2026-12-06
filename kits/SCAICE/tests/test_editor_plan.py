import unittest
from native import new_draft
from lore_engine import plan_editor_bundle

class EditorPlanTests(unittest.TestCase):
 def draft(self):
  return new_draft('spicychat','character',{'title':'Ada','description':'Archivist.','personality':'Curious.','premise':'At the port.','openings':['The bell rings.','The door opens.'],'examples':['{{char}}: Wait.'],'publication':'Public synopsis.'},{'creator_notes':'Private notes.','system_prompt':'Private guidance.','mes_example':'Foreign example.'})
 def test_selected_opening_and_private_separation(self):
  r=plan_editor_bundle(dict(character=self.draft(),lorebooks=[],visibility='private',selected_opening=1));self.assertEqual(r['editor_fields']['greeting'],'The door opens.');self.assertEqual(r['retained_openings'],[{'index':0,'text':'The bell rings.'}]);self.assertEqual(r['review_only']['creator_notes'],'Private notes.');self.assertNotIn('Private',str(r['editor_fields']));self.assertFalse(r['native_verified']);self.assertEqual(r['editor_fields']['personality'],'Archivist.\n\nCurious.')
 def test_incompatible_attachment(self):
  b=new_draft('spicychat','lorebook',{'title':'World','activation_plan':'Test','entries':[{'name':'Port','keywords':['port'],'content':'A harbor.'}]});r=plan_editor_bundle(dict(character=self.draft(),lorebooks=[b],visibility='public',selected_opening=0));self.assertTrue(r['blocking']);self.assertIsNone(r['editor_fields'])
 def test_preserve_unslotted_sections(self):
  d=self.draft();d['sections']['instructions']='Always use scene boundaries.';r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertEqual(r['unmapped_sections']['instructions'],'Always use scene boundaries.')

 def test_differing_title_preserved(self):
  d=self.draft();d['sections']['character_name']='Ada';d['sections']['title']='Ada — The Port';r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertEqual(r['editor_fields']['name'],'Ada');self.assertEqual(r['editor_fields']['title'],'Ada — The Port');self.assertNotIn('title',r['unmapped_sections'])

 def test_no_invented_public_description_field(self):
  d=self.draft();r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertNotIn('public_description',r['editor_fields']);self.assertEqual(r['unmapped_sections']['publication'],d['sections']['publication'])
 def test_blank_explicit_name_is_not_silently_replaced(self):
  d=self.draft();d['sections']['character_name']=' ';r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertTrue(r['blocking']);self.assertIsNone(r['editor_fields']);self.assertIn('name-length',{f['code'] for f in r['findings']})
 def test_documented_name_and_title_bounds(self):
  for field,value,code in [('character_name','A'*21,'name-length'),('character_name','A@da','name-characters'),('title','A'*101,'title-length'),('title','A','title-length')]:
   with self.subTest(field=field,value=value):
    d=self.draft();d['sections']['character_name']='Ada';d['sections'][field]=value;r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertTrue(r['blocking']);self.assertIsNone(r['editor_fields']);self.assertIn(code,{f['code'] for f in r['findings']})
 def test_combined_personality_limit_and_source_unchanged(self):
  import copy
  d=self.draft();d['sections']['description']='a'*2500;d['sections']['personality']='b'*2499;before=copy.deepcopy(d);r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertTrue(r['blocking']);self.assertIsNone(r['editor_fields']);self.assertEqual(d,before);self.assertIn('personality-length',{f['code'] for f in r['findings']})
 def test_selected_greeting_limit_and_retained_opening(self):
  d=self.draft();d['sections']['openings']=['x'*2001,'A bell rings.'];r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertTrue(r['blocking']);self.assertIn('greeting-length',{f['code'] for f in r['findings']});r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=1));self.assertFalse(r['blocking']);self.assertEqual(r['retained_openings'][0]['text'],'x'*2001);self.assertIn('alternate-greeting-length',{f['code'] for f in r['findings']})
 def test_exact_boundaries(self):
  d=self.draft();d['sections'].update(character_name='A'*20,title='T'*100,description='a'*2500,personality='b'*2498,openings=['g'*2000]);r=plan_editor_bundle(dict(character=d,visibility='private',selected_opening=0));self.assertFalse(r['blocking']);self.assertEqual(len(r['editor_fields']['personality']),5000);self.assertEqual(r['editor_fields']['title'],'T'*100)
 def test_unlisted_visibility_without_lore(self):
  r=plan_editor_bundle(dict(character=self.draft(),visibility='unlisted',selected_opening=0));self.assertFalse(r['blocking']);self.assertEqual(r['visibility'],'unlisted')
 def test_unlisted_visibility_with_lore_blocks_attachment(self):
  b=new_draft('spicychat','lorebook',{'title':'World','activation_plan':'Test','entries':[{'name':'Port','keywords':['port'],'content':'A harbor.'}]});r=plan_editor_bundle(dict(character=self.draft(),lorebooks=[b],visibility='unlisted',selected_opening=0));self.assertTrue(r['blocking']);self.assertIn('visibility',{f['code'] for f in r['findings']})


class StandaloneLoreTests(unittest.TestCase):
 def request(self):
  d=EditorPlanTests().draft();b=new_draft('spicychat','lorebook',{'title':'World','activation_plan':'Test','entries':[{'name':'Port','keywords':['port'],'content':'A harbor.'},{'name':'Gate','keywords':['gate'],'content':'Gate locked.'}]})
  return dict(character=d,lorebooks=[b],visibility='public',selected_opening=0,standalone_notes={'0/0':'scenario'})
 def test_public_standalone_conservation(self):
  from copy import deepcopy
  q=self.request();before=deepcopy(q);r=plan_editor_bundle(q)
  self.assertFalse(r['blocking']);self.assertEqual(r['attachment_count'],0);self.assertEqual(r['source_book_count'],1)
  self.assertEqual(r['editor_fields']['scenario'],'At the port.\n\nPort:\nA harbor.')
  self.assertEqual(r['standalone_note_coverage']['placed'],{'0/0':'scenario'})
  self.assertEqual(r['standalone_note_coverage']['unplaced'],['0/1'])
  self.assertEqual(r['standalone_note_coverage']['conditional_became_fixed'],['0/0'])
  self.assertEqual(r['lorebook_worksheets'],[]);self.assertEqual(r['standalone_source_books'],q['lorebooks'])
  self.assertEqual(q,before);self.assertFalse(r['native_verified'])
 def test_limit_checked_after_placement(self):
  q=self.request();q['character']['sections']['description']='a'*4990;q['character']['sections']['personality']='';q['standalone_notes']={'0/0':'personality'}
  r=plan_editor_bundle(q);self.assertTrue(r['blocking']);self.assertIsNone(r['editor_fields']);self.assertIn('personality-length',{f['code'] for f in r['findings']});self.assertEqual(r['standalone_source_books'],q['lorebooks'])
 def test_invalid_source_or_destination_rejected(self):
  for m in ({'0/9':'scenario'},{'0/0':'title'},{'0/0':True},None):
   q=self.request();q['standalone_notes']=m
   with self.assertRaises(ValueError):plan_editor_bundle(q)
 def test_unsupported_local_trigger_does_not_block_source_only(self):
  q=self.request();q['lorebooks'][0]['sections']['entries'][1]['keywords']=['a*b'];r=plan_editor_bundle(q)
  self.assertFalse(r['blocking']);self.assertIn('unsupported-key',{f['code'] for f in r['findings']})
 def test_multiple_source_books_not_multiple_attachments(self):
  q=self.request();q['lorebooks']*=2;q['standalone_notes']={'1/1':'personality'};r=plan_editor_bundle(q)
  self.assertFalse(r['blocking']);self.assertIn('Gate:\nGate locked.',r['editor_fields']['personality']);self.assertEqual(r['attachment_count'],0);self.assertEqual(r['source_book_count'],2)
