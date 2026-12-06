import copy
import unittest
from SPAICE_CORE.retrieval import inventory, preview, run_cases
from SPAICE_CORE.native import split_chunks
from SPAICE_CORE.playbook import audit_playbook


def book(text='Harbor', title='Port'):
    return {'content':[{'id':'a','title':title,'text':text}]}


def plan():
    return {'schema':'spaice.editor-plan/v1','variables':[{'id':'flag','type':'boolean','default':False}],
            'rules':{'before':[],'after':[]},'lorebooks':[{'key':'port','default_enabled':True,'chapters':[
                {'key':'a','title':'Port','text':'The ferry departs.','default_enabled':False,'condition':{'op':'eq','variable':'flag','value':True}},
                {'key':'b','title':'Quiet','text':'No departure.','default_enabled':True}]}]}


def definition():
    return {'variables':[{'id':'a','type':'text','default':'é😀','hide_from_status':True},
                         {'id':'b','type':'boolean','default':False,'hide_from_status':False},
                         {'id':'c','type':'text','default':'x'}],
            'rules':{'phase_1':[{'id':'first','type':'logic','condition':{'type':'always'},'actions':[{'type':'run_code','code':'return "é"'}]}],
                     'phase_2':[{'id':'last','type':'logic','condition':{'type':'always'},'actions':[{'type':'set_from_expression','variable_id':'c','expression':'return "x"'}]}]},
            'starting_context':{'lorebooks':[]},'starting_scenarios':[], 'prompt_template':None}


class ContextScope(unittest.TestCase):
    def test_baseline_state_and_case_replacement(self):
        d={'plan':plan(),'state':{'flag':True},'cases':[
            {'id':'base','query':'ferry','budget_bytes':100,'must_select':['port/a']},
            {'id':'reset','state':{},'query':'ferry','budget_bytes':100,'must_be_unavailable':['port/a']}]}
        before=copy.deepcopy(d);r=run_cases(d)
        self.assertTrue(r['ready']);self.assertEqual(d,before)
    def test_raw_state_refused_in_batch(self):
        with self.assertRaises(ValueError):
            run_cases({'books':{'port':book()},'state':{},'cases':[{'id':'case','query':'Harbor','budget_bytes':100,'must_select':['port/a']}]})
    def test_invalid_baseline_not_silently_discarded(self):
        with self.assertRaises(ValueError):
            run_cases({'plan':plan(),'state':{'missing':True},'cases':[{'id':'case','state':{},'query':'ferry','budget_bytes':100,'must_be_unavailable':['port/a']}]})
    def test_inventory_separates_original_and_proxy(self):
        d={'books':{'a':book('é\r\n\r\n😀','T'),'b':book('x','B')}}
        r=inventory(d);a=r['book_inventory']['a'];b=r['book_inventory']['b']
        self.assertEqual(a['source_body_chars'],6);self.assertEqual(a['source_body_utf8_bytes'],10)
        self.assertEqual(a['chunks'],2);self.assertEqual(a['estimated_bytes'],12)
        self.assertEqual(b['estimated_bytes'],4);self.assertEqual(r['metrics']['estimated_bytes'],16)
        self.assertEqual(r['metrics']['source_body_utf8_bytes'],11)
        self.assertEqual(r['availability_basis'],'assumed_all_supplied_chapters')
    def test_gated_volume(self):
        r=inventory({'plan':plan()});a=r['book_inventory']['port']
        self.assertEqual((a['available_chunks'],a['unavailable_chunks']),(1,1))
        self.assertEqual(a['estimated_bytes'],a['available_proxy_bytes']+a['unavailable_proxy_bytes'])
        self.assertEqual(r['availability_basis'],'local_editor_plan_gate_preview')
        self.assertIsNone(r['actual_injected_tokens'])
    def test_split_newlines_consistent(self):
        for sep in ('\n\n','\r\n\r\n','\r\r'):
            with self.subTest(sep=sep):self.assertEqual(split_chunks('First'+sep+'Second'),['First','Second'])
    def test_preview_discloses_assumed_availability(self):
        r=preview({'books':{'port':book()},'query':'Harbor','budget_bytes':100})
        self.assertEqual(r['availability_basis'],'assumed_all_supplied_chapters');self.assertIsNone(r['actual_injected_tokens'])
    def test_playbook_phase_and_status_inventory(self):
        d=definition();old=copy.deepcopy(d);r=audit_playbook(d,'playbook_definition');v=r['metrics']['context_inventory']
        self.assertEqual(v['phases']['phase_1']['run_code_actions'],1)
        self.assertEqual(v['phases']['phase_1']['run_code_source_utf8_bytes'],len('return "é"'.encode()))
        self.assertEqual(v['phases']['phase_2']['expression_actions'],1)
        self.assertEqual(v['phases']['phase_2']['expression_source_utf8_bytes'],10)
        self.assertEqual(v['variables']['status_visibility'],{'hidden':1,'visible':1,'unspecified':1})
        self.assertEqual(v['variables']['text_default_chars'],3)
        self.assertEqual(v['variables']['text_default_utf8_bytes'],7)
        self.assertEqual(v['templates']['prompt_template']['status'],'null')
        self.assertEqual(v['templates']['status_template']['status'],'absent')
        self.assertIsNone(v['actual_injected_tokens']);self.assertIsNone(v['live_state_utf8_bytes']);self.assertEqual(d,old)
    def test_rejected_playbook_no_inventory(self):
        d=definition();d['variables'][0]['default']=42
        r=audit_playbook(d,'playbook_definition')
        self.assertFalse(r['structure_ok']);self.assertNotIn('context_inventory',r['metrics'])
    def test_unobserved_rule_not_counted_as_known_code(self):
        d=definition();d['rules']['phase_2'].append({'type':'future','id':'future','actions':[{'type':'run_code','code':'opaque'}]})
        v=audit_playbook(d,'playbook_definition')['metrics']['context_inventory']
        self.assertEqual(v['phases']['phase_2']['unobserved_rule_types'],1)
        self.assertEqual(v['phases']['phase_2']['run_code_actions'],0)
        self.assertEqual(v['phases']['phase_2']['expression_actions'],1)
