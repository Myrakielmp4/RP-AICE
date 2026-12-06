import unittest
from copy import deepcopy
from SPAICE_CORE.simulation import simulate
from SPAICE_CORE.dependencies import analyze_plan
from SPAICE_CORE.mechanics import compose


def plan():
    return {'schema':'spaice.editor-plan/v1','variables':[
        {'id':'score','type':'number','default':0,'min':0,'max':10,'integer':True},
        {'id':'flag','type':'boolean','default':False},
        {'id':'unused','type':'text','default':''}],
        'rules':{'before':[{'id':'script','kind':'script','condition':{'op':'always'},'code':'return {score=3}', 'writes':['score']},
        {'id':'check','kind':'logic','condition':{'op':'gte','variable':'score','value':3},'actions':[{'op':'set','variable':'flag','value':True}]}],
        'after':[{'id':'review','kind':'llm','condition':{'op':'always'},'prompt':'Review explicit facts','may_update':['score'],'fallback':{'condition':{'op':'always'},'actions':[]}}]},
        'lorebooks':[{'key':'book','default_enabled':True,'chapters':[{'key':'gate','default_enabled':False,'condition':{'op':'eq','variable':'flag','value':True}}]}]}

class Dependencies(unittest.TestCase):
    def test_state_writers_readers_and_gates(self):
        r=analyze_plan(plan()); v=r['variables'];self.assertEqual(v['score']['writers'],['script','review']);self.assertEqual(v['score']['condition_readers'],['check']);self.assertEqual(v['flag']['chapter_readers'],['book/gate'])
    def test_unused_is_advisory(self):
        r=analyze_plan(plan());self.assertIn('unused',r['unreferenced']);self.assertFalse(r['native_verified'])
    def test_before_to_after_overwrite(self):
        r=analyze_plan(plan());self.assertTrue(any(x['variable']=='score' and x['writers']==['script','review'] for x in r['shared_writers']))
    def test_script_unknown_reference(self):
        p=plan();p['rules']['before'][0]['code']='return {score=state.missing}';r=analyze_plan(p);self.assertIn('UNKNOWN_STATE',{x['code'] for x in r['code_findings']})
    def test_generated_phase_hazard(self):
        p=plan();p['rules']['before'][0]['condition']={'op':'message','source':'generated','comparison':'contains','value':'a'}
        r=analyze_plan(p);self.assertFalse(r['ready']);self.assertFalse(r['native_verified']);self.assertNotIn('variables',r)
        f=next(x for x in r['findings'] if x['code']=='PHASE_SOURCE')
        self.assertEqual((f['audit_code'],f['severity'],f['rule'],f['path']),('PHASE_INPUT','blocking','script','rules.before[0].condition.source'))
        self.assertIn('PHASE_INPUT',{x['code'] for x in r['audit']['findings']})
    def test_nested_and_fallback_phase_diagnostics(self):
        p=plan();message={'op':'message','source':'generated','comparison':'contains','value':'a'}
        p['rules']['before'][0]['condition']={'op':'all','conditions':[{'op':'always'},{'op':'any','conditions':[message]}]}
        review=p['rules']['after'].pop();review['fallback']['condition']=deepcopy(message);p['rules']['before'].append(review)
        r=analyze_plan(p);self.assertFalse(r['ready']);self.assertNotIn('variables',r)
        self.assertEqual({(f['rule'],f['path'],f['severity']) for f in r['findings'] if f['code']=='PHASE_SOURCE'},
                         {('script','rules.before[0].condition.1.0.source','blocking'),('review','rules.before[2].fallback.condition.source','blocking')})
    def test_invalid_plan_diagnostics_not_traversed(self):
        r=analyze_plan({'rules':{'before':None}});self.assertFalse(r['ready']);self.assertNotIn('variables',r);self.assertTrue(r['findings'])
        self.assertEqual(r['findings'],r['audit']['findings'])
    def test_valid_generated_after_has_no_phase_diagnostic(self):
        p=plan();p['rules']['after'][0]['condition']={'op':'message','source':'generated','comparison':'contains','value':'a'}
        r=analyze_plan(p);self.assertTrue(r['ready']);self.assertNotIn('PHASE_SOURCE',{f['code'] for f in r['findings']})
    def test_compositions_accepted(self):
        p=compose({})['plan'];self.assertTrue(analyze_plan(p)['ready'])
    def test_invalid_plan(self):
        self.assertFalse(analyze_plan({})['ready'])

class Replay(unittest.TestCase):
    def test_supplied_script_then_gate(self):
        r=simulate({'plan':plan(),'turns':[{'outcomes':{'script':{'score':3},'review':{'score':4}}}]});self.assertTrue(r['complete']);self.assertEqual(r['state']['score'],4);self.assertTrue(r['trace'][0]['before_availability']['book/gate']);self.assertEqual(r['trace'][0]['rules'][0]['status'],'supplied_outcome')
    def test_unknown_outcome_rejected(self):
        with self.assertRaises(ValueError):simulate({'plan':plan(),'turns':[{'outcomes':{'nope':{}}}]})
    def test_logic_outcome_rejected(self):
        with self.assertRaises(ValueError):simulate({'plan':plan(),'turns':[{'outcomes':{'check':{'flag':True}}}]})
    def test_outside_allowlist_rejected(self):
        with self.assertRaises(ValueError):simulate({'plan':plan(),'turns':[{'outcomes':{'script':{'flag':True}}}]})
    def test_bounds_rejected(self):
        for v in (11,True,2.5):
            with self.subTest(v=v),self.assertRaises(ValueError):simulate({'plan':plan(),'turns':[{'outcomes':{'script':{'score':v}}}]})
    def test_nontriggered_outcome_rejected(self):
        p=plan();p['rules']['before'][0]['condition']={'op':'eq','variable':'flag','value':True}
        with self.assertRaises(ValueError):simulate({'plan':p,'turns':[{'outcomes':{'script':{'score':3}}}]})
    def test_empty_outcome_is_explicit_noop(self):
        r=simulate({'plan':plan(),'turns':[{'outcomes':{'script':{},'review':{}}}]});self.assertTrue(r['complete']);self.assertEqual(r['state']['score'],0)
    def test_missing_outcome_stays_incomplete(self):
        r=simulate({'plan':plan(),'turns':[{'outcomes':{'script':{'score':3}}}]});self.assertFalse(r['complete']);self.assertEqual(r['state']['score'],3)
    def test_no_mutation(self):
        q={'plan':plan(),'turns':[{'outcomes':{'script':{'score':3},'review':{}}}]};old=deepcopy(q);simulate(q);self.assertEqual(q,old)
    def test_fallback_and_supplied_exclusive(self):
        with self.assertRaises(ValueError):simulate({'plan':plan(),'llm_mode':'fallback','turns':[{'outcomes':{'review':{}}}]})
    def test_unmodeled_condition_cannot_accept_outcome(self):
        p=plan();p['rules']['before'][0]['condition']={'op':'message','source':'user','comparison':'regex','value':'.'}
        with self.assertRaises(ValueError):simulate({'plan':p,'turns':[{'user':'a','outcomes':{'script':{'score':3}}}]})
    def test_long_trace(self):
        q={'plan':plan(),'turns':[{'outcomes':{'script':{'score':i%11},'review':{}}} for i in range(1000)]};r=simulate(q);self.assertTrue(r['complete']);self.assertEqual(len(r['trace']),1000);self.assertEqual(r['state']['score'],999%11)

class ScenarioSuite(unittest.TestCase):
    def suite(self):
        return {'plan':plan(),'cases':[{'id':'reach_gate','turns':[{'outcomes':{'script':{'score':3},'review':{'score':4}}}], 'expect':{'state':{'flag':True,'score':4},'availability':{'book/gate':True},'complete':True}}]}
    def test_pass(self):
        from SPAICE_CORE.scenario_tests import run_suite
        r=run_suite(self.suite());self.assertTrue(r['ready']);self.assertEqual(r['counts']['pass'],1)
    def test_failure(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases'][0]['expect']['state']['score']=0;r=run_suite(q);self.assertFalse(r['ready']);self.assertEqual(r['counts']['fail'],1)
    def test_incomplete_not_silent(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases'][0]['turns']=[{}];q['cases'][0]['expect']={'state':{'score':0}};r=run_suite(q);self.assertFalse(r['ready'])
    def test_expected_incomplete(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases'][0]['turns']=[{}];q['cases'][0]['expect']={'complete':False};self.assertTrue(run_suite(q)['ready'])
    def test_boolean_not_number(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases'][0]['expect']['state']['flag']=1;self.assertFalse(run_suite(q)['ready'])
    def test_case_error_isolated(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases'].insert(0,{'id':'invalid','turns':[{'outcomes':{'unknown':{}}}],'expect':{'complete':True}});r=run_suite(q);self.assertEqual(r['counts'],{'pass':1,'fail':0,'error':1})
    def test_duplicate_ids_rejected(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases']*=2
        with self.assertRaises(ValueError):run_suite(q)
    def test_empty_expectation_rejected(self):
        from SPAICE_CORE.scenario_tests import run_suite
        q=self.suite();q['cases'][0]['expect']={};r=run_suite(q);self.assertEqual(r['counts']['error'],1)
