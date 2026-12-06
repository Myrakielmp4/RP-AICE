import copy, unittest
from test_roster28 import SPEC
from SPAICE_CORE.roster import Roster
from SPAICE_CORE.roster_lua import native_candidate
from SPAICE_CORE.chat_save import pack

ADV={'evolutions':[{'member':1,'id':1,'parent':0,'level':2,'name':'Surveyor'}, {'member':1,'id':2,'parent':0,'level':2,'name':'Engineer'}, {'member':1,'id':3,'parent':1,'level':3,'name':'Senior surveyor'}], 'skills':[{'member':1,'id':1,'stage':0,'level':1,'name':'Observe'},{'member':1,'id':2,'stage':1,'level':2,'name':'Survey'},{'member':1,'id':3,'stage':3,'level':3,'name':'Map'}]}
class AdvancementTests(unittest.TestCase):
    def setUp(self):
        self.spec=dict(copy.deepcopy(SPEC),progression=[0,10,50,999],advancement=copy.deepcopy(ADV));self.r=Roster(self.spec);self.s=self.r.initial()
    def step(self,s,body):return self.r.step(s,f'/ro workshop {s["seq"]+1} {body}')
    def apply(self,s,body):
        u=self.step(s,body);self.assertTrue(u,body);return dict(s,**u)
    def test_path_and_unlocks(self):
        s=self.apply(self.s,'batch hire:1:0,xp:1:10,evolve:1:1');p=self.r.status(s)['people'][0]
        self.assertEqual((p['xp'],p['level'],p['stage']), (10,2,1));self.assertEqual([a['id'] for a in p['skills']],[1,2]);self.assertEqual(p['hp'],10)
        self.assertEqual(self.step(s,'evolve 1 2'),{});self.assertEqual(self.step(s,'evolve 1 3'),{})
        s=self.apply(s,'batch xp:1:40,evolve:1:3');p=self.r.status(s)['people'][0];self.assertEqual([a['id'] for a in p['skills']],[1,2,3]);self.assertEqual(s['xp'],'1:503')
    def test_rollback_and_branch(self):
        self.assertEqual(self.step(self.s,'batch hire:1:0,xp:1:10,evolve:1:3'),{})
        s=self.apply(self.s,'batch hire:1:0,xp:1:50,evolve:1:2');self.assertEqual([a['id'] for a in self.r.status(s)['people'][0]['skills']],[1]);self.assertEqual(self.step(s,'evolve 1 1'),{})
    def test_save_validation(self):
        s=self.apply(self.s,'batch hire:1:0,xp:1:50,evolve:1:1');self.assertEqual(self.r.load(self.r.save(s,'test')),s)
        for ledger in ['1:1','1:103','1:509','1:0501','1:10000','1:501,2:0']:
            bad=dict(s,xp=ledger);self.assertFalse(self.r.valid(bad),ledger)
        old=Roster({k:v for k,v in self.spec.items() if k!='advancement'});self.assertIsNone(old.load(self.r.save(s,'test')))
    def test_catalog_rejections(self):
        for key,value in [('parent',3),('level',4),('member',99),('id',10)]:
            spec=copy.deepcopy(self.spec);spec['advancement']['evolutions'][0][key]=value
            with self.assertRaises(ValueError):Roster(spec)
        for key,value in [('stage',9),('member',99),('level',0)]:
            spec=copy.deepcopy(self.spec);spec['advancement']['skills'][0][key]=value
            with self.assertRaises(ValueError):Roster(spec)
        with self.assertRaises(ValueError):Roster(dict(SPEC,advancement=ADV))
    def test_native(self):
        b=native_candidate(self.r);self.assertTrue(b['ready']);self.assertEqual(len(b['payload']['definition']['variables']),9);self.assertIn('evolve',b['companion_instruction']);self.assertIn('Surveyor',b['companion_instruction'])
    def test_max_transport(self):
        spec={'domain':'max_roster_12345','budget':999999,'members':[{'id':i,'name':f'Member {i}','cost':1,'max_hp':999} for i in range(88,100)],'stations':[{'id':99,'name':'Station','capacity':12}],'equipment':[{'id':i,'name':f'Gear {i}','cost':1,'durability':999,'repair_cost':1} for i in range(84,100)],'progression':[0,999],'advancement':{'evolutions':[{'member':i,'id':9,'parent':0,'level':2,'name':'Advanced'} for i in range(88,100)],'skills':[]}}
        r=Roster(spec);s=r.initial();s.update(seq=999999,maintenance=500000,funds=499971,people=','.join(f'{i}:999:99:{i}' for i in range(88,100)),gear=','.join(f'{i}:999' for i in range(84,100)),xp=','.join(f'{i}:9999' for i in range(88,100)))
        self.assertTrue(r.valid(s));save=r.save(s,'a'*48);self.assertLessEqual(len(save),600);self.assertEqual(r.load(save),s);self.assertEqual(''.join(r.turn(s,'/save '+'a'*48)[k] for k in ('save_a','save_b','save_c')),save)
