import unittest, copy
from native import new_draft
from advanced import simulate, audit_lore, compare_lore, plan_bundle, validate_variables, check_transition, widget_plan, dice_plan, dice_select, shortcut_plan

def book(n=1):return new_draft('caveduck','lorebook',{'title':'Archive','entries':[{'name':str(i),'keywords':['port'],'content':'Fact '+str(i)} for i in range(n)],'activation_plan':'Review'})
def char():return new_draft('caveduck','character',{'title':'Ada','description':'Archivist','openings':['The bell rings.','The door opens.'],'secret':'Private canon','publication':'Public synopsis','variable_plan':'Trust rules'})
def var():return {'name':'Trust','min':0,'max':10,'increase':'Help','decrease':'Betray','bands':[{'min':0,'max':4,'content':'Wary'},{'min':5,'max':10,'content':'Friendly'}]}
def dice():return {'name':'Weather','type':'2D6','trigger':{'mode':'interval','every':3},'outcomes':[{'min':2,'max':6,'content':'Rain'},{'min':7,'max':12,'content':'Clear'}]}
class Deep(unittest.TestCase):
 def test_limit(self):self.assertEqual(len(book(150)['sections']['entries']),150);self.assertRaises(ValueError,book,151)
 def test_content_limit(self):
  b=book();b['sections']['entries'][0]['content']='x'*401;self.assertRaises(ValueError,audit_lore,b)
 def test_keyword_limit(self):
  b=book();b['sections']['entries'][0]['keywords']=['x'*51];self.assertRaises(ValueError,audit_lore,b)
 def test_order_and_cap(self):
  r=simulate(book(12),'port','');self.assertEqual(r['selected'],list(map(str,range(10))));self.assertEqual(r['excluded'],['10','11'])
 def test_previous_and_current(self):self.assertEqual(simulate(book(),'','PORT')['selected'],['0']);self.assertEqual(simulate(book(),'','unrelated')['selected'],[])
 def test_widget_context(self):self.assertEqual(simulate(book(),'','','port')['selected'],['0'])
 def test_lore_change(self):
  a=book(11);b=copy.deepcopy(a);b['sections']['entries'].reverse();self.assertTrue(compare_lore(a,b,[{'previous':'port','current':''}])['changed'])
 def test_collision(self):self.assertTrue(any(x['code']=='shared-key' for x in audit_lore(book(2))['findings']))
 def test_variable_limits(self):self.assertRaises(ValueError,validate_variables,[var()]*4)
 def test_variable_gap(self):
  v=var();v['bands'][1]['min']=6;self.assertRaises(ValueError,validate_variables,[v])
 def test_variable_overlap(self):
  v=var();v['bands'][1]['min']=4;self.assertRaises(ValueError,validate_variables,[v])
 def test_transition(self):
  r=check_transition([var()],{'Trust':4},{'Trust':5});self.assertEqual(r['changes'][0]['after_band'],'Friendly');self.assertRaises(ValueError,check_transition,[var()],{'Trust':4},{'Trust':11})
 def test_widget(self):
  r=widget_plan({'states':[{'name':'Trust','instruction':'Integer 0–10'}]});self.assertIn('{{Trust}}',r['html']);self.assertIn('&lt;x&gt;',widget_plan({'states':[{'name':'Trust','instruction':'Integer','label':'<x>'}]})['html'])
 def test_widget_invalid(self):self.assertRaises(ValueError,widget_plan,{'states':[{'name':'TRUST','instruction':'Integer'}]})
 def test_dice_distribution(self):
  r=dice_plan(dice());self.assertEqual(r['total_combinations'],36);self.assertEqual(r['outcomes'][0]['combinations'],15)
 def test_dice_gap(self):
  d=dice();d['outcomes'][0]['max']=5;self.assertRaises(ValueError,dice_plan,d)
 def test_dice_priority(self):
  ds=[dict(dice(),name=str(i)) for i in range(4)];self.assertEqual(dice_select(ds,3,[],True)['selected'],['0','1','2']);self.assertEqual(dice_select(ds,3,[],False)['selected'],['0'])
 def test_shortcut(self):self.assertRaises(ValueError,shortcut_plan,[{'name':'/bad','content':'Test'}]);self.assertEqual(shortcut_plan([{'name':'Recap','content':'Recap only'}])[0]['name'],'Recap')
 def test_bundle_private(self):
  r=plan_bundle({'character':char(),'variables':[var()],'episodes':[{'initial':{'Trust':0}},{'initial':{'Trust':5}}]});self.assertEqual(r['episodes'][1]['initial']['Trust'],5);self.assertNotIn('Private canon',str(r['public']));self.assertEqual(r['episodes'][0]['secret'],'Private canon')
 def test_bundle_wrong_initial(self):self.assertRaises(ValueError,plan_bundle,{'character':char(),'variables':[var()],'episodes':[{'initial':{'Trust':99}},{'initial':{'Trust':5}}]})
 def test_bundle_player_block(self):
  r=plan_bundle({'character':char(),'episodes':[{'blocks':[{'role':'player','text':'I decide.'},{'role':'character','text':'Hello'}]},{}]});self.assertTrue(any(x['code']=='player-block' for x in r['findings']));self.assertFalse(r['ready'])
 def test_bundle_unreviewed(self):self.assertFalse(plan_bundle({'character':char()})['ready'])
 def test_cli_and_failed_cases(self):
  import subprocess,sys,tempfile,json
  from pathlib import Path
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'request.json';o=Path(t)/'out.json';p.write_text(json.dumps({'book':book(),'cases':[{'previous':'','current':'nothing','expected':['0']}]}));r=subprocess.run([sys.executable,'tool.py','test-lore',str(p),'--output',str(o)],capture_output=True);self.assertEqual(r.returncode,1);self.assertFalse(o.exists())
   p.write_text(json.dumps({'book':book(),'previous':'port','current':''}));r=subprocess.run([sys.executable,'tool.py','simulate',str(p),'--output',str(o)],capture_output=True);self.assertEqual(r.returncode,0);self.assertEqual(json.loads(o.read_text())['selected'],['0']);self.assertNotEqual(subprocess.run([sys.executable,'tool.py','simulate',str(p),'--output',str(o)],capture_output=True).returncode,0)
 def test_private_marker_type(self):self.assertRaises(ValueError,plan_bundle,{'character':char(),'private_markers':'abc'})
 def test_prompt_watch(self):
  from advanced import compare_observed
  r=compare_observed(book(),'port','',[]);self.assertEqual(r['missing'],['0']);self.assertFalse(r['native_verified'])
 def test_context_budget(self):
  from advanced import context_budget
  r=context_budget(4096,{'definition':1000,'secret':300,'world':200},512,300,200,100);self.assertEqual(r['history_remaining'],1684)
 def test_audit_character(self):
  from advanced import audit_character
  d=char();d['sections']['publication']='Private canon';self.assertTrue(any(x['code']=='private-overlap' for x in audit_character(d)['findings']))

class BundleDeliveryTests(unittest.TestCase):
 def test_blank_name_falls_back_to_title(self):
  c=char();c['sections']['character_name']='   ';r=plan_bundle({'character':c});self.assertEqual(r['character_fields']['name'],'Ada');self.assertEqual(r['source']['character']['sections']['character_name'],'   ')
 def test_blank_name_fallback_still_checks_limit(self):
  c=char();c['sections']['title']='a'*51;c['sections']['character_name']=' '
  with self.assertRaisesRegex(ValueError,'name'):plan_bundle({'character':c})
 def test_tag_limit(self):
  c=char();c['sections']['tags']=[str(i) for i in range(11)]
  with self.assertRaisesRegex(ValueError,'10'):plan_bundle({'character':c})
 def test_ten_tags_preserved(self):
  c=char();c['sections']['tags']=[str(i) for i in range(10)];self.assertEqual(plan_bundle({'character':c})['public']['tags'],c['sections']['tags'])
 def test_private_character_name(self):
  c=char();c['sections']['character_name']='Private canon';r=plan_bundle({'character':c,'variables':[var()],'episodes':[{'initial':{'Trust':0}},{'initial':{'Trust':5}}],'reviewed':True});self.assertFalse(r['ready']);self.assertIn('/character_fields/name',{f['path'] for f in r['findings'] if f['code']=='private-overlap'})
 def test_unmapped_examples_block_ready_and_preserve(self):
  c=char();c['sections']['examples']=['Ada: Welcome to the archive.'];r=plan_bundle({'character':c,'variables':[var()],'episodes':[{'initial':{'Trust':0}},{'initial':{'Trust':5}}],'reviewed':True});self.assertFalse(r['ready']);self.assertIn('unmapped-examples',{f['code'] for f in r['findings']});self.assertEqual(r['source']['character']['sections']['examples'],c['sections']['examples'])
 def test_explicit_example_modes_complete_transfer(self):
  c=char();c['sections']['examples']=['Ada: Welcome.','Ada: Please leave the ledger.'];r=plan_bundle({'character':c,'variables':[var()],'episodes':[{'initial':{'Trust':0}},{'initial':{'Trust':5}}],'example_modes':['always','contextual'],'reviewed':True});self.assertTrue(r['ready']);self.assertEqual(r['example_dialogues'],[{'text':c['sections']['examples'][0],'mode':'always'},{'text':c['sections']['examples'][1],'mode':'contextual'}])
 def test_example_modes_cannot_drop_or_invent_dialogue(self):
  c=char();c['sections']['examples']=['Ada: Welcome.'];
  for modes in ([],['always','always'],['unknown'], 'always'):
   with self.assertRaises(ValueError):plan_bundle({'character':c,'example_modes':modes})
