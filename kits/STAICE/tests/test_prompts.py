import copy, json, pathlib, subprocess, sys, unittest
from STAICE_CORE.prompts import audit_preset, audit_prompt_plan
ROOT=pathlib.Path(__file__).resolve().parents[1]

def preset():
    return {'chat_completion_source':'openai','openai_max_context':8192,'openai_max_tokens':512,
            'prompts':[{'identifier':x,'name':x,'marker':True} for x in ('chatHistory','charDescription','personaDescription')]+[{'identifier':'main','name':'Main','role':'system','content':'Respect agency.'}],
            'prompt_order':[{'character_id':100001,'order':[{'identifier':x,'enabled':True} for x in ('main','charDescription','personaDescription','chatHistory')]}]}

def plan():
    return {'api':'chat_completion','model':'example','backend':'example','context_limit':8192,'backend_limit':4096,'preset_context':6000,'response_reserve':512,'padding':128,'basis':'estimate','sections':[{'id':'card','tokens':600,'required':True},{'id':'history','tokens':2000,'required':False}]}

class Prompts(unittest.TestCase):
    def test_preset_valid(self): self.assertTrue(audit_preset(preset())['valid'])
    def test_preset_immutable(self):
        p=preset();b=copy.deepcopy(p);audit_preset(p);self.assertEqual(p,b)
    def test_duplicate_prompt(self):
        p=preset();p['prompts'].append(p['prompts'][0]);self.assertFalse(audit_preset(p)['valid'])
    def test_unknown_order_reference(self):
        p=preset();p['prompt_order'][0]['order'][0]['identifier']='missing';self.assertFalse(audit_preset(p)['valid'])
    def test_duplicate_order_reference(self):
        p=preset();p['prompt_order'][0]['order'].append(p['prompt_order'][0]['order'][0]);self.assertFalse(audit_preset(p)['valid'])
    def test_duplicate_scope(self):
        p=preset();p['prompt_order'].append(p['prompt_order'][0]);self.assertFalse(audit_preset(p)['valid'])
    def test_enabled_bool(self):
        p=preset();p['prompt_order'][0]['order'][0]['enabled']=1;self.assertFalse(audit_preset(p)['valid'])
    def test_no_history_warning(self):
        p=preset();p['prompt_order'][0]['order'][-1]['enabled']=False;self.assertTrue(any(x['code']=='history_disabled' for x in audit_preset(p)['warnings']))
    def test_secret_values_never_echoed(self):
        p=preset();p['proxy_password']='SECRET123';p['custom_include_headers']='Bearer SECRET456';r=json.dumps(audit_preset(p));self.assertNotIn('SECRET123',r);self.assertNotIn('SECRET456',r);self.assertIn('connection_fields',r)
    def test_reserve_exceeds_context(self):
        p=preset();p['openai_max_tokens']=8192;self.assertFalse(audit_preset(p)['valid'])
    def test_zero_response_not_guessed(self):
        p=preset();p['openai_max_tokens']=0;r=audit_preset(p);self.assertTrue(r['valid']);self.assertIsNone(r['prompt_capacity'])
    def test_unknown_role(self):
        p=preset();p['prompts'][-1]['role']='other';self.assertFalse(audit_preset(p)['valid'])
    def test_malformed_preset(self):self.assertFalse(audit_preset({'prompts':[1],'prompt_order':[None]})['valid'])
    def test_effective_budget(self):
        r=audit_prompt_plan(plan());self.assertEqual(r['effective_context'],4096);self.assertEqual(r['prompt_capacity'],3456);self.assertEqual(r['headroom'],856)
    def test_required_overflow(self):
        p=plan();p['sections'][0]['tokens']=4000;r=audit_prompt_plan(p);self.assertTrue(r['required_overflow']);self.assertEqual(r['status'],'overflow')
    def test_unknown_limit(self):
        p=plan();p['backend_limit']=None;r=audit_prompt_plan(p);self.assertIsNone(r['effective_context']);self.assertIsNone(r['headroom'])
    def test_unknown_count(self):
        p=plan();p['sections'][1]['tokens']=None;r=audit_prompt_plan(p);self.assertIsNone(r['headroom']);self.assertEqual(r['status'],'unknown')
    def test_known_overflow_with_unknown(self):
        p=plan();p['sections'][0]['tokens']=4000;p['sections'][1]['tokens']=None;self.assertEqual(audit_prompt_plan(p)['status'],'overflow')
    def test_duplicate_section(self):
        p=plan();p['sections'].append(p['sections'][0]);self.assertFalse(audit_prompt_plan(p)['valid'])
    def test_invalid_bool_count(self):
        p=plan();p['padding']=True;self.assertFalse(audit_prompt_plan(p)['valid'])
    def test_no_room(self):
        p=plan();p['response_reserve']=4096;self.assertEqual(audit_prompt_plan(p)['status'],'overflow')
    def test_api_mismatch(self):
        p=plan();p['instruct_template']='example';self.assertFalse(audit_prompt_plan(p)['valid'])
    def test_text_api(self):
        p=plan();p['api']='text_completion';p['context_template']='example';p['instruct_template']='example';self.assertTrue(audit_prompt_plan(p)['valid'])
    def test_text_api_prompt_manager(self):
        p=plan();p['api']='text_completion';p['prompt_manager']='example';self.assertFalse(audit_prompt_plan(p)['valid'])
    def test_cli_template(self):
        p=subprocess.run([sys.executable,str(ROOT/'staice.py'),'audit-prompt-plan',str(ROOT/'templates/prompts/plan.json.example')],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr+p.stdout);self.assertTrue(json.loads(p.stdout)['valid'])
