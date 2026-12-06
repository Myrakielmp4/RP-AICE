import unittest
from native import create
from hammer import audit_lore,simulate_lore,compare_lore,test_lore_cases,context_budget,plan_model,plan_editor,audit_settings,reconcile_import

BOOK=[{'id':'fire','keys':'fire, flame','value':'The fire reveals the dragon.'},{'id':'dragon','keys':'dragon','value':'Dragon lore.'}]
def msg(role,text):return {'role':role,'text':text}
def card():return create({'name':'Ada','description':'Archivist','first_mes':'The bell rings.','alternate_greetings':['The door opens.'],'creator_notes':'Private note','post_history_instructions':'Keep history.'})
class HammerTests(unittest.TestCase):
 def test_partial_case(self):self.assertEqual(simulate_lore(BOOK,[msg('user','FIREFIGHTER')])['active'],['fire'])
 def test_not_recursive(self):self.assertEqual(simulate_lore(BOOK,[msg('user','fire')])['active'],['fire'])
 def test_once(self):self.assertEqual(simulate_lore(BOOK,[msg('user','fire flame'),msg('character','fire')])['active'],['fire'])
 def test_each_role(self):
  h=[msg('user','dragon'),msg('character','fire'),msg('character','x'),msg('character','y'),msg('user','x')]
  self.assertEqual(simulate_lore(BOOK,h)['active'],['dragon'])
 def test_no_cross_message(self):self.assertEqual(simulate_lore([{'id':'a','keys':'fire dragon','value':'x'}],[msg('user','fire'),msg('user','dragon')])['active'],[])
 def test_invalid_key(self):
  for key in ('','fire,',',fire','fire,,dragon'):
   with self.assertRaises(ValueError):audit_lore([{'id':'a','keys':key,'value':'x'}])
 def test_collision(self):self.assertTrue(audit_lore(BOOK+[{'id':'b','keys':'firefighter','value':'Dragon lore.'}])['overlaps'])
 def test_duplicate_id(self):
  with self.assertRaises(ValueError):audit_lore([BOOK[0],BOOK[0]])
 def test_comparison(self):self.assertEqual(compare_lore(BOOK,BOOK[1:],[msg('user','fire')])['lost'],['fire'])
 def test_comparison_reports_inactive_entry_removal(self):
  r=compare_lore(BOOK,BOOK[:1],[msg('user','fire')]);self.assertEqual(r['lost'],[]);self.assertEqual(r['removed_entries'],['dragon']);self.assertEqual(r['added_entries'],[])
 def test_comparison_reports_inactive_entry_addition(self):
  r=compare_lore(BOOK[:1],BOOK,[msg('user','fire')]);self.assertEqual(r['gained'],[]);self.assertEqual(r['added_entries'],['dragon']);self.assertEqual(r['removed_entries'],[])
 def test_comparison_reports_reordered_shared_entries(self):
  r=compare_lore(BOOK,list(reversed(BOOK)),[msg('user','unrelated')]);self.assertTrue(r['shared_entry_order_changed']);self.assertFalse(compare_lore(BOOK,BOOK[1:],[])['shared_entry_order_changed'])
 def test_cases(self):self.assertFalse(test_lore_cases(BOOK,[{'history':[msg('user','fire')],'expected':['dragon']}])['passed'])
 def test_budget(self):
  r=context_budget(1000,200,100,100,{'fire':150},['fire'],[300,200,100]);self.assertEqual(r['history_kept'],2);self.assertEqual(r['remaining'],150)
 def test_budget_overflow(self):self.assertTrue(context_budget(100,50,40,20,{},[],[])['overflow'])
 def test_cost_missing(self):
  with self.assertRaises(ValueError):context_budget(100,10,10,10,{},['fire'],[])
 def test_gpu_fit(self):
  r=plan_model(1000,100,100,100,1,1,1,16,1,2000,3000,2000,True,False);self.assertEqual(r['kv_bytes'],400);self.assertEqual(r['placement'],'gpu_capacity_possible')
 def test_split(self):self.assertEqual(plan_model(1000,100,100,100,1,1,1,16,1,800,900,2000,True,False)['placement'],'split_capacity_only')
 def test_unified(self):self.assertEqual(plan_model(1000,100,100,100,1,1,1,16,1,800,900,2000,True,True)['placement'],'insufficient_reported_capacity')
 def test_disk(self):self.assertFalse(plan_model(1000,100,100,100,1,1,1,16,1,2000,3000,999,True,False)['disk_fit'])
 def test_settings(self):
  r=audit_settings({'temperature':0.8,'top_p':0.9},{'top_p':0.5},'local',True);self.assertEqual(r['effective']['top_p'],0.5)
 def test_settings_invalid(self):
  with self.assertRaises(ValueError):audit_settings({'top_p':1.2},{},'local',False)
 def test_offline(self):self.assertFalse(audit_settings({}, {}, 'proxy',False)['offline_inference'])
 def test_editor_private(self):
  r=plan_editor(card(),BOOK,'local','Ada public','SFW');self.assertNotIn('Private note',str(r['editor_fields']));self.assertEqual(r['review_only']['creator_notes'],'Private note');self.assertEqual(len(r['editor_fields']['alternate_first_messages']),1)
 def test_import_mismatch(self):
  p=plan_editor(card(),BOOK,'local','Ada public','SFW')['editor_fields'];o=dict(p);o['first_message']='changed';self.assertIn('first_message',reconcile_import(p,o)['changed'])
 def test_secret(self):
  with self.assertRaises(ValueError):plan_editor(card(),BOOK,'cloud','Private note','SFW',['Private note'])
 def test_invalid_role(self):
  with self.assertRaises(ValueError):simulate_lore(BOOK,[msg('system','fire')])
 def test_boolean_cost(self):
  with self.assertRaises(ValueError):context_budget(True,0,0,0,{},[],[])
 def test_limit_key_count(self):
  with self.assertRaises(ValueError):audit_lore([{'id':'a','keys':','.join(['key']*129),'value':'x'}])
 def test_audit_bundle(self):
  from hammer import audit_bundle
  c=card();c['data']['alternate_greetings']=[c['data']['first_mes']];c['data']['scenario']='Dragon lore.';r=audit_bundle(c,BOOK);self.assertEqual(r['duplicate_openings'],[[0,1]]);self.assertIn('dragon',r['lore_in_fixed_fields']);self.assertFalse(r['native_verified'])
 def test_observed(self):
  from hammer import compare_observed
  r=compare_observed(BOOK,[msg('user','fire')],['dragon']);self.assertEqual(r['missing'],['fire']);self.assertEqual(r['unexpected'],['dragon'])
 def test_escaped_marker(self):
  with self.assertRaises(ValueError):plan_editor(card(),BOOK,'local','quoted "secret"','SFW',['"secret"'])
 def test_cli_templates(self):
  import subprocess,sys,json
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]
  for f in sorted((root/'templates').glob('*.request.json')):
   with self.subTest(template=f.name):
    p=subprocess.run([sys.executable,str(root/'tool.py'),f.name.removesuffix('.request.json'),str(f)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertFalse(json.loads(p.stdout)['native_verified'])
 def test_cli_failed_lore_case(self):
  import subprocess,sys,json,tempfile
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'case.json';f.write_text(json.dumps({'book':BOOK,'cases':[{'history':[msg('user','fire')],'expected':['dragon']}]}));p=subprocess.run([sys.executable,str(root/'tool.py'),'test-lore',str(f)],capture_output=True,text=True);self.assertEqual(p.returncode,2)


class EditorContextTests(unittest.TestCase):
 def test_personality_conserves_both_core_fields(self):
  from copy import deepcopy
  c=card();c['data']['personality']='Careful and patient.';before=deepcopy(c)
  r=plan_editor(c,BOOK,'local','Public note','SFW',introduction='Meet Ada',display_name='The Archivist')
  f=r['editor_fields'];self.assertNotIn('description',f);self.assertEqual(f['personality'],'Archivist\n\nCareful and patient.')
  self.assertEqual(f['introduction'],'Meet Ada');self.assertEqual(f['display_name'],'The Archivist');self.assertEqual(f['rating'],'Safe');self.assertEqual(c,before)
  self.assertEqual(r['core_source_fields'],['description','personality'])
 def test_legacy_plan_missing_intro_and_post_history_explicit(self):
  r=plan_editor(card(),BOOK,'local','Public note','SFW')
  self.assertIn('introduction_required',r['delivery_blockers']);self.assertIn('post_history_unplaced',r['delivery_blockers'])
  self.assertEqual(r['editor_fields']['personality'],'Archivist');self.assertEqual(r['review_only']['post_history_instructions'],'Keep history.')
 def test_limits_report_without_truncating(self):
  c=card();c['data']['description']='😀'*2501;c['data']['first_mes']='a'*2201
  r=plan_editor(c,BOOK,'local','Public note','Safe',introduction='x'*81)
  self.assertEqual(r['editor_fields']['personality'],c['data']['description'])
  self.assertEqual(r['field_limits']['personality']['utf16_units'],5002)
  self.assertEqual(r['field_limits']['personality']['limit'],5000)
  self.assertIn('personality',r['over_reference_fields']);self.assertIn('first_message',r['over_reference_fields']);self.assertIn('introduction',r['over_reference_fields'])
 def test_explicit_relocation_preserves_text_but_not_timing(self):
  c=card();c['data']['system_prompt']='Respect agency.'
  r=plan_editor(c,BOOK,'cloud','Public note','Mature',introduction='Archivist',place_post_history=True)
  self.assertEqual(r['editor_fields']['system_prompt'],'Respect agency.\n\nKeep history.')
  self.assertTrue(r['post_history_relocated']);self.assertFalse(r['post_history_position_preserved']);self.assertNotIn('post_history_unplaced',r['delivery_blockers'])
 def test_public_marker_in_intro_rejected(self):
  with self.assertRaises(ValueError):plan_editor(card(),BOOK,'local','Public note','SFW',['Secret'],introduction='Secret')
 def test_lore_body_inventory(self):
  b=[{'id':'a','keys':'port','value':'é'},{'id':'b','keys':'gate','value':'水'}]
  r=simulate_lore(b,[msg('user','port')]);v=r['context_volume']
  self.assertEqual(v['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
  self.assertEqual(v['active_candidates']['entries'],1);self.assertEqual(v['untriggered']['entries'],1)
 def test_opening_and_fixed_match_distinction(self):
  from hammer import audit_bundle
  c=card();c['data']['alternate_greetings']=[c['data']['first_mes'].upper()];c['data']['scenario']='DRAGON LORE.'
  r=audit_bundle(c,BOOK)
  self.assertEqual(r['duplicate_openings'],[]);self.assertEqual(r['normalized_opening_matches'],[[0,1]])
  self.assertNotIn('dragon',r['lore_in_fixed_fields']);self.assertIn('dragon',r['normalized_lore_in_fixed_fields'])
 def test_context_budget_qualifies_zero_cost(self):
  r=context_budget(1000,200,100,100,{'fire':0},['fire'],[300,200,100])
  self.assertFalse(r['complete_prompt_budget']);self.assertEqual(r['zero_cost_active'],['fire']);self.assertEqual(r['history_kept'],3)
