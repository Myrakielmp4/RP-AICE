import unittest
from SPAICE_CORE.economy import transact, economy_pack
from SPAICE_CORE.builder import build
from SPAICE_CORE.dependencies import analyze_plan

class Economy(unittest.TestCase):
    def setUp(self): self.state={'balance':100,'transaction_seq':0}
    def test_purchase(self): self.assertEqual(transact(self.state,'[ure:tx=1:debit:35]'),{'balance':65,'transaction_seq':1})
    def test_replay(self): self.assertEqual(transact({'balance':65,'transaction_seq':1},'[ure:tx=1:debit:35]'),{})
    def test_skip(self): self.assertEqual(transact(self.state,'[ure:tx=2:credit:5]'),{})
    def test_insufficient(self): self.assertEqual(transact(self.state,'[ure:tx=1:debit:101]'),{})
    def test_overflow(self): self.assertEqual(transact({'balance':1000000,'transaction_seq':0},'[ure:tx=1:credit:1]'),{})
    def test_invalid_inputs(self):
        for text in ['[ure:tx=1:credit:0]','[ure:tx=1:debit:-1]','[ure:tx=1:credit:1.5]','quote [ure:tx=1:credit:1]','[ure:tx=01:credit:1]','[ure:tx=1:credit:１]']:
            self.assertEqual(transact(self.state,text),{})
        self.assertEqual(transact({'balance':True,'transaction_seq':0},'[ure:tx=1:credit:1]'),{})
    def test_no_mutation(self):
        transact(self.state,'[ure:tx=1:credit:2]');self.assertEqual(self.state,{'balance':100,'transaction_seq':0})
    def test_long_run(self):
        for i in range(1,1001):self.state.update(transact(self.state,f'[ure:tx={i}:credit:1]'))
        self.assertEqual(self.state,{'balance':1100,'transaction_seq':1000})
    def test_pack(self):
        p=economy_pack({'initial_balance':100});self.assertTrue(p['ready']);self.assertTrue(analyze_plan(p['plan'])['ready'])
        req=p['playbook_request'];req['reviewed']=True;self.assertTrue(build(req)['ready'])
    def test_invalid_pack(self):
        for options in ({'initial_balance':True},{'initial_balance':-1},{'unsupported':1}):
            with self.assertRaises(ValueError):economy_pack(options)
    def test_composition(self):
        from SPAICE_CORE.mechanics import compose
        p=compose({'modules':['economy','needs'],'clock':True,'transactions':True,'initial_balance':100})
        self.assertTrue(p['ready']);ids=[v['id'] for v in p['plan']['variables']]
        self.assertEqual(ids.count('balance'),1);self.assertIn('transaction_seq',ids);self.assertNotIn('transaction',ids)
        self.assertNotIn('balance',[c['field'] for c in p['commands']]);self.assertNotIn('transaction_seq',[c['field'] for c in p['commands']]);self.assertIn('tx', [c['field'] for c in p['commands']]);self.assertEqual(len(p['plan']['rules']['before']),1)
        req=p['playbook_request'];req['reviewed']=True;self.assertTrue(build(req)['ready'])
    def test_composition_requires_economy(self):
        from SPAICE_CORE.mechanics import compose
        with self.assertRaises(ValueError):compose({'modules':['needs'],'transactions':True})
    def test_initial_balance_requires_transactions(self):
        from SPAICE_CORE.mechanics import compose
        with self.assertRaises(ValueError):compose({'modules':['economy'],'initial_balance':10})
