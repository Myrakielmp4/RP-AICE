import unittest, copy
from test_roster28 import SPEC
from SPAICE_CORE.roster import Roster
from SPAICE_CORE.roster_lua import native_candidate

class RosterBatchTests(unittest.TestCase):
    def setUp(self):
        self.r=Roster(copy.deepcopy(SPEC));self.s=self.r.initial()
    def batch(self,body,seq=1,s=None):
        return self.r.step(self.s if s is None else s,f'/ro workshop {seq} batch {body}')
    def test_commit_once(self):
        u=self.batch('hire:1:0,buy:1:0,equip:1:1,assign:1:1')
        t=dict(self.s,**u)
        self.assertEqual(t['seq'],1);self.assertEqual(t['funds'],70);self.assertEqual(t['people'],'1:10:1:1');self.assertEqual(t['gear'],'1:5')
        self.assertEqual(self.batch('hire:2:0',s=t),{})
        self.assertEqual(self.r.load(self.r.save(t,'batch')),t)
        self.assertEqual(self.s,self.r.initial())
    def test_rollback(self):
        for body in ['hire:1:0,hire:1:0','hire:1:0,hire:2:0,assign:1:1,assign:2:1','buy:1:0,equip:1:1','hire:1:0,damage:1:0','hire:1:0,hire:02:0','hire:1:0,','hire:1:0,,buy:1:0']:
            self.assertEqual(self.batch(body),{},body)
    def test_limit_and_syntax(self):
        for body in ['hire:1:0\n','hire:1:0, buy:1:0','hire:1:00','hire:1:0,'+'heal:1:1,'*7+'damage:1:1']:
            self.assertEqual(self.batch(body),{})
        self.assertEqual(self.batch('hire:1:0',seq=2),{})
    def test_final_sequence(self):
        s=dict(self.s,seq=999998)
        t=dict(s,**self.batch('hire:1:0,buy:1:0',999999,s))
        self.assertEqual(t['seq'],999999);self.assertEqual(t['funds'],70)
        self.assertEqual(self.batch('hire:2:0',1000000,t),{})
    def test_budget_failure_and_ordered_transfer(self):
        self.assertEqual(self.batch('hire:1:0,hire:2:0,hire:3:0,buy:3:0,buy:1:0,buy:2:0'),{})
        s=dict(self.s,**self.batch('hire:1:0,hire:2:0,buy:1:0,equip:1:1,assign:1:1'))
        self.assertEqual(self.batch('equip:2:1,equip:1:0',2,s),{})
        t=dict(s,**self.batch('equip:1:0,equip:2:1,assign:1:0,assign:2:1',2,s))
        self.assertEqual(t['people'],'1:10:0:0,2:8:1:1');self.assertEqual(t['seq'],2)
    def test_expired_export_and_load(self):
        s=dict(self.s,**self.r.turn(self.s,'/save demo'))
        u=self.r.turn(s,'/ro workshop 1 batch hire:1:0,buy:1:0')
        self.assertEqual(u['save_a'],'');t=dict(s,**u)
        self.assertEqual(self.r.load(self.r.save(t,'batch')),{k:t[k] for k in self.s})
    def test_native_budget(self):
        b=native_candidate(self.r);self.assertTrue(b['ready']);self.assertEqual(len(b['payload']['definition']['variables']),8)
        self.assertIn('batch',b['companion_instruction'])
