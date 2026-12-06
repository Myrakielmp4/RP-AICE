import unittest, copy
from bridge_core.risu_lore import plan_risu,build_risu

def book():return {'extensions':{},'entries':[{'keys':['harbor','port'],'content':'A quiet harbor.','extensions':{},'enabled':True,'insertion_order':100,'comment':'Harbor','secondary_keys':['ship'],'selective':True,'position':'after_char'}]}
def req():return {'source_format':'ccv2-book','source':book()}
def reviewed(r):
 p=plan_risu(r);return dict(r,reviewed=True,classification_reviewed=True,source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],accepted_losses=[l['path'] for l in p['losses']])
class RisuLore(unittest.TestCase):
 def test_v2(self):
  p=plan_risu(req());e=p['candidate']['data'][0];self.assertEqual((e['key'],e['secondkey'],e['selective']),('harbor,port','ship',True));self.assertIn('@runtime',[x['path'] for x in p['losses']]);self.assertEqual(build_risu(reviewed(req()))['payload'],p['candidate'])
 def test_v3(self):
  r=req();r['source_format']='ccv3-book';r['source']['entries'][0]['use_regex']=False;self.assertTrue(build_risu(reviewed(r))['ready'])
 def test_relay(self):
  r={'source_format':'risu-lore','source':plan_risu(req())['candidate']};self.assertEqual(build_risu(reviewed(r))['payload'],r['source'])
 def test_reject_unsafe(self):
  for change in ({'enabled':False},{'extensions':{'unknown':True}},{'case_sensitive':True},{'keys':['a,b']},{'content':'@@activate\ntext'},{'priority':20},{'insertion_order':0.5}):
   r=req();r['source']['entries'][0].update(change)
   with self.assertRaises(ValueError):plan_risu(r)
 def test_review(self):
  r=reviewed(req());r['accepted_losses']=[]
  with self.assertRaises(ValueError):build_risu(r)
 def test_source_change(self):
  r=reviewed(req());r['source']['entries'][0]['content']='changed'
  with self.assertRaises(ValueError):build_risu(r)
 def test_book_metadata(self):
  r=req();r['source'].update(name='Test',scan_depth=4);p=plan_risu(r);self.assertEqual(set(x['path'] for x in p['losses']),{'@runtime','/name','/scan_depth','/entries/0/position'})
