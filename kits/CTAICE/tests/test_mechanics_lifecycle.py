import copy, unittest, hashlib, json
from mechanics_lifecycle import audit, digest

def fixture():
    text='Confirm a supply transfer once; only the inventory owner writes stock.'
    plan={'schema':'rp-aice.mechanics-lifecycle/v1','scope':{'world':'Harbor','branch':'main','consumer':'keeper'},'artifacts':[{'id':'inventory','text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()}], 'states':[{'id':'stock','owner':'inventory','kind':'int','min':0,'max':10,'initial':5},{'id':'capacity','owner':None,'kind':'int','min':0,'max':10,'initial':10}], 'cases':[{'id':'transfer','kind':'normal','steps':[{'id':'a','operation':'commit','actor':'inventory','event':'transfer-1','expected':{'stock':3,'capacity':10}},{'id':'b','operation':'replay','actor':'inventory','input':'repeat','event':'transfer-1','expected':{'stock':3,'capacity':10}},{'id':'c','operation':'blocked','actor':'inventory','event':'transfer-2','expected':{'stock':3,'capacity':10}},{'id':'d','operation':'save','actor':'inventory','checkpoint':'s','expected':{'stock':3,'capacity':10}},{'id':'e','operation':'reset','actor':'inventory','expected':{'stock':5,'capacity':10}},{'id':'f','operation':'restore','actor':'inventory','checkpoint':'s','expected':{'stock':3,'capacity':10}}]}]}
    for c in plan['cases']:
        for step in c['steps']:
            step['input']='Synthetic input for '+step['operation']
    return plan

def observed(plan):
    return {'plan_sha256':digest(plan),'basis':'synthetic','cases':[{'id':c['id'],'initial':{s['id']:s['initial'] for s in plan['states']},'steps':[{'id':s['id'],'state':copy.deepcopy(s['expected'])} for s in c['steps']]} for c in plan['cases']]}

class LifecycleTests(unittest.TestCase):
    def test_exact(self):
        p=fixture(); r=audit(p,observed(p)); self.assertEqual(r['status'],'MATCHED_SUPPLIED'); self.assertFalse(r['native_verified']); self.assertEqual(r['matched_steps'],6)
    def test_missing_observation(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'].pop(); self.assertEqual(audit(p,o)['status'],'INCOMPLETE')
    def test_no_observation(self): self.assertEqual(audit(fixture())['status'],'INCOMPLETE')
    def test_wrong_state(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'][0]['state']['stock']=4; self.assertEqual(audit(p,o)['status'],'MISMATCH')
    def test_stale_plan(self):
        p=fixture(); o=observed(p); p['scope']['branch']='other'; self.assertRaises(ValueError,audit,p,o)
    def test_stale_artifact(self):
        p=fixture(); p['artifacts'][0]['text']='changed'; self.assertRaises(ValueError,audit,p)
    def test_repeat_commit(self):
        p=fixture(); p['cases'][0]['steps'][1]['operation']='commit'; self.assertRaises(ValueError,audit,p)
    def test_replay_unknown(self):
        p=fixture(); p['cases'][0]['steps'][1]['event']='new'; self.assertRaises(ValueError,audit,p)
    def test_replay_mutates(self):
        p=fixture(); p['cases'][0]['steps'][1]['expected']['stock']=2; self.assertRaises(ValueError,audit,p)
    def test_blocked_mutates(self):
        p=fixture(); p['cases'][0]['steps'][2]['expected']['stock']=2; self.assertRaises(ValueError,audit,p)
    def test_owner(self):
        p=fixture(); p['artifacts'].append({'id':'other','text':'x','sha256':hashlib.sha256(b'x').hexdigest()}); p['cases'][0]['steps'][0]['actor']='other'; self.assertRaises(ValueError,audit,p)
    def test_immutable(self):
        p=fixture(); p['cases'][0]['steps'][0]['expected']['capacity']=9; self.assertRaises(ValueError,audit,p)
    def test_bound(self):
        p=fixture(); p['cases'][0]['steps'][0]['expected']['stock']=-1; self.assertRaises(ValueError,audit,p)
    def test_bool_not_int(self):
        p=fixture(); p['cases'][0]['steps'][0]['expected']['stock']=True; self.assertRaises(ValueError,audit,p)
    def test_missing_state(self):
        p=fixture(); del p['cases'][0]['steps'][0]['expected']['stock']; self.assertRaises(ValueError,audit,p)
    def test_reset(self):
        p=fixture(); p['cases'][0]['steps'][4]['expected']['stock']=4; self.assertRaises(ValueError,audit,p)
    def test_restore(self):
        p=fixture(); p['cases'][0]['steps'][5]['expected']['stock']=4; self.assertRaises(ValueError,audit,p)
    def test_unknown_checkpoint(self):
        p=fixture(); p['cases'][0]['steps'][5]['checkpoint']='no'; self.assertRaises(ValueError,audit,p)
    def test_save_mutates(self):
        p=fixture(); p['cases'][0]['steps'][3]['expected']['stock']=4; self.assertRaises(ValueError,audit,p)
    def test_duplicate_step(self):
        p=fixture(); p['cases'][0]['steps'][1]['id']='a'; self.assertRaises(ValueError,audit,p)
    def test_unknown_observed_step(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'][0]['id']='unknown'; self.assertRaises(ValueError,audit,p,o)
    def test_out_of_order(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'].reverse(); self.assertRaises(ValueError,audit,p,o)
    def test_observed_invalid(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'][0]['state']['stock']=-3; self.assertEqual(audit(p,o)['status'],'MISMATCH')
    def test_branch_freeze(self):
        p=fixture(); p['cases'][0]['steps'][2]['operation']='branch_freeze'; p['cases'][0]['steps'][2].pop('event'); p['cases'][0]['steps'][2]['expected']['stock']=4; self.assertRaises(ValueError,audit,p)
    def test_basis(self):
        p=fixture(); o=observed(p); o['basis']='native_capture'; self.assertFalse(audit(p,o)['native_verified'])
    def test_no_mutation(self):
        p=fixture(); o=observed(p); q=copy.deepcopy((p,o)); audit(p,o); self.assertEqual((p,o),q)
    def test_partial_state(self):
        p=fixture(); o=observed(p); del o['cases'][0]['steps'][0]['state']['stock']; self.assertEqual(audit(p,o)['status'],'INCOMPLETE')
    def test_readonly(self):
        p=fixture(); p['cases'][0]['steps'][0]['operation']='render'; self.assertRaises(ValueError,audit,p)
    def test_replay_after_reset_unresolved(self):
        p=fixture(); p['cases'][0]['steps'].append({'id':'g','operation':'replay','actor':'inventory','input':'repeat','event':'transfer-1','expected':{'stock':3,'capacity':10}}); self.assertRaises(ValueError,audit,p)
    def test_missing_initial(self):
        p=fixture(); o=observed(p); del o['cases'][0]['initial']; self.assertEqual(audit(p,o)['status'],'INCOMPLETE')
    def test_missing_input(self):
        p=fixture(); del p['cases'][0]['steps'][0]['input']; self.assertRaises(ValueError,audit,p)
    def test_missing_predecessor_does_not_cover_transition(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'].pop(0); r=audit(p,o); self.assertIn('replay',r['untested_operations']); self.assertEqual(r['matched_steps'],5); self.assertEqual(r['matched_transitions'],4)
    def test_wrong_predecessor_does_not_cover_transition(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'][0]['state']['stock']=4; r=audit(p,o); self.assertIn('replay',r['untested_operations'])
    def test_restore_with_missing_save_is_unverified(self):
        p=fixture(); o=observed(p); o['cases'][0]['steps'].pop(3); r=audit(p,o); self.assertIn('restore',r['untested_operations'])
    def test_coverage(self):
        p=fixture(); r=audit(p,observed(p)); self.assertIn('branch_freeze',r['untested_operations']); self.assertFalse(r['free_release_certified'])
if __name__=='__main__': unittest.main()
