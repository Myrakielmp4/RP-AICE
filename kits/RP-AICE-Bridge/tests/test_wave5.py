import copy, unittest
from bridge_core.portable_contract import create
from bridge_core.editor_targets import plan_editor,build_editor
from bridge_core.editor_contract import new_draft
from bridge_core.portable_targets import plan_portable,build_portable

class Wave5(unittest.TestCase):
 def source(self):
  return create({'name':'Ada','description':'Archivist','personality':'Curious','scenario':'A missing map','first_mes':'A bell rings.','alternate_greetings':['The door opens.'],'mes_example':'Ada: Look.','creator_notes':'Private','system_prompt':'Keep agency','tags':['mystery']})
 def reviewed(self,p,**kw):
  return dict(kw,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']})
 def test_editor_destinations(self):
  for target in ('animegf','charsnap','tipsy','aicharactercards'):
   s=self.source();p=plan_editor({'source':s,'target':target});d=p['draft'];self.assertEqual(d['sections']['openings'],['A bell rings.','The door opens.']);self.assertEqual(d['review_only']['creator_notes'],'Private');self.assertEqual({x['source'] for x in p['mapping']},{'/data/'+k for k in s['data']});self.assertNotIn('publication',d['sections']);self.assertTrue(build_editor(self.reviewed(p,source=s,target=target,draft=d))['ready'])
 def test_publication_review(self):
  p=plan_editor({'source':self.source(),'target':'aicharactercards'});self.assertTrue(any('PNG' in x['reason'] for x in p['review']));self.assertFalse(build_editor({'source':self.source(),'target':'aicharactercards','draft':p['draft']})['ready'])
 def test_tipsy_single_opening_review(self):
  p=plan_editor({'source':self.source(),'target':'tipsy'});self.assertTrue(any('opening' in x['reason'].lower() for x in p['review']));self.assertTrue(any('alternate' in x['reason'].lower() for x in p['review']))
 def test_animegf_native_candidate(self):
  s=self.source();p=plan_portable({'source':s,'target':'animegf'});self.assertEqual(build_portable(self.reviewed(p,source=s,target='animegf'))['payload'],s)
 def test_unsupported_publication_native(self):
  with self.assertRaises(ValueError):plan_portable({'source':self.source(),'target':'aicharactercards'})
 def test_specific_worksheet(self):
  s={'title':'Ada','description':'Archivist','openings':['A bell rings.'],'background':'Local history','character_type':'single'};self.assertEqual(new_draft('tipsy','character',s)['sections'],s)
  with self.assertRaises(ValueError):new_draft('charsnap','character',s)
  with self.assertRaises(ValueError):new_draft('tipsy','character',dict(s,character_type='unknown'))
 def test_extension_refusal(self):
  s=self.source();s['data']['extensions']={'script':'do not run'}
  for target in ('animegf','charsnap','tipsy','aicharactercards'):
   with self.assertRaises(ValueError):plan_editor({'source':s,'target':target})
