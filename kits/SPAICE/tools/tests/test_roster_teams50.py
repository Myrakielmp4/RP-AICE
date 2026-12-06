import copy, unittest
from test_roster28 import SPEC
from test_roster_advancement49 import ADV
from SPAICE_CORE.roster import Roster, EXPORTS
from SPAICE_CORE.roster_lua import native_candidate
from SPAICE_CORE.chat_save import pack

TEAMS=[{'id':1,'name':'Survey','slots':[{'id':1,'name':'Lead'},{'id':2,'name':'Support'}]},{'id':2,'name':'Repair','slots':[{'id':3,'name':'Lead'}]}]
class TeamTests(unittest.TestCase):
    def setUp(self):
        self.spec=dict(copy.deepcopy(SPEC),teams=copy.deepcopy(TEAMS));self.r=Roster(self.spec);self.s=self.r.initial()
    def step(self,s,body):return self.r.step(s,f'/ro workshop {s["seq"]+1} {body}')
    def apply(self,s,body):
        u=self.step(s,body);self.assertTrue(u,body);return dict(s,**u)
    def test_unique_position_and_independent_station(self):
        s=self.apply(self.s,'batch hire:1:0,hire:2:0,assign:1:1,team:1:1,team:2:2')
        self.assertEqual(s['people'],'0101001000102008000002')
        self.assertEqual(self.step(s,'team 2 1'),{});self.assertEqual(self.step(s,'team 2 99'),{})
        p=self.r.status(s)['people'][0];self.assertEqual((p['station'],p['team'],p['slot']),(1,1,1))
        self.assertEqual(self.r.status(s)['teams'][0]['slots'][0]['member'],1)
        self.assertEqual(self.r.status(s)['teams'][1]['slots'][0]['member'],None)
    def test_atomic_swap_and_transfer(self):
        s=self.apply(self.s,'batch hire:1:0,hire:2:0,team:1:1,team:2:2')
        self.assertEqual(self.step(s,'batch team:1:0,team:2:1,team:1:99'),{})
        s=self.apply(s,'batch team:1:0,team:2:1,team:1:2');self.assertEqual([p['slot'] for p in self.r.status(s)['people']],[2,1])
        s=self.apply(s,'team 1 3');self.assertEqual(self.r.status(s)['people'][0]['team'],2)
    def test_zero_hp_and_heal(self):
        s=self.apply(self.s,'batch hire:1:0,team:1:1,assign:1:1,damage:1:10');p=self.r.status(s)['people'][0];self.assertEqual((p['hp'],p['station'],p['slot']),(0,0,0));self.assertEqual(self.step(s,'team 1 1'),{})
        s=self.apply(s,'heal 1 1');self.assertEqual(self.r.status(s)['people'][0]['slot'],0)
    def test_catalog_rejections(self):
        for mutate in [lambda t:t[1]['slots'][0].update(id=1),lambda t:t[1].update(id=1),lambda t:t[0].update(slots=[]),lambda t:t[0]['slots'][0].update(id=True),lambda t:t[0]['slots'][0].update(id=100)]:
            spec=copy.deepcopy(self.spec);mutate(spec['teams']);self.assertRaises(ValueError,Roster,spec)
    def test_save_validation_and_legacy(self):
        s=self.apply(self.s,'batch hire:1:0,hire:2:0,team:1:1,team:2:2');save=self.r.save(s,'test');self.assertEqual(self.r.load(save),s)
        old=Roster(SPEC);self.assertIsNone(old.load(save));self.assertEqual(old.step(old.initial(),'/ro workshop 1 team 1 1'),{})
        for people in ['0101000000102008000001','01000000001','01010000099','0101000000','020080000020101000001','01010000001\n']:
            bad=dict(s,people=people);self.assertFalse(self.r.valid(bad),people);self.assertIsNone(self.r.load(pack(self.r.profile(),{'workshop':bad},'bad')))
    def test_native_and_progression(self):
        r=Roster(dict(self.spec,progression=[0,10,50],advancement=ADV));b=native_candidate(r);self.assertTrue(b['ready']);self.assertEqual(len(b['payload']['definition']['variables']),9);self.assertIn('team MEMBER SLOT',b['companion_instruction']);self.assertIn('Support',b['companion_instruction'])
        s=dict(r.initial(),**r.step(r.initial(),'/ro workshop 1 batch hire:1:0,team:1:1,xp:1:10,evolve:1:1'));self.assertEqual(r.status(s)['people'][0]['stage'],1)
    def test_max_transport(self):
        spec={'domain':'max_roster_12345','budget':999999,'members':[{'id':i,'name':f'Member {i}','cost':1,'max_hp':999} for i in range(88,100)],'stations':[{'id':99,'name':'Station','capacity':12}],'equipment':[{'id':i,'name':f'Gear {i}','cost':1,'durability':999,'repair_cost':1} for i in range(84,100)],'progression':[0,999],'advancement':{'evolutions':[{'member':i,'id':9,'parent':0,'level':2,'name':'Advanced'} for i in range(88,100)],'skills':[]},'teams':[{'id':99,'name':'Team','slots':[{'id':i,'name':f'Position {i}'} for i in range(88,100)]}]}
        r=Roster(spec);s=r.initial();s.update(seq=999999,maintenance=500000,funds=499971,people=''.join(f'{i:02d}99999{i:02d}{i:02d}' for i in range(88,100)),gear=','.join(f'{i}:999' for i in range(84,100)),xp=','.join(f'{i}:9999' for i in range(88,100)))
        self.assertTrue(r.valid(s));save=r.save(s,'a'*48);self.assertLessEqual(len(save),600);self.assertEqual(r.load(save),s);self.assertEqual(''.join(r.turn(s,'/save '+'a'*48)[k] for k in EXPORTS),save)
