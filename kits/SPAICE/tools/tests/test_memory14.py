import unittest
from copy import deepcopy
from SPAICE_CORE.memory import prepare, apply, project
from SPAICE_CORE.maintenance import digest
from SPAICE_CORE.clock import clock_pack, advance
from SPAICE_CORE.editor_plan import audit_editor_plan
from SPAICE_CORE.builder import build

LOG=[{'id':'m1','speaker':'user','text':'The key is in the drawer.'},{'id':'m2','speaker':'companion','text':'I saw the key in the drawer.'},{'id':'m3','speaker':'user','text':'Correction: the key is on the desk.'}]
def proposal(id='f1',kind='fact',source='m1',quote='The key is in the drawer.',audience=None):
    return {'id':id,'kind':kind,'text':quote,'evidence':[{'message_id':source,'quote':quote}],'audience':audience if audience is not None else ['public'],'importance':3}
def request(entries=None):
    return {'log':LOG,'ledger':{'schema':'spaice.memory/v1','entries':[]},'entries':entries if entries is not None else [proposal()]}
def commit(r):
    p=prepare(r);return apply({**r,'reviewed':True,'plan_hash':p['plan_hash']})['ledger']

class Memory(unittest.TestCase):
    def test_review_is_required(self):
        r=request();p=prepare(r);self.assertTrue(p['ready']);self.assertFalse(apply({**r,'plan_hash':p['plan_hash']})['ready'])
    def test_source_quote_required(self):
        r=request([proposal(quote='invented')]);self.assertFalse(prepare(r)['ready'])
    def test_commit_preserves_source(self):
        r=request();old=deepcopy(r);l=commit(r);self.assertEqual(r,old);self.assertEqual(l['entries'][0]['text'],LOG[0]['text']);self.assertEqual(l['entries'][0]['evidence'][0]['speaker'],'user')
    def test_stale_hash(self):
        r=request();p=prepare(r);r['log'][0]['text']+=' More.';self.assertFalse(apply({**r,'reviewed':True,'plan_hash':p['plan_hash']})['ready'])
    def test_correction_retains_old_entry(self):
        r=request();l=commit(r);e=proposal('f2',source='m3',quote=LOG[2]['text']);e['supersedes']=['f1'];l2=commit({**r,'ledger':l,'entries':[e]});self.assertEqual(len(l2['entries']),2);p=project({'ledger':l2,'audience':'public'});self.assertEqual(p['selected_ids'],['f2'])
    def test_wrong_layer_cannot_replace_fact(self):
        r=request();l=commit(r);e=proposal('b1','behavior');e['supersedes']=['f1'];self.assertFalse(prepare({**r,'ledger':l,'entries':[e]})['ready'])
    def test_audience_isolation(self):
        l=commit(request([proposal(audience=['npc-a']),proposal('f2')]));self.assertEqual(project({'ledger':l,'audience':'npc-b'})['selected_ids'],['f2'])
    def test_cluster_cannot_widen_audience(self):
        l=commit(request([proposal('b1','behavior',audience=['npc-a']),proposal('b2','behavior',audience=['npc-a'])]));e=proposal('c1','cluster');e['members']=['b1','b2'];self.assertFalse(prepare({**request(),'ledger':l,'entries':[e]})['ready'])
    def test_cluster_retains_members_and_facts(self):
        l=commit(request([proposal('b1','behavior'),proposal('b2','behavior'),proposal('f1')]));e=proposal('c1','cluster');e['members']=['b1','b2'];l2=commit({**request(),'ledger':l,'entries':[e]});p=project({'ledger':l2,'audience':'public'});self.assertEqual(set(p['selected_ids']),{'f1','c1'});self.assertEqual(len(l2['entries']),4)
    def test_budget_no_truncation(self):
        l=commit(request());p=project({'ledger':l,'audience':'public','budget_bytes':10});self.assertEqual(p['selected_ids'],[]);self.assertEqual(p['omitted_ids'],['f1']);self.assertEqual(p['text'],'')
    def test_private_ids_not_disclosed(self):
        l=commit(request([proposal(audience=['npc-a'])]));p=project({'ledger':l,'audience':'public'});self.assertNotIn('f1',str(p));self.assertEqual(p['selected_ids'],[])
    def test_duplicate_entry_rejected(self):
        self.assertFalse(prepare(request([proposal(),proposal()]))['ready'])
    def test_archive_missing_source_is_preserved(self):
        l=commit(request());r={'log':[LOG[2]],'ledger':l,'entries':[proposal('f2',source='m3',quote=LOG[2]['text'])]};self.assertEqual(len(commit(r)['entries']),2)
    def test_reused_message_id_changed(self):
        l=commit(request());r=request([proposal('f2')]);r['ledger']=l;r['log']=deepcopy(LOG);r['log'][0]['text']+=' changed';self.assertFalse(prepare(r)['ready'])

class Clock(unittest.TestCase):
    def test_pack_budget_and_native_candidate(self):
        p=clock_pack({});self.assertTrue(audit_editor_plan(p['plan'])['ready']);r=p['playbook_request'];r['reviewed']=True;self.assertTrue(build(r)['ready'])
    def test_time_advances_needs(self):
        self.assertEqual(advance({'story_hour':0,'hunger':0,'thirst':0,'fatigue':0},'[ure:hour=4]'),{'story_hour':4,'hunger':8,'thirst':12,'fatigue':4})
    def test_no_replay_or_backwards(self):
        s={'story_hour':4,'hunger':8,'thirst':12,'fatigue':4};self.assertEqual(advance(s,'[ure:hour=4]'),{});self.assertEqual(advance(s,'[ure:hour=2]'),{})
    def test_no_implicit_time(self):
        s={'story_hour':0,'hunger':0,'thirst':0,'fatigue':0};self.assertEqual(advance(s,'We waited four hours.'),{});self.assertEqual(advance(s,'"[ure:hour=4]"'),{})
    def test_clamp_and_absolute_relief(self):
        s={'story_hour':1,'hunger':99,'thirst':99,'fatigue':99};self.assertEqual(advance(s,'[ure:hour=3]'),{'story_hour':3,'hunger':100,'thirst':100,'fatigue':100});self.assertEqual(advance(s,'[ure:hunger=5]'),{'hunger':5})
    def test_reject_bad_state(self):
        self.assertEqual(advance({'story_hour':0,'hunger':-1,'thirst':0,'fatigue':0},'[ure:hour=4]'),{})
    def test_rates_validated(self):
        with self.assertRaises(ValueError):clock_pack({'rates':{'hunger':-1}})
    def test_long_span_bound(self):
        s={'story_hour':0,'hunger':0,'thirst':0,'fatigue':0};self.assertEqual(advance(s,'[ure:hour=169]'),{})
