import copy
import json
import unittest
from pathlib import Path
from resource_coherence import audit, audit_semantics, fingerprint


def fixture():
    fields={'description':'Mara trusts Ivo. Ivo distrusts Mara. Mara does not know the code. Mara reveals the code. The gate opens. The key is found. Always open the gate at alarm. Never open the gate at alarm.'}
    r={'kind':'character','world':'harbor','branch':'main','fields':fields,'sha256':fingerprint(fields),'requires':[],'tokens':None,'tokenizer':None}
    p={'id':'scene','active':['card'],'active_claims':[],'complete':True,'tokenizer':None,'limit':None,'overhead':None}
    return {'ensemble':{'resources':{'card':r},'claims':[],'profiles':[p]},'annotations':[],'cases':[{'id':'alarm','profile':'scene','active':[],'complete':True}]}


def add(req, ident, kind, quote, **data):
    req['annotations'].append({'id':ident,'resource':'card','field':'description','quote':quote,'kind':kind,'data':data})
    req['cases'][0]['active'].append(ident)


def codes(req):
    return [f['code'] for f in audit_semantics(req)['findings']]

class SemanticCoherence(unittest.TestCase):
    def test_asymmetric_relationship_not_conflict(self):
        r=fixture(); add(r,'a','relation','Mara trusts Ivo.',actor='Mara',target='Ivo',property='trust',value='yes');add(r,'b','relation','Ivo distrusts Mara.',actor='Ivo',target='Mara',property='trust',value='no')
        self.assertNotIn('directional_relation_conflict',codes(r))
    def test_same_direction_conflict(self):
        r=fixture();add(r,'a','relation','Mara trusts Ivo.',actor='Mara',target='Ivo',property='trust',value='yes');add(r,'b','relation','Ivo distrusts Mara.',actor='Mara',target='Ivo',property='trust',value='no')
        self.assertIn('directional_relation_conflict',codes(r)) # reviewer-supplied interpretations are not certified
    def knowledge(self,state='asserts'):
        r=fixture();add(r,'a','knowledge','Mara does not know the code.',actor='Mara',fact='gate-code',state='unknown');add(r,'b','knowledge','Mara reveals the code.',actor='Mara',fact='gate-code',state=state);return r
    def test_knowledge_leak_candidate(self):self.assertIn('knowledge_leak_candidate',codes(self.knowledge()))
    def test_belief_is_not_knowledge(self):self.assertNotIn('knowledge_leak_candidate',codes(self.knowledge('believes')))
    def test_known_unknown_conflict(self):self.assertIn('knowledge_state_conflict',codes(self.knowledge('knows')))
    def test_alternate_case_not_combined(self):
        r=self.knowledge();r['cases'][0]['active']=['a'];r['cases'].append({'id':'after-reveal','profile':'scene','active':['b'],'complete':True});self.assertNotIn('knowledge_leak_candidate',codes(r))
    def test_actor_specific(self):
        r=self.knowledge();r['annotations'][1]['data']['actor']='Ivo';self.assertNotIn('knowledge_leak_candidate',codes(r))
    def test_cross_branch_not_combined(self):
        r=self.knowledge();r['ensemble']['resources']['alternate']=copy.deepcopy(r['ensemble']['resources']['card']);r['ensemble']['resources']['alternate']['branch']='alternate';r['ensemble']['profiles'][0]['active'].append('alternate');r['annotations'][1]['resource']='alternate';self.assertNotIn('knowledge_leak_candidate',codes(r))
    def events(self, start=1, end=2, prestart=3, preend=4):
        r=fixture();add(r,'a','event','The gate opens.',event='open',start=start,end=end,requires=['find']);add(r,'b','event','The key is found.',event='find',start=prestart,end=preend,requires=[]);return r
    def test_prerequisite_late(self):self.assertIn('prerequisite_after_start',codes(self.events()))
    def test_prerequisite_completed(self):self.assertNotIn('prerequisite_after_start',codes(self.events(4,5,1,3)))
    def test_unknown_order(self):self.assertIn('event_order_unknown',codes(self.events(None,None,3,4)))
    def test_missing_event(self):
        r=self.events();r['cases'][0]['active']=['a'];self.assertIn('prerequisite_unavailable',codes(r))
    def test_invalid_interval(self):
        with self.assertRaises(ValueError):audit_semantics(self.events(2,1))
    def test_event_cycle(self):
        r=self.events();r['annotations'][1]['data']['requires']=['open'];self.assertIn('causal_cycle_candidate',codes(r))
    def rules(self):
        r=fixture();add(r,'a','rule','Always open the gate at alarm.',actor='Mara',action='open-gate',condition='alarm',effect='require');add(r,'b','rule','Never open the gate at alarm.',actor='Mara',action='open-gate',condition='alarm',effect='forbid');return r
    def test_rule_conflict(self):self.assertIn('instruction_conflict_candidate',codes(self.rules()))
    def test_exception_distinct(self):
        r=self.rules();r['annotations'][1]['data']['condition']='alarm-and-fire';self.assertNotIn('instruction_conflict_candidate',codes(r))
    def test_stale_snapshot(self):
        r=self.knowledge();r['ensemble']['resources']['card']['fields']['description']+=' changed';
        with self.assertRaises(ValueError):audit_semantics(r)
    def test_unbound_quote(self):
        r=self.knowledge();r['annotations'][0]['quote']='invented';
        with self.assertRaises(ValueError):audit_semantics(r)
    def test_inactive_annotation(self):
        r=self.knowledge();r['ensemble']['profiles'][0]['active']=[];
        with self.assertRaises(ValueError):audit_semantics(r)
    def test_invalid_state(self):
        r=self.knowledge();r['annotations'][0]['data']['state']=[];
        with self.assertRaises(ValueError):audit_semantics(r)
    def test_no_semantic_certification_or_mutation(self):
        r=self.knowledge();before=copy.deepcopy(r);out=audit_semantics(r);self.assertEqual(r,before);self.assertFalse(out['semantic_verified']);self.assertFalse(out['native_verified']);self.assertEqual(out['request_sha256'],fingerprint(r))
    def test_incomplete_case(self):
        r=self.knowledge();r['cases'][0]['complete']=False;self.assertIn('incomplete_semantic_case',codes(r))
    def test_bad_resource_kind(self):
        r=fixture()['ensemble'];r['resources']['card']['kind']=[];
        with self.assertRaises(ValueError):audit(r)
    def test_bad_annotation_kind(self):
        r=self.knowledge();r['annotations'][0]['kind']=[];
        with self.assertRaises(ValueError):audit_semantics(r)
    def test_example(self):
        root=next(p for p in Path(__file__).resolve().parents if (p/'VERSION.txt').is_file());r=json.loads((root/'templates/internal-review/semantic-coherence.request.json.example').read_text());out=codes(r);self.assertIn('knowledge_leak_candidate',out);self.assertIn('prerequisite_after_start',out);self.assertIn('instruction_conflict_candidate',out);self.assertNotIn('directional_relation_conflict',out)
