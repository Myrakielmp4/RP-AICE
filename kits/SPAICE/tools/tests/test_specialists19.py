import unittest
from SPAICE_CORE.specialists import catalog, pack, step, replay
from SPAICE_CORE.portfolio import audit_portfolio

class Specialists(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(set(catalog()), {'stats','relations','combat','techniques','tournament','evolution'})
    def test_all_plans_and_ownership(self):
        ps=[pack(k)['portfolio_row'] for k in catalog()]
        self.assertTrue(audit_portfolio({'playbooks':ps})['ready'])
        self.assertTrue(all(len(x['plan']['variables'])<=15 for x in ps))
    def test_bounded_stats(self):
        s=pack('stats')['initial_state'];self.assertEqual(step('stats',s,'[sp:stats=1:train_strength:10]'),{'strength':20,'seq':1})
        self.assertEqual(step('stats',s,'[sp:stats=1:train_strength:100]'),{})
    def test_relation_explicit(self):
        s=pack('relations')['initial_state'];self.assertEqual(step('relations',s,'[sp:relations=1:trust_gain:4]'),{'trust':4,'seq':1})
        self.assertEqual(step('relations',s,'I trust her'),{})
    def test_combat_bounds(self):
        s=pack('combat')['initial_state'];self.assertEqual(step('combat',s,'[sp:combat=1:damage:200]'),{'hp':0,'seq':1})
        self.assertEqual(step('combat',s,'[sp:combat=1:spend:101]'),{})
    def test_technique_only_once(self):
        s=pack('techniques')['initial_state'];d=step('techniques',s,'[sp:techniques=1:learn:1]');self.assertEqual(d,{'slot1':True,'seq':1});s.update(d)
        self.assertEqual(step('techniques',s,'[sp:techniques=2:learn:1]'),{})
        self.assertEqual(step('techniques',s,'[sp:techniques=2:learn:7]'),{})
    def test_tournament_terminal(self):
        s=pack('tournament')['initial_state'];s.update(step('tournament',s,'[sp:tournament=1:loss:1]'));self.assertEqual(s['eliminated'],True)
        self.assertEqual(step('tournament',s,'[sp:tournament=2:win:1]'),{})
    def test_evolution_explicit(self):
        s=pack('evolution')['initial_state'];self.assertEqual(step('evolution',s,'[sp:evolution=1:advance:2]'),{})
        self.assertEqual(step('evolution',s,'[sp:evolution=1:advance:1]'),{'stage':1,'seq':1})
    def test_replay_and_noncanonical(self):
        s=pack('stats')['initial_state'];s.update(step('stats',s,'[sp:stats=1:train_strength:3]'))
        for msg in ('[sp:stats=1:train_strength:3]','[sp:stats=3:train_strength:3]','quote [sp:stats=2:train_strength:3]','[sp:stats=02:train_strength:3]','[sp:stats=2:train_strength:0]'):
            self.assertEqual(step('stats',s,msg),{})
    def test_isolation(self):
        r=replay({'domains':['stats','relations','combat'],'messages':['[sp:relations=1:trust_gain:7]','[sp:stats=1:train_strength:3]','[sp:relations=1:trust_gain:7]']})
        self.assertEqual(r['states']['relations']['trust'],7);self.assertEqual(r['states']['stats']['strength'],13);self.assertEqual(r['states']['combat'],pack('combat')['initial_state']);self.assertFalse(r['native_verified'])
    def test_invalid_state(self):
        s=pack('stats')['initial_state'];s['strength']=True;self.assertEqual(step('stats',s,'[sp:stats=1:train_strength:1]'),{})
    def test_bad_replay_domains(self):
        with self.assertRaises(ValueError):replay({'domains':['stats','stats'],'messages':[]})
    def test_independent_copy(self):
        p=pack('stats');p['initial_state']['strength']=0;self.assertEqual(pack('stats')['initial_state']['strength'],10)
    def test_all_candidate_builds(self):
        from SPAICE_CORE.builder import build
        for key in catalog():
            p=pack(key)
            for req in (p['playbook_request'],p['lorebook_request']):
                req['reviewed']=True
                with self.subTest(key=key,name=req['draft']['name']):self.assertTrue(build(req)['ready'],build(req))
    def test_chapter_isolation(self):
        r=replay({'domains':['combat','relations'],'messages':['[sp:combat=1:damage:100]']})
        self.assertTrue(r['availability']['combat']['combat/zero_hp']);self.assertFalse(r['availability']['relations']['relations/established_trust'])
    def test_long_isolated_replay(self):
        r=replay({'domains':catalog(),'messages':[f'[sp:relations={i}:{"trust_gain" if i%2 else "trust_loss"}:1]' for i in range(1,1001)]})
        self.assertEqual(r['states']['relations'],{'trust':0,'affinity':0,'seq':1000})
        for k in catalog():
            if k!='relations':self.assertEqual(r['states'][k],pack(k)['initial_state'])
