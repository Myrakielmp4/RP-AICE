import copy, json, pathlib, subprocess, sys, unittest
from STAICE_CORE.mechanics import audit_design, audit_case

ROOT=pathlib.Path(__file__).resolve().parents[1]

def design():
    return {'profile':'P0','state':[{'id':'example.status','type':'enum','values':['a','b'],'initial':'a','scope':'chat','authority':'manual'}], 'mechanics':[{'id':'example.transition','category':'narrative','mode':'semantic','placement':'card','trigger':'confirmed_event','reads':['example.status'],'writes':['example.status'],'depends_on':[],'rule':'Only change after a confirmed event.','replay':'reconcile','critical':True}], 'cases':[{'mechanic':'example.transition','kind':k,'given':{'example.status':'a'},'expected':{'example.status':'b' if k=='success' else 'a'}} for k in ('success','blocked','replay','branch')]}

class Mechanics(unittest.TestCase):
    def test_valid(self): self.assertTrue(audit_design(design())['valid'])
    def test_immutable(self):
        d=design(); before=copy.deepcopy(d);audit_design(d);self.assertEqual(d,before)
    def test_duplicate_state(self):
        d=design();d['state'].append(copy.deepcopy(d['state'][0]));self.assertFalse(audit_design(d)['valid'])
    def test_unknown_state(self):
        d=design();d['mechanics'][0]['writes']=['missing'];self.assertFalse(audit_design(d)['valid'])
    def test_unknown_dep(self):
        d=design();d['mechanics'][0]['depends_on']=['missing'];self.assertFalse(audit_design(d)['valid'])
    def test_cycle(self):
        d=design();m=d['mechanics'][0];m['depends_on']=[m['id']];self.assertFalse(audit_design(d)['valid'])
    def test_profile(self):
        d=design();d['mechanics'][0].update(mode='stscript',placement='quick_reply');self.assertFalse(audit_design(d)['valid'])
    def test_critical_keyword(self):
        d=design();d['mechanics'][0]['placement']='world_keyword';self.assertFalse(audit_design(d)['valid'])
    def test_critical_missing_case(self):
        d=design();d['cases'].pop();self.assertFalse(audit_design(d)['valid'])
    def test_bad_enum(self):
        d=design();d['state'][0]['initial']='c';self.assertFalse(audit_design(d)['valid'])
    def test_case_type(self):
        d=design();d['cases'][0]['expected']['example.status']=True;self.assertFalse(audit_design(d)['valid'])
    def test_multiple_writers(self):
        d=design();m=copy.deepcopy(d['mechanics'][0]);m.update(id='another.writer',critical=False);d['mechanics'].append(m);self.assertFalse(audit_design(d)['valid'])
    def test_state_global(self):
        d=design();d['state'][0]['scope']='global';self.assertFalse(audit_design(d)['valid'])
    def test_replay(self):
        d=design();d['cases'][2]['expected']['example.status']='b';self.assertFalse(audit_design(d)['valid'])
    def test_expected_undeclared_write(self):
        d=design();d['state'].append({'id':'other','type':'bool','initial':False,'scope':'chat','authority':'manual'});d['cases'][0]['given']['other']=False;d['cases'][0]['expected']['other']=True;self.assertFalse(audit_design(d)['valid'])
    def test_case_match(self):
        d=design();r=audit_case(d,0,{'example.status':'b'});self.assertTrue(r['match'])
    def test_case_mismatch(self):
        d=design();r=audit_case(d,0,{'example.status':'a'});self.assertFalse(r['match'])
    def test_case_invalid_observation(self):
        d=design();self.assertFalse(audit_case(d,0,{'example.status':'c'})['match'])
    def test_malformed(self): self.assertFalse(audit_design({'profile':'P0','state':[42],'mechanics':[],'cases':[]})['valid'])
    def test_cli_template(self):
        p=subprocess.run([sys.executable,str(ROOT/'staice.py'),'audit-mechanics',str(ROOT/'templates/mechanics/design.json.example')],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr+p.stdout);self.assertTrue(json.loads(p.stdout)['valid'])
    def test_numeric_bounds_and_bool(self):
        d=design();d['state'][0].update(type='int',initial=True,min=0,max=2);self.assertFalse(audit_design(d)['valid'])
    def test_repeated_injection(self):
        d=design();d['mechanics'][0]['trigger']='world_activation';self.assertFalse(audit_design(d)['valid'])
    def test_canon_immutable(self):
        d=design();d['state'][0].update(scope='canon',authority='canon');self.assertFalse(audit_design(d)['valid'])
    def test_missing_observed(self):self.assertFalse(audit_case(design(),0,{})['match'])
    def test_stscript_explicit(self):
        d=design();d['profile']='P2';d['state'][0]['authority']='automation';d['mechanics'][0].update(mode='stscript',placement='quick_reply',artifact='example.json');self.assertTrue(audit_design(d)['valid'])
    def test_automation_artifact_required(self):
        d=design();d['profile']='P2';d['state'][0]['authority']='automation';d['mechanics'][0].update(mode='stscript',placement='quick_reply');self.assertFalse(audit_design(d)['valid'])
