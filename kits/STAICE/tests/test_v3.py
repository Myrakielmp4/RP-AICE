import unittest, copy, base64, json
from STAICE_CORE.native import card, inspect
from STAICE_CORE.cards import convert, card_v3
from STAICE_CORE.pngcard import embed, extract, chunks
from test_core import png, chunk

class V3(unittest.TestCase):
 def test_v3_default(self):
  x=card_v3({'name':'test'}); self.assertTrue(inspect(x)['valid']); self.assertEqual(x['data']['group_only_greetings'],[])
 def test_group_required(self):
  x=card_v3({'name':'test'}); del x['data']['group_only_greetings']; self.assertFalse(inspect(x)['valid'])
 def test_v3_strings(self):
  with self.assertRaises(ValueError): card_v3({'name':'test','nickname':3})
 def test_asset_shape(self):
  with self.assertRaises(ValueError): card_v3({'name':'test','assets':[{'uri':'x'}]})
 def test_preserve_unknown(self):
  x=card({'name':'test','extensions':{'custom':{'x':1}}}); x['unknown']=42; y=convert(x,3); self.assertEqual(y['card']['unknown'],42); self.assertEqual(y['card']['data']['extensions'],x['data']['extensions']); self.assertEqual(x['spec'],'chara_card_v2')
 def test_downgrade_refuses(self):
  with self.assertRaises(ValueError):convert(card_v3({'name':'test','nickname':'other'}),2)
 def test_downgrade_explicit(self):
  x=card_v3({'name':'test','nickname':'other'}); y=convert(x,2,allow_loss=True); self.assertTrue(y['warnings']); self.assertEqual(y['card']['data']['extensions']['staice_v3_preserved']['fields']['nickname'],'other'); self.assertNotIn('nickname',y['card']['data'])
 def test_collision(self):
  with self.assertRaises(ValueError): convert(card_v3({'name':'test','nickname':'other','extensions':{'staice_v3_preserved':1}}),2,allow_loss=True)
 def test_regex_required(self):
  x=card_v3({'name':'test'}); x['data']['character_book']={'extensions':{},'entries':[{'keys':['a'],'content':'b','enabled':True,'insertion_order':1,'extensions':{}}]}; self.assertFalse(inspect(x)['valid'])
 def test_string_id(self):
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[{'id':'one','keys':['a'],'content':'b','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}]}}); self.assertTrue(inspect(x)['valid']); self.assertRaises(ValueError,convert,x,2)
 def test_literal_conversion(self):
  x=card({'name':'test','character_book':{'extensions':{},'entries':[{'keys':['a'],'content':'b','enabled':True,'insertion_order':1,'extensions':{}}]}}); y=convert(x,3); self.assertFalse(y['card']['data']['character_book']['entries'][0]['use_regex'])
 def test_dual_png(self):
  x=card_v3({'name':'test'}); raw=embed(png(),x,dual=True); self.assertEqual(extract(raw),x); self.assertEqual(len([1 for k,d in chunks(raw) if k==b'tEXt' and d.startswith((b'chara\0',b'ccv3\0'))]),2)
 def test_dual_conflict(self):
  x=card_v3({'name':'v3'}); y=card({'name':'v2'}); raw=embed(png(),y); raw=raw[:-12]+chunk(b'tEXt',b'ccv3\0'+base64.b64encode(json.dumps(x).encode()))+chunk(b'IEND',b''); self.assertEqual(extract(raw),x)
 def test_duplicate_png_refused(self):
  raw=embed(png(),card({'name':'a'})); extra=next(d for k,d in chunks(raw) if k==b'tEXt' and d.startswith(b'chara\0')); raw=raw[:-12]+chunk(b'tEXt',extra)+chunk(b'IEND',b''); self.assertRaises(ValueError,extract,raw)
 def test_v3_replacement_guard(self):
  self.assertRaises(ValueError,embed,embed(png(),card_v3({'name':'a'})),card({'name':'b'}))
 def test_regex_downgrade_disables_and_preserves_enabled(self):
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[{'keys':['a.*'],'content':'b','enabled':True,'insertion_order':1,'extensions':{},'use_regex':True}]}})
  y=convert(x,2,True)['card'];self.assertFalse(y['data']['character_book']['entries'][0]['enabled']);self.assertTrue(y['data']['extensions']['staice_v3_preserved']['entries'][0]['fields']['enabled'])
 def test_decorator_downgrade_refused(self):
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[{'keys':['a'],'content':'@@depth 3\nb','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}]}});self.assertRaises(ValueError,convert,x,2,True)
 def test_reupgrade_warns(self):
  x=convert(card_v3({'name':'test','nickname':'other'}),2,True)['card'];self.assertTrue(convert(x,3)['warnings'])
 def test_literal_slash_downgrade_refused_without_consent(self):
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[{'id':7,'keys':['/gate/i'],'content':'Gate lore','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}]}})
  with self.assertRaises(ValueError):convert(x,2)
 def test_literal_slash_secondary_downgrade_preserves_and_disables(self):
  entry={'id':7,'keys':['city'],'secondary_keys':['/gate/i'],'selective':True,'content':'Gate lore','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[entry]}});original=copy.deepcopy(x)
  result=convert(x,2,True);d=result['card']['data'];e=d['character_book']['entries'][0]
  self.assertEqual(e['secondary_keys'],entry['secondary_keys']);self.assertEqual(e['content'],entry['content']);self.assertFalse(e['enabled']);self.assertEqual(d['extensions']['staice_v3_preserved']['entries'][0]['fields'],{'use_regex':False,'enabled':True});self.assertTrue(result['warnings']);self.assertEqual(x,original)
 def test_dual_png_refuses_unsafe_literal_projection(self):
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[{'keys':['/gate/i'],'content':'Gate lore','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}]}})
  with self.assertRaises(ValueError):embed(png(),x,dual=True)
