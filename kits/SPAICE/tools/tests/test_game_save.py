import unittest, copy, json
from SPAICE_CORE.game_save import create, restore, decode, encode, strict_read
from SPAICE_CORE.save_adapter import adapter
P={'game':'demo','ruleset':'r1','domains':{'party':{'hp':{'type':'integer','min':0,'max':100},'name':{'type':'text','max_bytes':200},'active':{'type':'boolean'}},'clock':{'seq':{'type':'integer','min':0,'max':1000}}}}
S={'party':{'hp':25,'name':'Évoli 🐾:','active':True},'clock':{'seq':2}}
class SaveTests(unittest.TestCase):
 def make(self):return create({'profile':P,'state':S,'slot':'slot1','checkpoint':'test'})
 def test_roundtrip(self):
  save=self.make(); out=restore({'profile':P,'save':save});self.assertEqual(out['state'],S);self.assertEqual(save,self.make())
 def test_corrupt(self):
  save=self.make();save['state']['party']['hp']=26
  with self.assertRaises(ValueError):restore({'profile':P,'save':save})
 def test_wrong_profile(self):
  p=copy.deepcopy(P);p['ruleset']='r2'
  with self.assertRaises(ValueError):restore({'profile':p,'save':self.make()})
 def test_missing_extra_and_types(self):
  for state in [{'party':S['party']},{**S,'unknown':{}},{**S,'party':{**S['party'],'hp':True}},{**S,'party':{**S['party'],'name':'é'*101}},{**S,'party':{**S['party'],'hp':101}}]:
   with self.subTest(state=state),self.assertRaises(ValueError):create({'profile':P,'state':state,'slot':'s','checkpoint':'c'})
 def test_unknown_schema_fields(self):
  p=copy.deepcopy(P);p['domains']['clock']['seq']['default']=0
  with self.assertRaises(ValueError):create({'profile':p,'state':S,'slot':'s','checkpoint':'c'})
 def test_transport_and_wrong_domain(self):
  cmd=encode(P,'party',S['party']);self.assertEqual(decode(P,'party',cmd),S['party']);self.assertIsNone(decode(P,'clock',cmd));self.assertIsNone(decode(P,'party',cmd+'x'));self.assertIsNone(decode(P,'party',cmd.replace('|25|','|025|')))
 def test_empty_text(self):
  v={**S['party'],'name':''};self.assertEqual(decode(P,'party',encode(P,'party',v)),v)
 def test_duplicate_json(self):
  with self.assertRaises(ValueError):strict_read('{"x":1,"x":2}')
 def test_immutable_input(self):
  original=copy.deepcopy(S);save=self.make();restore({'profile':P,'save':save})['state']['party']['hp']=0;self.assertEqual(S,original);self.assertEqual(save['state'],original)
 def test_confirmed_only(self):
  with self.assertRaises(ValueError):create({'profile':P,'state':S,'slot':'s','checkpoint':'c','unknown':True})
 def test_adapter(self):
  code=adapter({"profile":P,"domain":"party"})["code"];self.assertIn("rp_save_decode",code)
 def test_budget(self):
  p=copy.deepcopy(P);p['domains']['party']={f'v{i}':{'type':'boolean'} for i in range(16)}
  with self.assertRaises(ValueError):adapter({'profile':p,'domain':'party'})
