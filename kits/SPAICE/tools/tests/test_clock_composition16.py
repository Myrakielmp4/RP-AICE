import unittest
from SPAICE_CORE.mechanics import compose
from SPAICE_CORE.builder import build
from SPAICE_CORE.editor_plan import audit_editor_plan

class ClockComposition(unittest.TestCase):
    def test_clock_merges_needs_with_single_script(self):
        r=compose({'modules':['continuity','needs'],'clock':True})
        self.assertTrue(r['ready']);p=r['plan'];ids=[v['id'] for v in p['variables']]
        self.assertEqual(len(ids),8);self.assertEqual(ids.count('hunger'),1);self.assertIn('story_hour',ids)
        self.assertEqual(len(p['rules']['before']),1);self.assertEqual(len(p['lorebooks']),1)
        self.assertIn('state.story_hour',p['rules']['before'][0]['code'])
        self.assertIn('hour',[c['field'] for c in r['commands']]);self.assertNotIn('story_hour',[c['field'] for c in r['commands']])
    def test_clock_simulation_retires_independent_day(self):
        r=compose({'modules':['simulation','needs'],'clock':True});self.assertTrue(r['ready'])
        self.assertNotIn('story_day',[v['id'] for v in r['plan']['variables']]);self.assertIn('condition',[v['id'] for v in r['plan']['variables']])
        self.assertTrue(audit_editor_plan(r['plan'])['ready'])
    def test_requires_needs(self):
        with self.assertRaises(ValueError):compose({'modules':['continuity'],'clock':True})
    def test_invalid_rates(self):
        with self.assertRaises(ValueError):compose({'modules':['needs'],'clock':True,'clock_rates':{'hunger':-1}})
    def test_options_not_silently_ignored(self):
        with self.assertRaises(ValueError):compose({'modules':['needs'],'clock_rates':{'hunger':4}})
    def test_reviewed_candidate(self):
        r=compose({'modules':['continuity','needs'],'clock':True,'clock_rates':{'hunger':7}})
        req=r['playbook_request'];req['reviewed']=True;self.assertTrue(build(req)['ready']);self.assertIn('elapsed*7',r['plan']['rules']['before'][0]['code'])
    def test_budget_enforced(self):
        r=compose({'modules':['continuity','social','narrative','economy','needs'],'clock':True});self.assertFalse(r['ready']);self.assertIsNone(r['playbook_request'])
