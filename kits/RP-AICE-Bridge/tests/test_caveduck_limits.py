import unittest
from bridge_core.editor_targets import plan_editor
class NewLimits(unittest.TestCase):
 def plan(self,n=1,key='port',body='Lore',name='Book'):
  return plan_editor({'target':'caveduck','name':name,'source':{'entries':{str(i):{'key':[key],'comment':str(i),'content':body} for i in range(n)}}})
 def test_150(self):self.assertEqual(len(self.plan(150)['draft']['sections']['entries']),150)
 def test_151(self):self.assertRaises(ValueError,self.plan,151)
 def test_body(self):self.assertRaises(ValueError,self.plan,body='x'*401)
 def test_key(self):self.assertRaises(ValueError,self.plan,key='x'*51)
 def test_title(self):self.assertRaises(ValueError,self.plan,name='x'*21)
