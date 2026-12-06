import copy, unittest
from SPAICE_CORE.editor_plan import audit_editor_plan, preview_gates

def plan():
    return {'schema':'spaice.editor-plan/v1','variables':[{'id':'flag','type':'boolean','default':False},{'id':'level','type':'number','default':0,'min':0,'max':100,'integer':True},{'id':'mode','type':'text','default':'ambient'}], 'rules':{'before':[],'after':[]},'lorebooks':[{'key':'world','default_enabled':True,'chapters':[{'key':'event','default_enabled':False,'condition':{'op':'all','conditions':[{'op':'eq','variable':'flag','value':True},{'op':'gte','variable':'level','value':5}]}},{'key':'quiet','default_enabled':True,'condition':{'op':'eq','variable':'mode','value':'ambient'}}]}]}

def codes(p):return {x['code'] for x in audit_editor_plan(p)['findings']}
class EditorPlanTests(unittest.TestCase):
    def test_valid(self): self.assertTrue(audit_editor_plan(plan())['ready'])
    def test_polarity(self):
        self.assertEqual(preview_gates(plan(),{})['availability'],{'world/event':False,'world/quiet':False})
        self.assertEqual(preview_gates(plan(),{'flag':True,'level':5,'mode':'active'})['availability'],{'world/event':True,'world/quiet':True})
    def test_invalid_state(self):
        with self.assertRaises(ValueError):preview_gates(plan(),{'level':101})
        with self.assertRaises(ValueError):preview_gates(plan(),{'other':1})
    def test_unknown_ref(self):
        p=plan();p['lorebooks'][0]['chapters'][0]['condition']['conditions'][0]['variable']='oops';self.assertIn('VARIABLE_REF',codes(p))
    def test_llm_allowed(self):
        p=plan();p['rules']['before']=[{'id':'judge','kind':'llm','condition':{'op':'always'},'prompt':'Evaluate only established facts.','may_update':['level'],'fallback':{'condition':{'op':'always'},'actions':[]}}];self.assertTrue(audit_editor_plan(p)['ready']);p['rules']['before'][0]['may_update']=['oops'];self.assertIn('VARIABLE_REF',codes(p))
    def test_fallback_write(self):
        p=plan();p['rules']['before']=[{'id':'judge','kind':'llm','condition':{'op':'always'},'prompt':'Evaluate.','may_update':['level'],'fallback':{'condition':{'op':'always'},'actions':[{'op':'set','variable':'flag','value':True}]}}];self.assertIn('FALLBACK_SCOPE',codes(p))
    def test_budget(self):
        p=plan();p['rules']['before']=[{'id':str(i),'kind':'script','condition':{'op':'always'},'code':'return {}','writes':[]} for i in range(4)];self.assertIn('SCRIPT_LIMIT',codes(p))
    def test_overlap(self):
        p=plan();p['rules']['before']=[{'id':str(i),'kind':'logic','condition':{'op':'gt','variable':'level','value':v},'actions':[{'op':'set','variable':'mode','value':s}]} for i,(v,s) in enumerate([(80,'critical'),(40,'elevated')])];self.assertIn('MULTIPLE_WRITERS',codes(p));self.assertIn('OVERLAPPING_THRESHOLDS',codes(p))
    def test_text_ops(self):
        p=plan();p['lorebooks'][0]['chapters'][0]['condition']={'op':'not_contains','variable':'mode','value':'ambient'};self.assertTrue(preview_gates(p,{'mode':'active'})['availability']['world/event'])
    def test_not_native(self): self.assertFalse(audit_editor_plan(plan())['native_verified'])
    def test_bad_input(self):self.assertFalse(audit_editor_plan([])['ready'])

class PhaseTests(unittest.TestCase):
    def message(self, source='generated'):
        return {'op':'message','source':source,'comparison':'contains','value':'confirmed'}

    def rule(self, condition):
        return {'id':'record','kind':'logic','condition':condition,'actions':[{'op':'set','variable':'flag','value':True}]}

    def assert_blocked(self, p, code):
        r=audit_editor_plan(p)
        self.assertFalse(r['ready'])
        self.assertIn(code,{f['code'] for f in r['findings'] if f['severity']=='blocking'})

    def test_generated_before(self):
        p=plan();p['rules']['before']=[self.rule(self.message())]
        self.assert_blocked(p,'PHASE_INPUT')

    def test_generated_nested_before(self):
        p=plan();p['rules']['before']=[self.rule({'op':'all','conditions':[{'op':'always'},{'op':'any','conditions':[self.message()]}]})]
        self.assert_blocked(p,'PHASE_INPUT')

    def test_generated_fallback_before(self):
        p=plan();p['rules']['before']=[{'id':'judge','kind':'llm','condition':{'op':'always'},'prompt':'Review.','may_update':['flag'],'fallback':{'condition':self.message(),'actions':[]}}]
        self.assert_blocked(p,'PHASE_INPUT')

    def test_generated_after(self):
        p=plan();p['rules']['after']=[self.rule(self.message())]
        self.assertTrue(audit_editor_plan(p)['ready'])

    def test_previous_companion_before(self):
        p=plan();p['rules']['before']=[self.rule(self.message('previous_companion'))]
        self.assertTrue(audit_editor_plan(p)['ready'])

    def test_unknown_phase(self):
        p=plan();p['rules']['during']=[self.rule(self.message())]
        self.assert_blocked(p,'RULE_PHASE_UNKNOWN')
