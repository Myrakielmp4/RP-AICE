import unittest
from SPAICE_CORE.native import audit

def definition():
    return {'starting_context':{'lorebooks':[]},'variables':[{'id':'hp','type':'number','default':3,'min':0,'max':5,'integer':True},{'id':'memo','type':'text','default':'ready'}],'rules':{'phase_1':[],'phase_2':[]},'starting_scenarios':[]}
def codes(d):return {x['rule'] for x in audit(d)['findings']}
class Playbook(unittest.TestCase):
    def test_wrapper(self):
        r=audit({'name':'Test','description':'','definition':definition()});self.assertEqual(r['kind'],'playbook');self.assertTrue(r['structure_ok']);self.assertFalse(r['native_verified'])
    def test_definition(self):self.assertEqual(audit(definition())['kind'],'playbook_definition')
    def test_limits(self):
        d=definition();d['variables']=[{'id':f'x{i}','type':'boolean','default':False} for i in range(16)];d['rules']['phase_1']=[{}]*16;d['starting_scenarios']=[{}]*20;d['starting_context']['lorebooks']=[{}]*5
        self.assertTrue({'VARIABLE_LIMIT','RULE_LIMIT','SCENARIO_LIMIT','LOREBOOK_LIMIT'}<=codes(d))
    def test_text(self):
        d=definition();d['variables'][1]['default']='é'*201;self.assertIn('TEXT_LIMIT',codes(d));d['variables'][1]['default']='é'*200;self.assertNotIn('TEXT_LIMIT',codes(d))
    def test_bounds(self):
        d=definition();d['variables'][0]['default']=6;self.assertIn('NUMBER_BOUNDS',codes(d))
    def test_bool_not_number(self):
        d=definition();d['variables'][0]['default']=True;self.assertIn('VARIABLE_DEFAULT',codes(d))
    def test_duplicate_id(self):
        d=definition();d['variables'].append(d['variables'][0].copy());self.assertIn('VARIABLE_ID_DUPLICATE',codes(d))
    def test_tiers(self):
        d=definition();d['variables'][0]['status_tiers']=[{'upper_bound':4},{'upper_bound':2},{'description':'last'}];self.assertIn('TIER_BOUNDS',codes(d))
    def test_final_tier(self):
        d=definition();d['variables'][0]['status_tiers']=[{'upper_bound':4}];self.assertIn('TIER_FINAL',codes(d))
    def test_runtime_unknown(self):self.assertTrue(any('runtime' in x.lower() for x in audit(definition())['unknown']))
    def test_malformed(self):
        d=definition();d['rules']['phase_1']=None;self.assertFalse(audit(d)['structure_ok'])
    def test_status_template(self):
        d=definition();d['status_template']=None;self.assertNotIn('STATUS_TEMPLATE',codes(d))
