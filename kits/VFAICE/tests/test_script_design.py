import copy,json,subprocess,sys,unittest
from pathlib import Path
from VFAICE_CORE.script_design import audit_script_design

def plan():
    return {'schema':'vfaice.script-design/v1','entries':[{'id':'engine','estimates':{'source_bytes':1000,'state_bytes':400,'text_bytes':120}},{'id':'independent','estimates':{'source_bytes':200,'state_bytes':0,'text_bytes':20}}], 'mechanics':[{'id':'clock','entry':'engine','domain':'temporal','reads':['clock'],'writes':['clock'],'replay':'idempotent'},{'id':'inventory','entry':'engine','domain':'economic','reads':['clock','items'],'writes':['items'],'replay':'stable_event','event_evidence':'local synthetic only'},{'id':'style','entry':'independent','domain':'literary','reads':[],'writes':[],'replay':'not_applicable'}], 'states':[{'id':'clock','owner':'clock','retention':'fixed'},{'id':'items','owner':'inventory','retention':'bounded','max_records':20}], 'budgets':{'source_bytes_per_entry':2000,'state_bytes_per_entry':500,'text_bytes_total':200}}
def codes(p):return {x['code'] for x in audit_script_design(p)['findings']}
class Design(unittest.TestCase):
    def test_valid(self):
        r=audit_script_design(plan());self.assertEqual(r['status'],'reviewable');self.assertFalse(r['runtime_verified']);self.assertEqual(r['totals']['text_bytes'],140)
    def test_cross_entry_read(self):
        p=plan();p['mechanics'][2]['reads']=['clock'];self.assertIn('cross_entry_state',codes(p))
    def test_cross_entry_write(self):
        p=plan();p['mechanics'][2]['writes']=['items'];self.assertEqual(audit_script_design(p)['status'],'blocked')
    def test_multiple_writers(self):
        p=plan();p['mechanics'][0]['writes'].append('items');self.assertIn('nonowner_write',codes(p))
    def test_same_entry_read(self):self.assertNotIn('cross_entry_state',codes(plan()))
    def test_unknown_state(self):
        p=plan();p['mechanics'][0]['reads']=['missing'];self.assertIn('unknown_state',codes(p))
    def test_unknown_entry(self):
        p=plan();p['mechanics'][0]['entry']='missing';self.assertIn('unknown_entry',codes(p))
    def test_unknown_owner(self):
        p=plan();p['states'][0]['owner']='missing';self.assertIn('unknown_owner',codes(p))
    def test_missing_writer(self):
        p=plan();p['mechanics'][0]['writes']=[];self.assertIn('owner_not_writing',codes(p))
    def test_duplicate(self):
        p=plan();p['states'].append(copy.deepcopy(p['states'][0]));self.assertIn('duplicate_id',codes(p))
    def test_unbounded(self):
        p=plan();p['states'][1]['retention']='unbounded';self.assertIn('unbounded_state',codes(p))
    def test_bound_required(self):
        p=plan();del p['states'][1]['max_records'];self.assertIn('missing_state_bound',codes(p))
    def test_replay_unresolved(self):
        p=plan();p['mechanics'][0]['replay']='unresolved';self.assertIn('replay_unresolved',codes(p))
    def test_event_evidence(self):
        p=plan();del p['mechanics'][1]['event_evidence'];self.assertIn('event_evidence_missing',codes(p))
    def test_event_claim_not_verified(self):self.assertIn('event_identity_review',codes(plan()))
    def test_author_budget(self):
        p=plan();p['budgets']['text_bytes_total']=100;p['budgets']['source_bytes_per_entry']=500;p['budgets']['state_bytes_per_entry']=300;self.assertTrue({'local_text_budget','local_source_budget','local_state_budget'}<=codes(p))
    def test_unknown_budget_total(self):
        p=plan();del p['entries'][1]['estimates']['text_bytes'];r=audit_script_design(p);self.assertIsNone(r['totals']['text_bytes']);self.assertIn('incomplete_estimate',codes(p))
    def test_invalid_budget_bool(self):
        p=plan();p['budgets']['text_bytes_total']=True
        with self.assertRaises(ValueError):audit_script_design(p)
    def test_invalid_references(self):
        p=plan();p['mechanics'][0]['reads']=[{}]
        with self.assertRaises(ValueError):audit_script_design(p)
    def test_native_candidate(self):
        p=plan();p['mechanics'][0]['native_candidate']='world_chapter';self.assertIn('native_alternative_review',codes(p))
    def test_no_paid_default(self):self.assertFalse(audit_script_design(plan())['platform_limits_verified'])
    def test_no_mutation(self):
        p=plan();q=copy.deepcopy(p);audit_script_design(p);self.assertEqual(p,q)
    def test_template_cli(self):
        f=Path('templates/requests/script_design.json.example');r=subprocess.run([sys.executable,'vfaice.py','audit-script-design',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'reviewable')
