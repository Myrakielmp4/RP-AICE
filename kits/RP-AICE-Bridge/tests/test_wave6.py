import unittest, copy
from bridge_core.portable_contract import create
from bridge_core.editor_targets import plan_editor, build_editor
from bridge_core.editor_contract import new_draft, validate_draft

class NewPlatforms(unittest.TestCase):
 def source(self):
  return create(dict(name='Ada',description='Archivist',personality='Curious',scenario='A storm',first_mes='The bell rings.',alternate_greetings=['The door opens.'],system_prompt='Respect player choice',creator_notes='Private',mes_example='Ada: Wait.'))
 def approved(self,source,target,**extra):
  r=dict(source=source,target=target,**extra);p=plan_editor(r);return dict(r,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},draft=p['draft'])
 def test_transfer_preserves_private_and_openings(self):
  for target in ('caveduck','xchar','muahai'):
   with self.subTest(target=target):
    r=self.approved(self.source(),target);b=build_editor(r);self.assertTrue(b['ready'],b);self.assertFalse(b['native_verified']);self.assertEqual(b['payload']['sections']['openings'],['The bell rings.','The door opens.']);self.assertEqual(b['payload']['review_only']['creator_notes'],'Private');self.assertNotIn('Private',str(b['payload']['sections']))
 def test_tampering(self):
  r=self.approved(self.source(),'xchar');r['draft']['sections']['openings'].pop();self.assertFalse(build_editor(r)['ready'])
 def test_caveduck_episode_limit(self):
  s=self.source();s['data']['alternate_greetings']=['1','2','3'];self.assertRaises(ValueError,plan_editor,dict(target='caveduck',source=s))
 def test_caveduck_name_limit(self):
  s=self.source();s['data']['name']='x'*51;self.assertRaises(ValueError,plan_editor,dict(target='caveduck',source=s))
 def test_caveduck_lore_order(self):
  s={'entries':{'9':{'key':['port'],'comment':'Port','content':'A harbor'},'2':{'key':['bell'],'comment':'Bell','content':'An old bell'}}};r=self.approved(s,'caveduck',name='Town');b=build_editor(r);self.assertTrue(b['ready'],b);self.assertEqual([x['name'] for x in b['payload']['sections']['entries']],['Port','Bell'])
 def test_caveduck_lore_limit_and_separator(self):
  for entries in ({str(i):{'key':['x'],'comment':'Entry','content':'Text'} for i in range(151)},{'0':{'key':['a|b'],'comment':'A','content':'Text'}},{'0':{'key':['a'],'comment':'A','content':'Text','constant':True}}):
   self.assertRaises(ValueError,plan_editor,dict(target='caveduck',source={'entries':entries},name='Town'))
 def test_xchar_persona_separate(self):
  d=new_draft('xchar','persona',{'title':'Player','description':'Explorer'});self.assertEqual(validate_draft(d),d);self.assertRaises(ValueError,new_draft,'xchar','persona',{'title':'Player','description':'Explorer','openings':['Hello']})
 def test_muah_xcard_separate(self):
  d=new_draft('muahai','xcard',{'title':'Ada','core_data':'Archivist','look_like':'Brown coat'});self.assertEqual(validate_draft(d),d);self.assertRaises(ValueError,new_draft,'muahai','xcard',{'title':'Ada','look_like':'Brown coat'})
 def test_caveduck_world_separate(self):
  d=new_draft('caveduck','world',{'title':'City','setting':'A port'});self.assertEqual(validate_draft(d),d);self.assertRaises(ValueError,new_draft,'caveduck','world',{'title':'x'*61,'setting':'A port'})
