import unittest, copy
from native import create
import chub_engine as c

def entry(key='port', content='The lighthouse is nearby.', **kw):
 return dict(keys=[key],content=content,extensions={},enabled=True,insertion_order=100,**kw)
def book(*entries, **kw):
 return dict(entries=list(entries),extensions={},scan_depth=2,token_budget=20,recursive_scanning=False,**kw)
def request(*entries, **kw):
 r=dict(books=[{'id':'shared','scope':'chat','book':book(*entries)}],messages=['port'],use_v2=True,chat_settings={},costs={'shared:'+str(i):5 for i in range(len(entries))},controls={},draws={},responding='Ada',player='Player',default_scan_depth=2,default_token_budget=20,priority_policy='higher_first',recursion_policy='all_candidates')
 r.update(kw);return r
class Chub(unittest.TestCase):
 def test_book_roundtrip(self):
  b=book(entry());self.assertEqual(c.build_book(b),b)
 def test_unknown_extensions(self):
  b=book(entry());b['entries'][0]['extensions']={'probability':30}
  with self.assertRaises(ValueError):c.build_book(b)
 def test_boolean_as_integer(self):
  b=book(entry());b['scan_depth']=True
  with self.assertRaises(ValueError):c.build_book(b)
 def test_duplicate_ids(self):
  with self.assertRaises(ValueError):c.build_book(book(entry(id=1),entry(id=1)))
 def test_card_embedded(self):
  card=create(dict(name='Ada',description='Pilot',first_mes='The bell rings.'));b=book(entry());out=c.embed({'card':card,'book':b});self.assertEqual(out['data']['character_book'],b);self.assertNotIn('character_book',card['data'])
 def test_no_replacement(self):
  card=create(dict(name='Ada',description='Pilot',first_mes='The bell rings.'));card['data']['character_book']=book(entry());
  with self.assertRaises(ValueError):c.embed({'card':card,'book':book(entry())})
 def test_whole_words(self):
  self.assertEqual(c.simulate(request(entry(),messages=['PORT']))['selected'],['shared:0']);self.assertEqual(c.simulate(request(entry(),messages=['portable']))['selected'],[])
 def test_case(self):
  self.assertEqual(c.simulate(request(entry(case_sensitive=True),messages=['PORT']))['selected'],[])
 def test_chat_override_depth(self):
  r=request(entry(),messages=['port','a','b'],chat_settings={'scan_depth':3});self.assertEqual(c.simulate(r)['selected'],['shared:0'])
  r['chat_settings']={};self.assertEqual(c.simulate(r)['selected'],[])
 def test_override_budget(self):
  r=request(entry(),chat_settings={'token_budget':4});self.assertEqual(c.simulate(r)['selected'],[])
 def test_secondary(self):
  r=request(entry(selective=True,secondary_keys=['key']));self.assertEqual(c.simulate(r)['selected'],[]);r['messages']=['port key'];self.assertEqual(c.simulate(r)['selected'],['shared:0'])
 def test_not(self):
  r=request(entry(selective=True,secondary_keys=['key']),controls={'shared:0':{'logic':'not_any'}});self.assertEqual(c.simulate(r)['selected'],['shared:0']);r['messages']=['port key'];self.assertEqual(c.simulate(r)['selected'],[])
 def test_prob_explicit(self):
  r=request(entry(),controls={'shared:0':{'probability':30}})
  with self.assertRaises(ValueError):c.simulate(r)
  r['draws']={'shared:0':30};self.assertEqual(c.simulate(r)['selected'],[]);r['draws']['shared:0']=29.9;self.assertEqual(c.simulate(r)['selected'],['shared:0'])
 def test_recurse(self):
  r=request(entry(),entry('lighthouse','A beacon.'));r['books'][0]['book']['recursive_scanning']=True;self.assertEqual(set(c.simulate(r)['selected']),{'shared:0','shared:1'})
 def test_recursive_budget_policy(self):
  r=request(entry(priority=1),entry('lighthouse','A beacon.',priority=3),entry('port','A harbor.',priority=2),chat_settings={'token_budget':5});r['books'][0]['book']['recursive_scanning']=True;self.assertEqual(c.simulate(r)['selected'],['shared:1'])
  r['recursion_policy']='selected_only';self.assertEqual(c.simulate(r)['selected'],['shared:2'])
 def test_disabled_constant(self):
  e=entry(constant=True);e['enabled']=False;self.assertEqual(c.simulate(request(e))['selected'],[])
 def test_scope_and_v2(self):
  r=request(entry());r['books'] += [{'id':'ada','scope':'character','owner':'Ada','book':book(entry())},{'id':'bryn','scope':'character','owner':'Bryn','book':book(entry())}];r['costs'].update({'ada:0':5,'bryn:0':5});self.assertEqual(set(c.simulate(r)['selected']),{'shared:0','ada:0'});r['use_v2']=False;self.assertEqual(c.simulate(r)['selected'],['shared:0'])
 def test_priority_and_order(self):
  a=entry(priority=3);a['insertion_order']=200;b=entry(priority=2);b['insertion_order']=10;r=request(a,b,entry(priority=1),chat_settings={'token_budget':10});self.assertEqual(c.simulate(r)['selected'],['shared:1','shared:0']);r['priority_policy']='lower_first';self.assertEqual(c.simulate(r)['selected'],['shared:1','shared:2'])
 def test_missing_cost(self):
  with self.assertRaises(ValueError):c.simulate(request(entry(),costs={}))
 def test_compare(self):
  a=request(entry());b=copy.deepcopy(a);b['messages']=['elsewhere'];self.assertEqual(c.compare({'before':a,'after':b})['removed'],['shared:0'])
 def test_prompt_original(self):
  card=create(dict(name='Ada',description='Pilot',first_mes='Bell.',system_prompt='{{original}} Speak briefly.',post_history_instructions='Keep continuity.'));r={'card':card,'use_v2':True,'user_system':'Roleplay.','user_post':'Stay in character.','format':'normal'};self.assertEqual(c.prompt_plan(r)['system'],'Roleplay. Speak briefly.');r['use_v2']=False;self.assertEqual(c.prompt_plan(r)['system'],'Roleplay.')
 def test_prompt_macro_duplicates(self):
  card=create(dict(name='Ada',description='Pilot',first_mes='Bell.'));r={'card':card,'use_v2':True,'user_system':'{{memory}} {{memory}}','user_post':'','format':'agnai'};self.assertIn('memory',c.prompt_plan(r)['duplicate_macros'])
 def test_stage_override(self):
  r={'character':[{'id':'maze','enabled':True,'config':{'size':5}}],'chat':[{'id':'maze','enabled':False,'config':{'size':8}}]};self.assertEqual(c.stage_plan(r)['effective'],r['chat'])
 def test_stage_duplicate(self):
  s={'id':'maze','enabled':True,'config':{}}
  with self.assertRaises(ValueError):c.stage_plan({'character':[s,s],'chat':[]})
 def test_stage_restore(self):
  r={'initialization':{'maze':1},'chat':{'seen':[1,2]},'messages':{'m1':{'pos':1},'m2':{'pos':2}},'target':'m1'};out=c.stage_restore(r);self.assertEqual(out['message_state'],{'pos':1});self.assertEqual(out['chat_state'],r['chat']);self.assertEqual(out['initialization_state'],r['initialization']);self.assertFalse(out['native_verified'])
 def test_stage_missing(self):
  with self.assertRaises(ValueError):c.stage_restore({'initialization':{},'chat':{},'messages':{},'target':'m1'})

 def test_null_book(self):
  card=create(dict(name='Ada',description='Pilot',first_mes='Bell.'));card['data']['character_book']=None
  with self.assertRaises(ValueError):c.card_with_book(card)
 def test_audit_collisions(self):
  b=book(entry(),entry('PORT'));self.assertEqual(c.audit_book(b)['collisions'],{'port':[0,1]});self.assertEqual(c.audit_book(b)['duplicate_content'],[[0,1]])
 def test_budget(self):
  r={'capacity':100,'output':10,'overhead':10,'fixed':30,'lore':20,'history':[10,25,15]};self.assertEqual(c.context_budget(r)['history_indices'],[2]);self.assertEqual(c.context_budget(r)['remaining'],15)
 def test_overbudget(self):
  r={'capacity':100,'output':50,'overhead':10,'fixed':60,'lore':0,'history':[]};self.assertEqual(c.context_budget(r)['overflow'],20)
 def test_observed(self):
  r={'simulation':request(entry()),'observed':['shared:9']};out=c.compare_observed(r);self.assertEqual(out['missing'],['shared:0']);self.assertEqual(out['unexpected'],['shared:9'])
 def test_content_compare(self):
  a=request(entry());b=copy.deepcopy(a);b['books'][0]['book']['entries'][0]['content']='Changed';self.assertEqual(c.compare({'before':a,'after':b})['changed_entries'],['shared:0'])
 def test_card_audit(self):
  card=create(dict(name='Ada',description='Pilot',first_mes='Bell.',alternate_greetings=['Bell.'],creator_notes='Hidden token ABC',system_prompt='Pilot'));card['data']['character_book']=book(entry(content='Pilot'))
  r=c.audit_bundle({'card':card,'private_markers':['ABC'],'use_v2':False});self.assertTrue(r['duplicate_openings']);self.assertEqual(r['public_marker_hits'],['creator_notes']);self.assertEqual(r['repeated_lore'],[0]);self.assertFalse(r['embedded_enabled'])
 def test_cli_examples(self):
  import subprocess,sys
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]
  for p in (root/'templates'/'chub').glob('*.json'):
   run=subprocess.run([sys.executable,str(root/'tool.py'),p.stem,str(p)],capture_output=True,text=True);self.assertEqual(run.returncode,0,p.name+': '+run.stdout+run.stderr)
  self.assertGreaterEqual(len(list((root/'templates'/'chub').glob('*.json'))),10)


class LoreContextReviewTests(unittest.TestCase):
 def test_dormant_entry_removal_is_visible_even_without_selection_change(self):
  before=request(entry(),entry('mountain','The summit is sacred.',id=9))
  after=copy.deepcopy(before);after['books'][0]['book']['entries'].pop()
  after['costs'].pop('shared:1')
  report=c.compare({'before':before,'after':after})
  self.assertEqual(report['removed'],[])
  self.assertEqual(report['source_removed'],['shared:1'])
  self.assertEqual(report['source_added'],[])
 def test_dormant_source_addition_is_distinct_from_activation(self):
  before=request(entry());after=copy.deepcopy(before)
  after['books'][0]['book']['entries'].append(entry('mountain','A sacred peak.'))
  result=c.compare({'before':before,'after':after})
  self.assertEqual(result['added'],[])
  self.assertEqual(result['source_added'],['shared:1'])
 def test_book_scope_and_settings_change_reported(self):
  before=request(entry());after=copy.deepcopy(before)
  after['books'][0].update(scope='character',owner='Ada')
  after['books'][0]['book']['scan_depth']=3
  after['chat_settings']={'token_budget':12}
  result=c.compare({'before':before,'after':after})
  self.assertEqual(result['changed_books'],['shared'])
  self.assertEqual(result['changed_settings'],['chat_settings'])
  self.assertFalse(result['order_changed'])
 def test_book_order_change_is_explicit(self):
  before=request(entry());before['books'].append({'id':'extra','scope':'chat','book':book(entry('mountain'))})
  after=copy.deepcopy(before);after['books'].reverse()
  self.assertTrue(c.compare({'before':before,'after':after})['book_order_changed'])
 def test_normalized_matches_not_exact_duplicates(self):
  result=c.audit_book(book(entry(content='US'),entry(content='us'),entry(content='US')))
  self.assertEqual(result['duplicate_content'],[[0,2]])
  self.assertEqual(result['normalized_content_matches'],[[0,1,2]])
 def test_source_volume_separates_disabled_entries_and_constant_candidates(self):
  disabled=entry(content='水',constant=True);disabled['enabled']=False
  report=c.audit_book(book(entry(content='é',constant=True),disabled,entry(content='Port')))
  volume=report['volume']
  self.assertEqual(volume['stored'],{'entries':3,'body_chars':6,'body_utf8_bytes':9})
  self.assertEqual(volume['disabled'],{'entries':1,'body_chars':1,'body_utf8_bytes':3})
  self.assertEqual(volume['enabled_constant'],{'entries':1,'body_chars':1,'body_utf8_bytes':2})
  self.assertEqual(volume['enabled_conditional'],{'entries':1,'body_chars':4,'body_utf8_bytes':4})
 def test_simulation_separates_stored_out_of_scope_and_budget_selection(self):
  disabled=entry(content='water');disabled['enabled']=False
  r=request(entry(content='é',priority=3),entry(content='{{char}}: 水',priority=1),disabled,chat_settings={'token_budget':5})
  r['books'].append({'id':'other','scope':'character','owner':'Bryn','book':book(entry(content='Other'))})
  result=c.simulate(r);v=result['context_volume']
  self.assertEqual(v['stored']['entries'],4)
  self.assertEqual(v['out_of_scope']['entries'],1)
  self.assertEqual(v['disabled_in_scope']['entries'],1)
  self.assertEqual(v['enabled_in_scope']['entries'],2)
  self.assertEqual(v['candidate_bodies']['entries'],2)
  self.assertEqual(v['selected_bodies'],{'entries':1,'body_chars':1,'body_utf8_bytes':2})
  self.assertEqual(result['used'],5)
  self.assertEqual(result['selected'],['shared:0'])
 def test_comparison_does_not_mutate_source(self):
  before=request(entry(),entry('mountain'));after=copy.deepcopy(before)
  after['books'][0]['book']['entries'].pop();after['costs'].pop('shared:1')
  snapshot=copy.deepcopy((before,after))
  c.compare({'before':before,'after':after})
  self.assertEqual((before,after),snapshot)
