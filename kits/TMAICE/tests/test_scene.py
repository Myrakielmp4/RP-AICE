import unittest, copy, json, subprocess, sys, tempfile
from pathlib import Path
from native import create
from scene import plan_import, audit_scene, evaluate_pins, test_pins, compare_pins, context_budget, compare_observed, audit_import_observation, build_card_book
ROOT=Path(__file__).resolve().parents[1]

def card():
 return create(dict(name='Ada',description='Archivist',first_mes='Ada: The bell rings.',alternate_greetings=['Ada: The door opens.'],system_prompt='Do not control the player.',creator_notes='private note'))
def request():
 return dict(card=card(),cast=['Ada','Bryn'],player={'mode':'new','name':'Sam'},import_alternates=True,shared=True,import_book=True,retain_metadata=True)
def scene():
 return {'characters':[{'id':'ada','name':'Ada','player':False},{'id':'sam','name':'Sam','player':True}], 'perspectives':True,'entries':[{'id':'secret','text':'Hidden map','known_by':['ada'],'tokens':20},{'id':'weather','text':'It rains','known_by':None,'tokens':15}], 'pins':[{'entry':'secret','mode':'game','groups':[{'operator':'AND','conditions':[{'path':'quest/stage','op':'>=','value':2},{'path':'flags/open','op':'is_true'}]}]},{'entry':'weather','mode':'manual','active':True}], 'tracked_states':[{'id':'location','owner':'ada','method':'conversation','tokens':10,'value':'port'}]}
class SceneTests(unittest.TestCase):
 def test_import_episodes(self):
  p=plan_import(request());self.assertEqual([x['intro'] for x in p['episodes']],['Ada: The bell rings.','Ada: The door opens.']);self.assertEqual(p['private_review']['creator_notes'],'private note');self.assertFalse(p['native_verified']);self.assertFalse(any(p['ai_generation'].values()))
 def test_cast_case_collision(self):
  r=request();r['cast']=['Ada','ada'];self.assertRaises(ValueError,plan_import,r)
 def test_player_collision(self):
  r=request();r['player']['name']='ADA';self.assertRaises(ValueError,plan_import,r)
 def test_selected_player(self):
  r=request();r['player']={'mode':'detected','name':'Bryn'};self.assertEqual(plan_import(r)['player']['name'],'Bryn');r['player']['name']='Unknown';self.assertRaises(ValueError,plan_import,r)
 def test_existing_player(self):
  r=request();r['player']={'mode':'existing','name':'Sam','scene':'previous'};self.assertEqual(plan_import(r)['player']['scene'],'previous')
 def test_book_manual(self):
  r=request();r['card']['data']['character_book']={'extensions':{},'entries':[{'keys':['map'],'content':'Map lore','enabled':False,'insertion_order':100,'extensions':{}}]};p=plan_import(r);self.assertEqual(p['world_entries'][0]['text'],'Map lore');self.assertFalse(p['world_entries'][0]['metadata']['enabled']);self.assertFalse(p['world_entries'][0]['pin']);self.assertIn('activation',p['warnings'][0].lower())
 def test_book_not_imported_preserved(self):
  r=request();r['card']['data']['character_book']={'extensions':{},'entries':[{'keys':['map'],'content':'Map lore','enabled':True,'insertion_order':100,'extensions':{}}]};r['import_book']=False;p=plan_import(r);self.assertEqual(p['world_entries'],[]);self.assertIn('character_book',p['private_review'])
 def test_audience(self):
  s=scene();state={'quest':{'stage':2},'flags':{'open':True}};self.assertEqual(evaluate_pins(s,state,'ada')['visible_active'],['secret','weather']);self.assertEqual(evaluate_pins(s,state,'sam')['visible_active'],['weather'])
 def test_standard_mode_warns(self):
  s=scene();s['perspectives']=False;self.assertIn('restricted_without_perspectives',[x['code'] for x in audit_scene(s)['findings']]);self.assertEqual(evaluate_pins(s,{},'sam')['audience_status'],'unverified')
 def test_game_group_or(self):
  s=scene();s['pins'][0]['groups'].append({'operator':'OR','conditions':[{'path':'override','op':'is_true'},{'path':'boss','op':'is_true'}]});self.assertIn('secret',evaluate_pins(s,{'boss':True},'ada')['visible_active'])
 def test_missing_and_bool_numeric(self):
  s=scene();self.assertNotIn('secret',evaluate_pins(s,{'quest':{'stage':True},'flags':{'open':True}},'ada')['visible_active']);self.assertNotIn('secret',evaluate_pins(s,{},'ada')['visible_active'])
 def test_invalid_ref(self):
  s=scene();s['pins'][0]['entry']='missing';self.assertRaises(ValueError,audit_scene,s)
 def test_invalid_condition(self):
  s=scene();s['pins'][0]['groups'][0]['conditions'][0]['op']='eval';self.assertRaises(ValueError,audit_scene,s)
 def test_prompt_unknown(self):
  s=scene();s['pins'][0]={'entry':'secret','mode':'prompt','question':'Is the map found?'};self.assertEqual(evaluate_pins(s,{},'ada')['unknown'],['secret']);self.assertIn('secret',evaluate_pins(s,{},'ada',{'secret':True})['visible_active'])
 def test_regression(self):
  cases=[{'state':{},'audience':'ada','expected':['weather']},{'state':{'quest':{'stage':2},'flags':{'open':True}},'audience':'ada','expected':['secret','weather']}];self.assertTrue(test_pins(scene(),cases)['passed']);cases[1]['expected']=[];self.assertFalse(test_pins(scene(),cases)['passed'])
 def test_compare_content(self):
  a=scene();b=copy.deepcopy(a);b['entries'][1]['text']='The sun shines';r=compare_pins(a,b,[{'state':{},'audience':'ada'}]);self.assertEqual(r['changed_entries'],['weather']);self.assertEqual(r['changed_cases'],[])
 def test_budget(self):
  s=scene();r=context_budget(s,dict(state={},audience='ada',capacity=100,fixed=30,response=20,reserve=5,task='dialogue'));self.assertEqual(r['remaining'],20);r=context_budget(s,dict(state={},audience='ada',capacity=40,fixed=30,response=20,reserve=5,task='dialogue'));self.assertLess(r['remaining'],0)
 def test_observed(self):
  r=compare_observed(scene(),{'state':{},'audience':'ada','observed':['secret']});self.assertEqual(r['unexpected_observed'],['secret']);self.assertEqual(r['missing_observed'],['weather']);self.assertFalse(r['native_verified'])
 def test_duplicate_id(self):
  s=scene();s['entries'].append(copy.deepcopy(s['entries'][0]));self.assertRaises(ValueError,audit_scene,s)
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'input.json';o=Path(t)/'output.json';p.write_text(json.dumps(request()));cmd=[sys.executable,str(ROOT/'tool.py'),'plan-import',str(p),'--output',str(o)];self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text())['episodes'][1]['intro'],'Ada: The door opens.')

 def test_unknown_budget_bound(self):
  s=scene();s['pins'][0]={'entry':'secret','mode':'prompt','question':'Is the map found?'};r=context_budget(s,dict(state={},audience='ada',capacity=100,fixed=30,response=20,reserve=5,task='dialogue'));self.assertEqual(r['remaining'],20);self.assertEqual(r['remaining_if_unknown_active'],0)
 def test_nonperspective_budget_not_certified(self):
  s=scene();s['perspectives']=False;r=context_budget(s,dict(state={'quest':{'stage':2},'flags':{'open':True}},audience='sam',capacity=100,fixed=30,response=20,reserve=5,task='dialogue'));self.assertEqual(r['remaining'],30);self.assertEqual(r['remaining_if_unknown_active'],10);self.assertEqual(r['audience_status'],'unverified')
 def test_import_observation(self):
  r=request();o={'cast':['Ada','Bryn','Sam'],'player':'Sam','episodes':['Ada: The bell rings.','Ada: The door opens.'],'world_texts':[]};self.assertTrue(audit_import_observation(r,o)['matches']);o['episodes'].reverse();self.assertFalse(audit_import_observation(r,o)['matches'])
 def test_import_observation_extra(self):
  r=request();o={'cast':['Ada','Bryn','Sam','Unknown'],'player':'Sam','episodes':['Ada: The bell rings.','Ada: The door opens.'],'world_texts':['extra']};a=audit_import_observation(r,o);self.assertFalse(a['matches']);self.assertIn('cast',a['differences']);self.assertIn('world_texts',a['differences'])

 def test_build_card_book(self):
  c=card();book={'extensions':{},'entries':[{'keys':['map'],'content':'Map lore','enabled':True,'insertion_order':100,'extensions':{}}]};b=build_card_book(c['data'],book);self.assertEqual(b['data']['character_book'],book);self.assertNotIn('character_book',c['data']);r=request();r['card']=b;self.assertEqual(plan_import(r)['world_entries'][0]['text'],'Map lore')
 def test_bad_card_book(self):
  c=card();self.assertRaises(ValueError,build_card_book,c['data'],{'entries':[]});r=request();r['card']['data']['character_book']=None;self.assertRaises(ValueError,plan_import,r)


class SceneContextReview(unittest.TestCase):
 def test_player_and_cast_revision_without_activation_cases(self):
  a=scene();b=copy.deepcopy(a);b['characters'][0]['player']=True;b['characters'][1]['player']=False;b['characters'][0]['name']='Ada North'
  r=compare_pins(a,b,[])
  self.assertEqual(r['changed_characters'],['ada','sam']);self.assertTrue(r['player_changed']);self.assertFalse(r['perspectives_changed'])
 def test_scene_source_order_and_perspectives(self):
  a=scene();b=copy.deepcopy(a);b['entries'].reverse();b['pins'].reverse();b['perspectives']=False
  r=compare_pins(a,b,[]);self.assertEqual(r['changed_entries'],[]);self.assertEqual(r['changed_pins'],[])
  self.assertEqual(r['source_order_changed'],['entries','pins']);self.assertTrue(r['perspectives_changed'])
 def test_unpinned_entries_not_lost_in_comparison(self):
  a=scene();a['entries'].append({'id':'harbor','text':'The port closes at dusk.','known_by':None,'tokens':9});b=copy.deepcopy(a);b['entries'][-1]={'id':'hill','text':'The summit is sacred.','known_by':None,'tokens':8}
  r=compare_pins(a,b,[{'state':{},'audience':'ada'}])
  self.assertEqual(r['changed_cases'],[]);self.assertEqual(r['source_changes']['entries']['added'],['hill']);self.assertEqual(r['source_changes']['entries']['removed'],['harbor'])
 def test_exact_and_normalized_with_distinct_audiences(self):
  s=scene();s['entries']=[{'id':i,'text':v,'known_by':aud,'tokens':3} for i,v,aud in [('a','US',['ada']),('b','us',['sam']),('c','US',None)]]
  s['pins']=[];findings=audit_scene(s)['findings']
  self.assertEqual([x['entries'] for x in findings if x['code']=='duplicate_context'],[['a','c']])
  self.assertEqual([x['entries'] for x in findings if x['code']=='normalized_context_match'],[['a','b','c']])
  self.assertTrue(any(x['code']=='duplicate_context' and x['different_audiences'] for x in findings))
 def test_audit_volume_separates_pinned_and_retrievable_sources(self):
  s=scene();s['entries'].append({'id':'port','text':'é','known_by':None,'tokens':0});v=audit_scene(s)['context_inventory']
  self.assertEqual(v['entries']['stored']['entries'],3);self.assertEqual(v['entries']['unpinned']['body_utf8_bytes'],2)
  self.assertEqual(v['entries']['unpinned']['unmeasured_tokens'],['port']);self.assertEqual(v['entries']['pinned']['declared_tokens'],35)
  self.assertEqual(v['tracked_states']['by_method']['conversation']['entries'],1)
 def test_unknown_zero_cost_does_not_certify_fit(self):
  s=scene();s['entries'][1]['tokens']=0;s['tracked_states'][0]['tokens']=0
  r=context_budget(s,dict(state={},audience='ada',capacity=100,fixed=30,response=20,reserve=5,task='dialogue'))
  self.assertEqual(r['unmeasured_active_pins'],['weather']);self.assertEqual(r['unmeasured_attached_states'],['location'])
  self.assertFalse(r['mandatory_costs_complete']);self.assertIsNone(r['mandatory_fit']);self.assertFalse(r['native_verified'])
 def test_optional_retrieval_and_uncertain_pins_separate(self):
  s=scene();s['entries'].append({'id':'port','text':'Dock','known_by':None,'tokens':7})
  s['pins'][0]={'entry':'secret','mode':'prompt','question':'Is the map found?'}
  s['tracked_states'].append({'id':'clock','owner':None,'method':'passive','tokens':4,'value':'Dusk'})
  r=context_budget(s,dict(state={},audience='ada',capacity=100,fixed=30,response=20,reserve=5,task='dialogue'))
  self.assertEqual(r['unbudgeted_context_entries'],['port']);self.assertEqual(r['uncertain_pin_tokens'],20)
  self.assertEqual(r['unbudgeted_tracked_states'],['clock']);self.assertEqual(r['remaining_if_unknown_active'],0)
  self.assertFalse(r['complete_prompt_budget']);self.assertTrue(r['mandatory_costs_complete']);self.assertTrue(r['mandatory_fit'])
 def test_complete_source_nonmutation(self):
  a=scene();b=copy.deepcopy(a);snapshot=copy.deepcopy((a,b));compare_pins(a,b,[{'state':{},'audience':'ada'}]);self.assertEqual((a,b),snapshot)
