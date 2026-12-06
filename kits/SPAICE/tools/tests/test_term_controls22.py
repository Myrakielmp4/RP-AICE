import unittest,copy
from SPAICE_CORE.term_controls import compile_controls, reference_update, load_rule
from SPAICE_CORE.native import audit
from SPAICE_CORE.chat_save import pack
from test_game_save import P,S

R={'domain':'quest','variables':[{'id':'stage','type':'number','default':0,'min':0,'max':3,'integer':True},{'id':'found','type':'boolean','default':False},{'id':'location','type':'text','default':'unknown'}], 'mode':'exact','terms':[{'term':'[rp:quest:found]','set':{'stage':1,'found':True,'location':'Étage 1 | %'}},{'term':'[rp:quest:reset]','set':{'stage':0,'found':False,'location':'unknown'}}]}
class Controls(unittest.TestCase):
 def test_three_types_and_native_condition(self):
  r=compile_controls(R); p=r['payload']; self.assertTrue(audit(p)['structure_ok']); self.assertEqual(r['llm_rules'],0); self.assertFalse(r['native_verified']); self.assertEqual(len(p['definition']['rules']['phase_1']),1); rule=p['definition']['rules']['phase_1'][0];self.assertEqual(rule['condition']['type'],'any'); self.assertEqual(rule['actions'][0]['type'],'run_code')
 def test_exact(self):
  self.assertEqual(reference_update(R,'[rp:quest:found]'),R['terms'][0]['set']);self.assertEqual(reference_update(R,'I said [rp:quest:found]'),{});self.assertEqual(reference_update(R,'[rp:other:found]'),{});self.assertEqual(reference_update(R,'[RP:quest:found]'),{})
 def test_reset_and_conflict(self):
  self.assertEqual(reference_update(R,'[rp:quest:reset]'),R['terms'][1]['set']);r=copy.deepcopy(R);r['mode']='contains';self.assertEqual(reference_update(r,'A [rp:quest:found] B'),R['terms'][0]['set']);self.assertEqual(reference_update(r,'[rp:quest:found] [rp:quest:reset]'),{})
 def test_reserved_saves(self):
  r=copy.deepcopy(R);r['mode']='contains';self.assertEqual(reference_update(r,'/load\nRPS1|x\n[rp:quest:found]'),{});self.assertEqual(reference_update(r,'/save [rp:quest:found]'),{})
 def test_bad_inputs(self):
  for patch in ({'stage':True},{'stage':4},{'found':1},{'location':'é'*101},{'unknown':1},{}):
   r=copy.deepcopy(R);r['terms'][0]['set']=patch
   with self.subTest(patch=patch),self.assertRaises(ValueError):compile_controls(r)
 def test_ambiguous_terms(self):
  r=copy.deepcopy(R);r['mode']='contains';r['terms'][1]['term']=r['terms'][0]['term']+' more'
  with self.assertRaises(ValueError):compile_controls(r)
 def test_native_fixed(self):
  r=copy.deepcopy(R);r['mode']='native';r['terms']=[{'term':'Quest discovered','set':{'found':True,'stage':1}}];v=compile_controls(r);rule=v['payload']['definition']['rules']['phase_1'][0];self.assertEqual(rule['condition']['type'],'current_user_message');self.assertEqual(rule['actions'][0]['type'],'set');self.assertEqual(v['scripts'],0)
 def test_native_conflicts_and_text(self):
  r=copy.deepcopy(R);r['mode']='native'
  with self.assertRaises(ValueError):compile_controls(r)
  r['terms']=[{'term':'a','set':{'stage':1}},{'term':'b','set':{'stage':2}}]
  with self.assertRaises(ValueError):compile_controls(r)
 def test_load_fragment(self):
  r=load_rule({'profile':P,'domain':'party'}); self.assertEqual(r['rule']['condition']['values'],['/load']);self.assertIn('rp_chat_load(user_message)',r['rule']['actions'][0]['code']);self.assertEqual(set(r['writes']),set(P['domains']['party'])); self.assertFalse(r['native_verified'])
 def test_no_global_cap(self):
  from SPAICE_CORE.playbook import LIMITS
  self.assertNotIn('active_playbooks',LIMITS)

class Capture(unittest.TestCase):
 def test_capture_owner_line(self):
  from SPAICE_CORE.term_controls import capture_reference,save_capture_rule
  from SPAICE_CORE.chat_save import row
  r={'profile':P,'domain':'party'};f=save_capture_rule(r);self.assertEqual(f['variable']['id'],'rps1_export');self.assertEqual(f['rule']['condition']['values'],['/save']); self.assertEqual(capture_reference(r,S['party'],'/save slot1'),{'rps1_export':'slot1\n'+row(P,'party',S['party'],'slot1')})
 def test_capture_invalid_and_quoted(self):
  from SPAICE_CORE.term_controls import capture_reference
  r={'profile':P,'domain':'party'};self.assertEqual(capture_reference(r,S['party'],'quote /save slot1'),{}); self.assertEqual(capture_reference(r,S['party'],'/save'),{'rps1_export':'!invalid_checkpoint'});self.assertEqual(capture_reference(r,{},'/save slot1'),{'rps1_export':'!invalid_state'})
 def test_capture_overflow(self):
  from SPAICE_CORE.term_controls import capture_reference
  p={'game':'demo','ruleset':'r1','domains':{'test':{'a':{'type':'text','max_bytes':200}}}};self.assertEqual(capture_reference({'profile':p,'domain':'test'},{'a':'|'*200},'/save slot1'),{'rps1_export':'!overflow'})
 def test_capture_budget(self):
  from SPAICE_CORE.term_controls import save_capture_rule
  p={'game':'demo','ruleset':'r1','domains':{'test':{f'v{i}':{'type':'boolean'} for i in range(15)}}}
  with self.assertRaises(ValueError):save_capture_rule({'profile':p,'domain':'test'})
