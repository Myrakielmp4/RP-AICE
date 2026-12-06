import unittest
from bridge_core.portable_contract import create
from bridge_core.editor_targets import plan_editor, build_editor
from bridge_core.editor_contract import new_draft

class NewEditorRoutes(unittest.TestCase):
 def source(self):
  return create({'name':'Tess','description':'Archivist','personality':'Curious','scenario':'A library closes','first_mes':'The clock chimes.','alternate_greetings':['The lantern fails.'],'mes_example':'Tess: Wait.','creator_notes':'Private','system_prompt':'Respect choices','tags':['mystery']})
 def request(self,target):
  s=self.source();p=plan_editor({'target':target,'source':s});return dict(target=target,source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},draft=p['draft'])
 def test_full_field_mapping_and_private_notes(self):
  for target in ('harpy','clankworld'):
   s=self.source();p=plan_editor({'source':s,'target':target});d=p['draft'];self.assertEqual({m['source'] for m in p['mapping']},{'/data/'+k for k in s['data']});self.assertEqual(d['sections']['openings'],['The clock chimes.','The lantern fails.']);self.assertEqual(d['review_only']['creator_notes'],'Private');self.assertNotIn('creator_notes',d['sections']);self.assertIn('@'+target+'/editor',{x['path'] for x in p['review']})
 def test_build_manual_not_native(self):
  for t in ('harpy','clankworld'):
   r=self.request(t);b=build_editor(r);self.assertTrue(b['ready'],b);self.assertFalse(b['native_verified']);self.assertIn('Manual',b['scope']);self.assertEqual(b['payload'],r['draft'])
 def test_unreviewed_or_changed_draft_is_rejected(self):
  for t in ('harpy','clankworld'):
   r=self.request(t);r['resolutions']={};self.assertFalse(build_editor(r)['ready']);r=self.request(t);r['draft']['sections']['openings'].pop();self.assertFalse(build_editor(r)['ready'])
 def test_unsupported_scripts_and_embedded_lore_not_silently_removed(self):
  for t in ('harpy','clankworld'):
   s=self.source();s['data']['character_book']={'entries':[]}
   with self.assertRaises(ValueError):plan_editor({'target':t,'source':s})
   with self.assertRaises(ValueError):new_draft(t,'script',{'title':'A'})
 def test_special_review_is_required(self):
  for t,k in [('harpy','lore-and-remix'),('clankworld','scenes-and-rules')]:
   p=plan_editor({'source':self.source(),'target':t});self.assertIn('@'+t+'/'+k,{x['path'] for x in p['review']})
