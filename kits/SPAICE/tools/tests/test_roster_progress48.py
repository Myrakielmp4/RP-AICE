import copy, unittest
from test_roster28 import SPEC
from SPAICE_CORE.roster import Roster
from SPAICE_CORE.roster_lua import native_candidate
from SPAICE_CORE.chat_save import pack

class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.spec=dict(copy.deepcopy(SPEC), progression=[0,10,50,100])
        self.r=Roster(self.spec);self.s=self.r.initial()
    def act(self,body,s=None):
        s=self.s if s is None else s
        return self.r.step(s,f'/ro workshop {s["seq"]+1} {body}')
    def test_award_and_level(self):
        s=dict(self.s,**self.act('batch hire:1:0,xp:1:50'))
        self.assertEqual(s['xp'],'1:50');self.assertEqual(self.r.status(s)['people'][0]['level'],3)
        self.assertEqual(self.r.status(s)['people'][0]['hp'],10)
        t=dict(s,**self.act('xp 1 999',s));self.assertEqual(t['xp'],'1:100')
        self.assertEqual(self.act('xp 1 1',t),{})
    def test_reject_invalid_and_rollback(self):
        for cmd in ['xp 1 1','batch hire:1:0,xp:2:10','batch hire:1:0,xp:1:0','batch hire:1:0,xp:1:100,xp:1:1']:
            self.assertEqual(self.act(cmd),{},cmd)
        self.assertEqual(self.s,self.r.initial())
    def test_ledger_and_save(self):
        s=dict(self.s,**self.act('batch hire:1:0,hire:2:0,xp:2:10'))
        self.assertEqual(s['xp'],'1:0,2:10')
        save=self.r.save(s,'demo');self.assertEqual(self.r.load(save),s)
        for ledger in ['2:10','1:0,2:101','1:0,3:10','1:00,2:10','2:10,1:0']:
            bad=dict(s,xp=ledger);self.assertFalse(self.r.valid(bad));self.assertIsNone(self.r.load(pack(self.r.profile(),{'workshop':bad},'bad')))
        self.assertIsNone(Roster(SPEC).load(save))
    def test_invalid_thresholds(self):
        for p in [[],[0],[1,2],[0,0],[0,1000],[0,True],[0,2,1],None]:
            with self.assertRaises(ValueError):Roster(dict(SPEC,progression=p))
    def test_native_and_legacy(self):
        b=native_candidate(self.r);self.assertTrue(b['ready']);self.assertEqual(len(b['payload']['definition']['variables']),9)
        self.assertIn('xp',b['companion_instruction']);self.assertIn('0, 10, 50, 100',b['companion_instruction'])
        old=Roster(SPEC);self.assertNotIn('xp',old.initial());self.assertEqual(old.step(old.initial(),'/ro workshop 1 xp 1 10'),{})
    def test_worst_case_transport(self):
        spec={'domain':'max_roster_12345','budget':999999,'members':[{'id':i,'name':f'Member {i}','cost':1,'max_hp':999} for i in range(88,100)],'stations':[{'id':99,'name':'Station','capacity':12}],'equipment':[{'id':i,'name':f'Gear {i}','cost':1,'durability':999,'repair_cost':1} for i in range(84,100)],'progression':[0,999]}
        r=Roster(spec);s=r.initial();s.update(seq=999999,maintenance=500000,funds=499971,people=','.join(f'{i}:999:99:{i}' for i in range(88,100)),gear=','.join(f'{i}:999' for i in range(84,100)),xp=','.join(f'{i}:999' for i in range(88,100)))
        # 12 hires + 16 gear purchases = 28; exact budget balance.
        self.assertTrue(r.valid(s));save=r.save(s,'a'*48);self.assertLessEqual(len(save),600)
        chunks=r.turn(s,'/save '+'a'*48);self.assertEqual(''.join(chunks[k] for k in ('save_a','save_b','save_c')),save)
        self.assertEqual(r.load(save),s);self.assertEqual(len(s['xp']),83)
