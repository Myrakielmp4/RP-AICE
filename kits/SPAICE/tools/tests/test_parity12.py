import unittest
from copy import deepcopy
from SPAICE_CORE.simulation import simulate
from SPAICE_CORE.luau_review import review_luau
from SPAICE_CORE.mechanics import compose, catalog
from SPAICE_CORE.editor_plan import audit_editor_plan
from SPAICE_CORE.library import templates, read_template, compare_findings

class Mechanics(unittest.TestCase):
 def test_all_profiles_valid(self):
  for module in catalog():
   r=compose({'modules':[module['id']]})
   self.assertTrue(audit_editor_plan(r['plan'])['ready'],module)
 def test_composition_budget(self):
  r=compose({'modules':['continuity','social','narrative','simulation']})
  self.assertTrue(r['ready'],r);self.assertLessEqual(len(r['plan']['variables']),15)
  self.assertFalse(r['native_verified'])
 def test_duplicate_rejected(self):
  with self.assertRaises(ValueError):compose({'modules':['social','social']})
 def test_unknown_rejected(self):
  with self.assertRaises(ValueError):compose({'modules':['unknown']})
 def test_gates_have_lore(self):
  r=compose({'modules':['simulation']});self.assertEqual(len(r['lorebook_drafts']),1)
  self.assertEqual([c['title'] for c in r['plan']['lorebooks'][0]['chapters']],[c['title'] for c in r['lorebook_drafts'][0]['content']])
 def test_no_automatic_time(self):
  p=compose({'modules':['simulation']})['plan'];r=simulate({'plan':p,'turns':[{'user':'ordinary prose'}]});self.assertEqual(r['state']['story_day'],1)

class Simulation(unittest.TestCase):
 def plan(self):
  return {'schema':'spaice.editor-plan/v1','variables':[{'id':'n','type':'number','default':9,'min':0,'max':10,'integer':True},{'id':'flag','type':'boolean','default':False}], 'rules':{'before':[{'id':'inc','kind':'logic','condition':{'op':'always'},'actions':[{'op':'increase','variable':'n','value':3}]},{'id':'mark','kind':'logic','condition':{'op':'eq','variable':'n','value':10},'actions':[{'op':'set','variable':'flag','value':True}]}],'after':[]},'lorebooks':[]}
 def test_bounds_and_sequential(self):
  r=simulate({'plan':self.plan(),'turns':[{}]});self.assertEqual(r['state'],{'n':10,'flag':True});self.assertFalse(r['native_verified'])
 def test_does_not_execute_script(self):
  p=self.plan();p['rules']['before'].append({'id':'script','kind':'script','condition':{'op':'always'},'code':'return {n=0}','writes':['n']});r=simulate({'plan':p,'turns':[{}]});self.assertFalse(r['complete']);self.assertEqual(r['state']['n'],10)
 def test_fallback_not_assumed(self):
  p=self.plan();p['rules']['after']=[{'id':'llm','kind':'llm','condition':{'op':'always'},'prompt':'review','may_update':['flag'],'fallback':{'condition':{'op':'always'},'actions':[{'op':'toggle','variable':'flag'}]}}];r=simulate({'plan':p,'turns':[{}]});self.assertTrue(r['state']['flag']);self.assertFalse(r['complete']);r=simulate({'plan':p,'turns':[{}],'llm_mode':'fallback'});self.assertFalse(r['state']['flag'])
 def test_regex_skipped(self):
  p=self.plan();p['rules']['before'][0]['condition']={'op':'message','source':'user','comparison':'regex','value':'.'};r=simulate({'plan':p,'turns':[{'user':'x'}]});self.assertEqual(r['state']['n'],9);self.assertFalse(r['complete'])
 def test_phase_message(self):
  p=self.plan();p['rules']['before'][0]['condition']={'op':'message','source':'generated','comparison':'contains','value':'x'}
  audit=audit_editor_plan(p);self.assertFalse(audit['ready']);self.assertIn('PHASE_INPUT',{f['code'] for f in audit['findings']})
  with self.assertRaisesRegex(ValueError,'Invalid editor plan'):simulate({'plan':p,'turns':[{'generated':'x'}]})
 def test_generated_after_is_modeled(self):
  p=self.plan();rule=p['rules']['before'].pop(0);rule['condition']={'op':'message','source':'generated','comparison':'contains','value':'x'};p['rules']['after'].append(rule)
  r=simulate({'plan':p,'turns':[{'generated':'x'}]});self.assertTrue(r['complete']);self.assertEqual(r['state'],{'n':10,'flag':False});self.assertEqual(r['trace'][0]['rules'][-1]['status'],'applied')
 def test_previous_companion_before_is_modeled(self):
  p=self.plan();p['rules']['before'][0]['condition']={'op':'message','source':'previous_companion','comparison':'contains','value':'x'}
  r=simulate({'plan':p,'turns':[{'previous_companion':'x','generated':'other'}]});self.assertTrue(r['complete']);self.assertEqual(r['state'],{'n':10,'flag':True})
 def test_nested_phase_rejection_not_short_circuited(self):
  p=self.plan();p['rules']['before'][0]['condition']={'op':'any','conditions':[{'op':'always'},{'op':'message','source':'generated','comparison':'contains','value':'x'}]}
  with self.assertRaisesRegex(ValueError,'Invalid editor plan'):simulate({'plan':p,'turns':[{'generated':'x'}]})
 def test_seeded(self):
  p=self.plan();p['rules']['before'][0]['condition']={'op':'chance','percent':50};q={'plan':p,'turns':[{}]*10,'seed':9};self.assertEqual(simulate(q),simulate(q))
 def test_invalid_overrides(self):
  with self.assertRaises(ValueError):simulate({'plan':self.plan(),'state':{'n':False},'turns':[{}]})

class Luau(unittest.TestCase):
 def test_unknown_state_and_phase(self):
  r=review_luau({'code':'return {x = state.missing, y = generated_message}', 'variables':['x','y'],'phase':'before','kind':'script'});self.assertIn('UNKNOWN_STATE',{f['code'] for f in r['findings']});self.assertIn('PHASE_INPUT',{f['code'] for f in r['findings']})
 def test_comments_strings_ignored(self):
  r=review_luau({'code':'-- state.unknown\nlocal x = "generated_message state.wrong"\n--[=[ state.zz ]=]\nreturn {}','variables':[],'phase':'before'});self.assertFalse(r['findings'])
 def test_expression_param(self):
  r=review_luau({'code':'return state.hp + param.hp','variables':['hp'],'kind':'expression'});self.assertIn('CONTEXT_OBJECT',{f['code'] for f in r['findings']})
 def test_unclosed(self):
  r=review_luau({'code':'return { x = "abc','variables':['x']});self.assertIn('UNCLOSED',{f['code'] for f in r['findings']})
 def test_no_execution(self):
  r=review_luau({'code':'while true do end','variables':[]});self.assertFalse(r['native_verified']);self.assertIn('UNBOUNDED_LOOP',{f['code'] for f in r['findings']})

class Library(unittest.TestCase):
 def test_catalog_resolves(self):
  for x in templates():self.assertTrue(read_template(x['id'])['content'])
 def test_no_traversal(self):
  with self.assertRaises(ValueError):read_template('../README.md')
 def test_debt_multiplicity(self):
  f={'file':'a','rule':'X','severity':'blocking','location':'a','message':'x'};r=compare_findings({'before':[f,f],'after':[f]});self.assertEqual(len(r['resolved']),1);self.assertEqual(len(r['new']),0)

class Integration(unittest.TestCase):
 def test_overbudget_refused(self):
  r=compose({'modules':[x['id'] for x in catalog()]});self.assertFalse(r['ready']);self.assertIsNone(r['playbook_request'])
 def test_native_candidates_reviewed_only(self):
  from SPAICE_CORE.builder import build
  r=compose({})
  for req in [r['playbook_request'],*r['lorebook_requests']]:
   self.assertFalse(build(req)['ready']);q=deepcopy(req);q['reviewed']=True;b=build(q);self.assertTrue(b['ready'],b['errors']);self.assertEqual(b['payload']['id'],b['payload']['image_id'])
 def test_derived_gate(self):
  from SPAICE_CORE.editor_plan import preview_gates
  p=compose({'modules':['scale']})['plan'];self.assertFalse(preview_gates(p,{})['availability']['ure/scale_known']);self.assertTrue(preview_gates(p,{'actor_height_cm':180,'object_height_cm':30})['availability']['ure/scale_known'])
 def test_narrative_polarity(self):
  from SPAICE_CORE.editor_plan import preview_gates
  p=compose({'modules':['narrative']})['plan'];g=preview_gates(p,{'event_mode':'quiet'})['availability'];self.assertTrue(g['ure/narrative_quiet']);self.assertFalse(g['ure/narrative_ambient']);self.assertFalse(g['ure/narrative_event'])
 def test_unsupported_action_atomic(self):
  p=Simulation().plan();p['rules']['before'][0]['actions'].append({'op':'expression','variable':'n','code':'return 0'});r=simulate({'plan':p,'turns':[{}]});self.assertEqual(r['state']['n'],9);self.assertFalse(r['complete'])
 def test_catalog_preserves_ids(self):
  self.assertIn('companions/single.draft.json',{x['id'] for x in templates()})

class RecipeTests(unittest.TestCase):
 def test_thresholds_disjoint_and_reset(self):
  from SPAICE_CORE.recipes import recipe
  p=recipe('reputation')['plan']
  for n,expected in [(0,'low'),(40,'low'),(41,'elevated'),(80,'elevated'),(81,'critical'),(100,'critical')]:
   r=simulate({'plan':p,'state':{'notoriety':n,'threat':'critical'},'turns':[{}]});self.assertTrue(r['complete']);self.assertEqual(r['state']['threat'],expected)
 def test_stage_boundaries(self):
  from SPAICE_CORE.recipes import recipe
  from SPAICE_CORE.editor_plan import preview_gates
  p=recipe('progression')['plan']
  for n,stage in [(0,'intro'),(1,'intro'),(2,'middle'),(4,'middle'),(5,'end'),(10,'end')]:
   r=simulate({'plan':p,'state':{'progress':n},'turns':[{}]});g=r['trace'][0]['before_availability'];self.assertEqual([k for k,v in g.items() if v and k!='route/core'],['route/'+stage])
 def test_recipes_valid(self):
  from SPAICE_CORE.recipes import recipe, recipe_catalog
  for x in recipe_catalog():
   r=recipe(x);self.assertTrue(audit_editor_plan(r['plan'])['ready']);self.assertEqual(len(r['lorebook_draft']['content']),len(r['plan']['lorebooks'][0]['chapters']))
 def test_native_code_review_locations(self):
  from SPAICE_CORE.luau_review import review_playbook
  from SPAICE_CORE.ure import make_ure
  p=make_ure({})['playbook_request']['draft'];p['definition']['rules']['phase_1'][0]['actions'][0]['code']='return {x = state.not_declared}'
  r=review_playbook(p);self.assertEqual(len(r['snippets']),1);self.assertIn('UNKNOWN_STATE',{f['code'] for f in r['snippets'][0]['findings']});self.assertIn('phase_1',r['snippets'][0]['path'])
