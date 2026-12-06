import copy, unittest
from native import new_draft
from scenario import structure, audit, preview, budget, compare, test_cases

def req():
    return {'draft':new_draft('dreamgen','scenario',{'title':'Archive','mode':'roleplay','premise':'Find the map at {{hall}}.','cast':['Ada: archivist'], 'locations':['Hall: archive'], 'openings':['Ada waits.','A door opens.'],'examples':['Ada: Welcome.']},{'creator_notes':'private memo'}),
            'labels':{'cast':[{'label':'ada','name':'Ada'}],'locations':[{'label':'hall','name':'Hall'}],'objects':[]},'player_label':'user','behavior':'take-turns','narrative_enabled':True,
            'openings':[{'id':'one','description':'Start A','kind':'character','speaker':'ada','visibility':'normal','sticky':False},{'id':'two','description':'Start B','kind':'narrative','speaker':None,'visibility':'normal','sticky':False}],
            'examples':[{'id':'voice','description':'Demonstrate voice','kind':'character','speaker':'ada','visibility':'normal','sticky':False}]}

class ScenarioTests(unittest.TestCase):
 def test_exact_source(self):
  q=req();s=structure(q);self.assertEqual(s['openings'][0]['interactions'][0]['text'],q['draft']['sections']['openings'][0]);self.assertEqual(s['review_only'],q['draft']['review_only']);self.assertFalse(s['native_verified']);self.assertEqual(s['elements'][0]['text'],q['draft']['sections']['cast'][0])
 def test_missing_mapping(self):
  q=req();q['openings'].pop();self.assertRaises(ValueError,structure,q)
 def test_duplicate_label(self):
  q=req();q['labels']['locations'][0]['label']='ada';self.assertRaises(ValueError,structure,q)
 def test_unknown_speaker(self):
  q=req();q['openings'][0]['speaker']='hall';self.assertRaises(ValueError,structure,q)
 def test_strict_player(self):
  q=req();q['openings'][0]['speaker']='user';self.assertRaises(ValueError,structure,q)
 def test_spectate_allows_player(self):
  q=req();q['behavior']='spectate';q['openings'][0]['speaker']='user';self.assertEqual(structure(q)['openings'][0]['interactions'][0]['speaker'],'user')
 def test_visibility(self):
  s=structure(req());i=s['openings'][0]['interactions'][0];i['visibility']='hidden';p=preview(s,'one');self.assertEqual(p['player'],[]);self.assertEqual(p['model'][0]['text'],'Ada waits.');self.assertEqual(len(p['model']),1);self.assertNotIn('private memo',str(p))
 def test_excluded(self):
  s=structure(req());s['openings'][0]['interactions'][0]['visibility']='excluded';p=preview(s,'one');self.assertEqual(p['model'],[]);self.assertEqual(len(p['player']),1)
 def test_no_excluded_sticky(self):
  q=req();q['openings'][0].update(visibility='excluded',sticky=True);self.assertRaises(ValueError,structure,q)
 def test_example_not_event(self):
  s=structure(req());p=preview(s,'two');self.assertNotIn('Ada: Welcome.',str(p));self.assertNotIn('Ada waits.',str(p))
 def test_unknown_macro(self):
  s=structure(req());s['sections']['premise']='Look at {{lost}}';self.assertTrue(any(f['code']=='unresolved-label' for f in audit(s)['findings']))
 def test_private_marker(self):
  s=structure(req());s['openings'][0]['description']='private memo';self.assertTrue(any(f['code']=='private-marker' for f in audit(s,['private memo'])['findings']))
 def test_duplicates(self):
  s=structure(req());s['examples'][0]['interactions'][0]['text']='Ada waits.';self.assertTrue(any(f['code']=='duplicate-text' for f in audit(s)['findings']))
 def test_context_priorities(self):
  s=structure(req());s['openings'][0]['interactions'][0]['sticky']=True
  r=budget(s,'one',100,20,10,{'fixed':20,'examples':{'voice':30},'opening':{'one:0':15}},[{'id':'old','tokens':20,'visibility':'normal','sticky':False},{'id':'new','tokens':10,'visibility':'normal','sticky':False}]);self.assertEqual(r['selected'],['example:voice','opening:one:0']);self.assertEqual(r['remaining'],5);self.assertEqual(r['omitted'],['history:new','history:old'])
 def test_excluded_zero_cost(self):
  s=structure(req());s['openings'][0]['interactions'][0]['visibility']='excluded';r=budget(s,'one',100,20,10,{'fixed':20,'examples':{'voice':30},'opening':{}},[]);self.assertEqual(r['remaining'],20)
 def test_budget_missing_cost(self):
  self.assertRaises(ValueError,budget,structure(req()),'one',100,20,10,{'fixed':20,'examples':{},'opening':{}},[])
 def test_fixed_over_budget(self):
  s=structure(req());r=budget(s,'one',100,20,10,{'fixed':80,'examples':{'voice':30},'opening':{'one:0':15}},[]);self.assertEqual(r['fixed_overflow'],10);self.assertEqual(r['selected'],[])
 def test_compare_content(self):
  s=structure(req());t=copy.deepcopy(s);t['openings'][0]['interactions'][0]['text']='Ada smiles.';self.assertEqual(compare(s,t)['changed_openings'],['one'])
 def test_compare_order(self):
  s=structure(req());t=copy.deepcopy(s);t['openings'].reverse();self.assertTrue(compare(s,t)['opening_order_changed'])
 def test_cases(self):
  s=structure(req());r=test_cases(s,[{'opening':'one','player_texts':['Ada waits.'],'model_texts':['Ada waits.']},{'opening':'two','player_texts':[],'model_texts':[]}]);self.assertEqual(r['passed'],1);self.assertFalse(r['all_passed'])
 def test_unknown_field(self):
  s=structure(req());s['sections']['unknown']='x';self.assertRaises(ValueError,audit,s)
 def test_multi_interaction(self):
  s=structure(req());s['openings'][0]['interactions'].append({'kind':'instruction','speaker':None,'text':'Wait for the player.','visibility':'hidden','sticky':True});p=preview(s,'one');self.assertEqual(len(p['model']),2);self.assertEqual(len(p['player']),1)

class EditorPlanTests(unittest.TestCase):
 def test_no_review_metadata_or_other_opening(self):
  from scenario import editor_plan
  s=structure(req());r=editor_plan(s);self.assertEqual(len(r['editor']['openings']),2);self.assertNotIn('private memo',str(r));self.assertEqual(r['editor']['openings'][0]['interactions'][0]['text'],'Ada waits.');self.assertEqual(r['editor']['plot'],'Find the map at {{hall}}.');self.assertEqual(r['editor']['characters'][0]['label'],'ada');self.assertFalse(r['native_verified']);self.assertFalse(r['publish_ready'])
 def test_mapping_flags(self):
  from scenario import editor_plan
  s=structure(req());s['openings'][0]['interactions'][0].update(visibility='hidden',sticky=True);i=editor_plan(s)['editor']['openings'][0]['interactions'][0];self.assertTrue(i['hidden']);self.assertFalse(i['excluded']);self.assertTrue(i['sticky'])
 def test_manual_private_instruction(self):
  from scenario import editor_plan
  s=structure(req());s['sections']['instructions']='Explicit guidance';r=editor_plan(s);self.assertEqual(r['manual_review']['instructions'],'Explicit guidance');self.assertNotIn('Explicit guidance',str(r['editor']))
 def test_observed_unknown(self):
  from scenario import compare_observed
  s=structure(req());r=compare_observed(s,'one',{'player_texts':['Ada waits.'],'model_texts':None});self.assertEqual(r['player'],'match');self.assertEqual(r['model'],'unobserved');self.assertFalse(r['native_verified'])
 def test_observed_difference(self):
  from scenario import compare_observed
  s=structure(req());r=compare_observed(s,'one',{'player_texts':['A door opens.'],'model_texts':['Ada waits.']});self.assertEqual(r['player'],'different');self.assertEqual(r['model'],'match')

class SettingOnlyTests(unittest.TestCase):
 def test_setting_only_scenario_preserves_native_setting(self):
  from scenario import editor_plan
  q=req();sec=q['draft']['sections'];del sec['premise'];sec['cast']=[];sec['setting']='An uncharted forest after a storm.';q['labels']['cast']=[];q['openings'][0].update(kind='narrative',speaker=None);q['examples']=[];sec['examples']=[]
  s=structure(q);r=editor_plan(s);self.assertEqual(r['editor']['setting'],sec['setting']);self.assertNotIn('plot',r['editor']);self.assertEqual(r['editor']['characters'],[])
 def test_blank_setting_does_not_replace_core(self):
  with self.assertRaises(ValueError):new_draft('dreamgen','scenario',{'title':'A','mode':'roleplay','setting':'  ','openings':['A door opens.']})


class ContextReviewTests(unittest.TestCase):
 def split_request(self):
  q=req()
  parts=[{'kind':'narrative','speaker':None,'visibility':'normal','sticky':False,'text':'Rain falls.'},{'kind':'character','speaker':'ada','visibility':'normal','sticky':False,'text':'Ada opens the door.'},{'kind':'instruction','speaker':None,'visibility':'hidden','sticky':True,'text':'Wait for the player.'}]
  q['draft']['sections']['openings'][0]='\n'.join(i['text'] for i in parts)
  q['openings'][0]={'id':'one','description':'Start A','interactions':parts}
  return q
 def test_structured_opening_preserves_all_interactions(self):
  q=self.split_request();original=copy.deepcopy(q);s=structure(q)
  from scenario import editor_plan
  self.assertEqual(s['openings'][0]['interactions'],q['openings'][0]['interactions'])
  self.assertEqual(preview(s,'one')['player'],q['openings'][0]['interactions'][:2])
  self.assertEqual(preview(s,'one')['model'],q['openings'][0]['interactions'])
  self.assertEqual(editor_plan(s)['editor']['openings'][0]['interactions'][2]['hidden'],True)
  self.assertEqual(q,original)
 def test_split_rejects_lost_or_reordered_text(self):
  q=self.split_request();q['openings'][0]['interactions'].reverse()
  with self.assertRaisesRegex(ValueError,'source text'):structure(q)
 def test_split_examples_remain_demonstrations(self):
  q=req();parts=[{'kind':'character','speaker':'ada','visibility':'normal','sticky':False,'text':'Ada welcomes the visitor.'},{'kind':'character','speaker':'user','visibility':'normal','sticky':False,'text':'A hypothetical reply.'}]
  q['draft']['sections']['examples'][0]='\n'.join(i['text'] for i in parts)
  q['examples'][0]={'id':'voice','description':'Style demonstration','interactions':parts}
  s=structure(q);self.assertEqual(s['examples'][0]['interactions'],parts);self.assertNotIn('A hypothetical reply.',str(preview(s,'one')))
 def test_split_protected_player_rejected(self):
  q=self.split_request();q['openings'][0]['interactions'][1]['speaker']='user'
  with self.assertRaisesRegex(ValueError,'Protected player'):structure(q)
 def test_scope_and_exact_duplicate_distinction(self):
  s=structure(req());s['openings'][1]['interactions'][0]['text']='Ada waits.';s['examples'][0]['interactions'][0]['text']='ADA WAITS.'
  f=audit(s)['findings'];exact=[x for x in f if x['code']=='duplicate-text']
  self.assertEqual(len(exact),1);self.assertEqual(exact[0]['relationship'],'alternative_openings')
  self.assertTrue(any(x['code']=='normalized-text-match' for x in f))
 def test_opening_inventory_separates_visibility_and_examples(self):
  s=structure(req());s['openings'][0]['interactions']=[{'kind':'narrative','speaker':None,'text':t,'visibility':v,'sticky':False} for t,v in [('é','normal'),('秘密','hidden'),('note','excluded')]]
  v=audit(s)['context_inventory']
  self.assertEqual(v['openings']['one']['model']['body_chars'],3)
  self.assertEqual(v['openings']['one']['player']['body_utf8_bytes'],6)
  self.assertEqual(v['openings']['one']['excluded']['interactions'],1)
  self.assertEqual(v['examples']['voice']['interactions'],1)
  self.assertEqual(v['openings']['two']['model']['interactions'],1)
 def test_compare_visibility_speaker_and_description_changes(self):
  a=structure(req());b=copy.deepcopy(a);b['openings'][0]['description']='Different start';b['openings'][0]['interactions'][0].update(visibility='hidden',sticky=True)
  r=compare(a,b);self.assertEqual(r['opening_changes']['one']['fields'],['description','interactions'])
  self.assertEqual(r['opening_changes']['one']['changed_interactions'],{'0':['sticky','visibility']})
 def test_budget_reports_omitted_sticky_and_examples_separately(self):
  s=structure(req());s['openings'][0]['interactions'][0]['sticky']=True
  r=budget(s,'one',65,20,10,{'fixed':20,'examples':{'voice':30},'opening':{'one:0':20}},[])
  self.assertEqual(r['omitted_examples'],['example:voice']);self.assertEqual(r['omitted_sticky'],['opening:one:0'])
  self.assertFalse(r['complete_prompt_budget']);self.assertEqual(r['remaining'],15)
 def test_split_conservation_legacy_and_alternate(self):
  q=req();s=structure(q);self.assertEqual(s['openings'][1]['interactions'][0]['text'],q['draft']['sections']['openings'][1])
