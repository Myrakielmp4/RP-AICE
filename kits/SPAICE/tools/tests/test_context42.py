import unittest
from SPAICE_CORE.release_matrix import context_review, chapter_fingerprint

class ContextReviewTests(unittest.TestCase):
 def setUp(self):
  self.source={'content':[{'title':'A','text':'Origin'},{'title':'B','text':'Type and statistics:\nfixture'},{'title':'C','text':'Unfinished'}]}
  self.ctx={'common_chapters':[{'title':'Setting','text':'Summary'}],'master':{'chapters':[]},'breaker':{'chapters':[]}}
  self.plan={'A':{'sha256':chapter_fingerprint(self.source['content'][0]),'status':'partial','targets':['common:Setting'],'reason':'Summary only'},'C':{'sha256':chapter_fingerprint(self.source['content'][2]),'status':'pending','targets':[],'reason':'Not implemented'}}
 def test_exact_review(self):
  r=context_review(self.source,self.ctx,self.plan)
  self.assertEqual(r['context_count'],2);self.assertEqual(r['counts'],{'covered':0,'partial':1,'pending':1});self.assertFalse(r['complete'])
 def test_missing_review(self):
  del self.plan['C']
  with self.assertRaises(ValueError):context_review(self.source,self.ctx,self.plan)
 def test_changed_source(self):
  self.source['content'][0]['text']='Changed'
  with self.assertRaises(ValueError):context_review(self.source,self.ctx,self.plan)
 def test_missing_target(self):
  self.plan['A']['targets']=['master:Nonexistent']
  with self.assertRaises(ValueError):context_review(self.source,self.ctx,self.plan)
 def test_duplicate(self):
  self.source['content'].append(self.source['content'][0])
  with self.assertRaises(ValueError):context_review(self.source,self.ctx,self.plan)
 def test_complete(self):
  self.plan['A']['status']='covered';self.plan['C'].update(status='covered',targets=['common:Setting'])
  self.assertTrue(context_review(self.source,self.ctx,self.plan)['complete'])
 def test_pending_target_rejected(self):
  self.plan['C']['targets']=['common:Setting']
  with self.assertRaises(ValueError):context_review(self.source,self.ctx,self.plan)
