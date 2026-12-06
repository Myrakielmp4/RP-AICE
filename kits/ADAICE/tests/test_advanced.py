import unittest, copy
from advanced import context_budget, simulate, audit_cards, audit_scenario, compare_activation, plan_merge
from script_template import build_counter

def cards():
 return [{'title':'Archive','keys':'Archive, Ledger','value':'The Archive records events.'},{'title':'Cat','keys':'cat ','value':'A cat sleeps.'}]
def budget(**kw):
 return context_budget(**dict(dict(capacity=4000,required={'last_action':100,'front_memory':50,'authors_note':100,'plot_essentials':200,'ai_instructions':100,'story_summary':50},memory_bank=True),**kw))
class AdvancedTests(unittest.TestCase):
 def test_dynamic(self):
  b=budget();self.assertEqual(b['story_cards'],850);self.assertEqual(b['history'],1700);self.assertEqual(b['memory_bank'],850);self.assertEqual(b['scan_actions'],8)
 def test_required_trim(self):
  b=budget(capacity=1000,required={'last_action':200,'front_memory':100,'authors_note':300,'plot_essentials':200,'ai_instructions':200,'story_summary':100});self.assertEqual(b['included']['plot_essentials'],100);self.assertEqual(b['included']['ai_instructions'],0);self.assertEqual(b['story_cards'],75);self.assertEqual(b['scan_actions'],4)
 def test_required_overflow(self):
  b=budget(capacity=100,required={'last_action':90,'front_memory':20});self.assertEqual(b['overflow'],10);self.assertEqual(b['story_cards'],0)
 def test_no_memory(self):self.assertEqual(budget(memory_bank=False)['history'],2550)
 def test_bad_cost(self):
  for v in [True,-1,1.2]:
   with self.assertRaises(ValueError):budget(required={'last_action':v})
 def test_exact_spaces(self):
  r=simulate(cards(),['LEDGER','catalog'],100,[10,10]);self.assertEqual(r['candidates'],[])
  r=simulate(cards(),['a Ledger','CAT sleeps'],100,[10,10]);self.assertEqual(set(r['candidates']),{0,1})
 def test_expiry(self):self.assertEqual(simulate(cards(),['Archive']+['quiet']*4,100,[10,10])['candidates'],[])
 def test_dynamic_window(self):self.assertEqual(simulate(cards(),['Archive']+['quiet']*7,900,[10,10])['candidates'],[0])
 def test_no_recursive_activation(self):
  c=cards();c[0]['value']='The Archive knows a cat sleeps.';self.assertEqual(simulate(c,['Archive'],100,[10,10])['candidates'],[0])
 def test_budget_selection(self):
  r=simulate(cards(),['Archive','cat sleeps'],10,[10,10]);self.assertEqual(r['selected'],[1]);self.assertEqual(r['omitted'],[0]);self.assertFalse(r['native_verified'])
 def test_bad_inputs(self):
  with self.assertRaises(ValueError):simulate(cards(),['Archive'],100,[True,10])
  with self.assertRaises(ValueError):simulate(cards(),'Archive',100,[10,10])
 def test_audit(self):
  c=cards();c.append({'keys':'cat,Archive','value':c[0]['value'],'title':'Unmentioned'});codes={i['code'] for i in audit_cards(c)['findings']};self.assertTrue({'trigger_space','shared_trigger','overlapping_trigger','duplicate_entry','title_absent'}<=codes)
 def test_scenario(self):
  s=dict(title='Archive',public_description='secret code 123',opening='You decide to leave.',ai_instructions='Keep agency.',plot_essentials='The Archive records events.',authors_note='',story_cards=cards());codes={i['code'] for i in audit_scenario(s,['secret code 123'])['findings']};self.assertTrue({'private_exposure','player_agency','duplicate_fixed_lore'}<=codes)
 def test_private_story_card_visibility(self):
  s=dict(title='Archive',public_description='',opening='The bell rings.',ai_instructions='Keep agency.',plot_essentials='',authors_note='',story_cards=[{'keys':'Archive','value':'Secret code 123','type':'location'}]);r=audit_scenario(s,['Secret code 123']);self.assertIn('story_cards/0/value',{f['path'] for f in r['findings'] if f['code']=='private_exposure'})
 def test_compare_content(self):
  a=cards();b=copy.deepcopy(a);b[0]['value']='New fact';r=compare_activation(a,b,['Archive'],100,[10,10],[10,10]);self.assertEqual(r['changed_selected'],[0]);self.assertFalse(r['same'])
 def test_merge_safe(self):
  a=cards();b=[{'keys':'Museum','value':'Open.'}];r=plan_merge(a,b);self.assertEqual(r['cards'],a+b);self.assertTrue(r['replacement_required']);self.assertEqual(len(r['source_sha256']),64)
  with self.assertRaises(ValueError):plan_merge(a,[dict(a[0],value='Other')])
 def test_counter(self):
  js=build_counter('scene',3);self.assertIn('modifier(text)',js);self.assertNotIn('require(',js)
  with self.assertRaises(ValueError):build_counter('__proto__',3)


class StoryCardContextReview(unittest.TestCase):
 def test_dormant_source_revision_is_not_hidden_by_selection(self):
  before=cards();after=copy.deepcopy(before);after[1]['description']='Private creator note';after[1]['value']='A cat wakes.'
  r=compare_activation(before,after,['Archive'],100,[10,10],[10,10])
  self.assertEqual(r['changed_selected'],[])
  self.assertEqual(r['source_changed'],[1])
  self.assertEqual(r['source_fields_changed'],{'1':['description','value']})
 def test_dormant_source_addition_and_removal(self):
  before=cards();after=before+[{'keys':'mountain','value':'The summit is sacred.'}]
  r=compare_activation(before,after,['Archive'],100,[10,10],[10,10,5])
  self.assertEqual(r['added_candidates'],[]);self.assertEqual(r['source_added'],[2])
  r=compare_activation(after,before,['Archive'],100,[10,10,5],[10,10])
  self.assertEqual(r['removed_candidates'],[]);self.assertEqual(r['source_removed'],[2])
 def test_candidate_budget_and_selection_changes_separate(self):
  r=compare_activation(cards(),cards(),['Archive','cat sleeps'],10,[10,10],[5,11])
  self.assertEqual(r['source_changed'],[])
  self.assertEqual(r['cost_changed'],[0,1])
  self.assertEqual(r['added_selected'],[0]);self.assertEqual(r['removed_selected'],[1])
  self.assertTrue(r['selection_order_changed'])
 def test_exact_and_normalized_body_match_distinct(self):
  c=[{'keys':'A','value':'US'},{'keys':'B','value':'us'},{'keys':'C','value':'US'}]
  findings=audit_cards(c)['findings']
  self.assertEqual([x['cards'] for x in findings if x['code']=='duplicate_entry'],[[0,2]])
  self.assertEqual([x['cards'] for x in findings if x['code']=='normalized_entry_match'],[[0,1,2]])
 def test_source_body_and_metadata_volume_distinct(self):
  c=[{'keys':'port','value':'é','title':'É','description':'水','type':'place','useForCharacterCreation':True}]
  v=audit_cards(c)['volume']
  self.assertEqual(v['stored'],{'entries':1,'body_chars':1,'body_utf8_bytes':2})
  self.assertEqual(v['metadata_chars'],{'keys':4,'title':1,'type':5,'description':1})
  self.assertEqual(v['creator_options'],1)
 def test_simulation_partitions_stored_body_volume(self):
  c=[{'keys':'port','value':'é'},{'keys':'port','value':'水'},{'keys':'mountain','value':'Hill'}]
  r=simulate(c,['port'],5,[5,6,2]);v=r['context_volume']
  self.assertEqual(v['stored'],{'entries':3,'body_chars':6,'body_utf8_bytes':9})
  self.assertEqual(v['candidate_bodies']['entries'],2)
  self.assertEqual(v['selected_bodies'],{'entries':1,'body_chars':1,'body_utf8_bytes':2})
  self.assertEqual(v['budget_excluded_bodies']['entries'],1)
  self.assertEqual(v['untriggered_bodies']['entries'],1)
  self.assertEqual(r['used'],5)
 def test_full_merge_preserves_distinct_metadata_and_order(self):
  from advanced import build_merge
  before=cards();before[0]['description']='Creator notes';before[0]['useForCharacterCreation']=False
  incoming=[{'keys':'mountain','value':'The summit is sacred.','title':'Summit','type':'location','description':'Choose a trail.','useForCharacterCreation':True}]
  snapshot=copy.deepcopy((before,incoming))
  p=plan_merge(before,incoming)
  result=build_merge(before,incoming,p['source_sha256'],p['cards_sha256'],True,True)
  self.assertEqual(result,before+incoming);self.assertEqual((before,incoming),snapshot)
 def test_positional_comparison_does_not_mutate_sources(self):
  before=cards();after=list(reversed(copy.deepcopy(before)));snapshot=copy.deepcopy((before,after))
  compare_activation(before,after,['Archive'],100,[10,10],[10,10])
  self.assertEqual((before,after),snapshot)
