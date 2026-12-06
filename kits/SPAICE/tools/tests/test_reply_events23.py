import copy,unittest
from SPAICE_CORE.reply_events import compile_events, step
R={'domain':'quest','variables':[{'id':'xp','type':'number','default':0,'min':0,'max':100,'integer':True},{'id':'found','type':'boolean','default':False},{'id':'place','type':'text','default':'unknown'}],'events':[{'id':'found','set':{'found':True,'place':'Étage 1'},'add':{'xp':10}},{'id':'failed','set':{},'add':{}}]}
S={'xp':0,'found':False,'place':'unknown','rp_seq':0,'rp_pending':0}
U='/resolve quest 1'; G='The door opens.\n[rp-result:quest:1:found]'
class ReplyEvents(unittest.TestCase):
 def test_pack(self):
  r=compile_events(R);self.assertTrue(r['audit']['structure_ok']);self.assertEqual(r['scripts'],2);self.assertEqual(r['llm_rules'],0)
 def test_commit(self):
  p=step(R,S,'pre',U);self.assertEqual(p,{'rp_pending':1});self.assertEqual(step(R,{**S,**p},'post',U,G),{'rp_pending':0,'rp_seq':1,'xp':10,'found':True,'place':'Étage 1'})
 def test_unarmed(self):self.assertEqual(step(R,S,'post',U,G),{})
 def test_invalid_user(self):
  for u in ('quote '+U,'/resolve other 1','/resolve quest 01','/save '+U,'/load\n'+U,'/resolve quest 2'):
   self.assertEqual(step(R,S,'pre',u),{})
 def test_malformed_reply(self):
  for g in (G+'\n'+G,'quote [rp-result:quest:1:found]','[rp-result:quest:2:found]','[rp-result:quest:1:unknown]','[rp-result:other:1:found]','[rp-result:quest:1:found]\n[rp-result:other:1:found]'):
   self.assertEqual(step(R,{**S,'rp_pending':1},'post',U,g),{'rp_pending':0})
 def test_replay(self):self.assertEqual(step(R,{**S,'rp_seq':1},'pre',U),{})
 def test_bounds_atomic(self):self.assertEqual(step(R,{**S,'xp':95,'rp_pending':1},'post',U,G),{'rp_pending':0})
 def test_zero_change_event(self):self.assertEqual(step(R,{**S,'rp_pending':1},'post',U,'[rp-result:quest:1:failed]'),{'rp_pending':0,'rp_seq':1})
 def test_other_turn(self):self.assertEqual(step(R,{**S,'rp_pending':1},'post','unrelated',G),{'rp_pending':0})
 def test_invalid_config(self):
  for patch in ({'xp':True},{'missing':1},{'rp_seq':1}):
   r=copy.deepcopy(R);r['events'][0]['set']=patch
   with self.assertRaises(ValueError):compile_events(r)
 def test_reserved_slots(self):
  r=copy.deepcopy(R);r['variables'].append({'id':'rp_seq','type':'boolean','default':False})
  with self.assertRaises(ValueError):compile_events(r)
 def test_reset_stale(self):self.assertEqual(step(R,{**S,'rp_pending':1},'pre','ordinary prose'),{'rp_pending':0})
