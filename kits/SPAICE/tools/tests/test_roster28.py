import copy, json, unittest
from pathlib import Path
from SPAICE_CORE.roster import Roster
from SPAICE_CORE.roster_lua import native_candidate
from SPAICE_CORE.chat_save import pack

SPEC=json.loads((Path(__file__).resolve().parents[2]/'templates/roster/workshop.request.json').read_text())
class RosterTests(unittest.TestCase):
    def setUp(self): self.r=Roster(copy.deepcopy(SPEC)); self.s=self.r.initial()
    def act(self,op,i,a=0):
        self.s.update(self.r.step(self.s,f'/ro workshop {self.s["seq"]+1} {op} {i} {a}'));return self.s
    def test_hire_cost_is_authoritative(self):
        self.act('hire',1); self.assertEqual(self.s['funds'],80);self.assertEqual(self.s['people'],'1:10:0:0')
    def test_duplicate_and_replay_rejected(self):
        self.act('hire',1);old=self.s.copy();self.act('hire',1);self.assertEqual(self.s,old);self.assertEqual(self.r.step(self.s,'/ro workshop 1 hire 2 0'),{})
    def test_station_capacity(self):
        self.act('hire',1);self.act('hire',2);self.act('assign',1,1);old=self.s.copy();self.act('assign',2,1);self.assertEqual(self.s,old);self.act('assign',2,2);self.assertEqual(self.s['people'],'1:10:1:0,2:8:2:0')
    def test_unique_equipment_and_wear_persist(self):
        self.act('hire',1);self.act('hire',2);self.act('buy',1);self.act('equip',1,1);old=self.s.copy();self.act('equip',2,1);self.assertEqual(self.s,old);self.act('wear',1,3);self.act('equip',1,0);self.act('equip',2,1);self.assertEqual(self.s['gear'],'1:2');self.assertEqual(self.s['people'],'1:10:0:0,2:8:0:1')
    def test_damage_releases_assignment_and_heal_does_not_restore(self):
        self.act('hire',1);self.act('assign',1,1);self.act('damage',1,10);self.assertEqual(self.s['people'],'1:0:0:0');old=self.s.copy();self.act('assign',1,1);self.assertEqual(self.s,old);self.act('heal',1,3);self.assertEqual(self.s['people'],'1:3:0:0')
    def test_repair_consumes_funds_and_restores_item(self):
        self.act('buy',1);self.act('wear',1,5);self.act('repair',1);self.assertEqual(self.s['gear'],'1:5');self.assertEqual(self.s['funds'],87);self.assertEqual(self.s['maintenance'],3)
    def test_broken_gear_cannot_be_equipped(self):
        self.act('hire',1);self.act('buy',1);self.act('wear',1,5);old=self.s.copy();self.act('equip',1,1);self.assertEqual(self.s,old)
    def test_insufficient_budget_no_partial_purchase(self):
        s=copy.deepcopy(SPEC);s['budget']=1;r=Roster(s);self.assertEqual(r.step(r.initial(),'/ro workshop 1 hire 1 0'),{})
    def test_invalid_live_state(self):
        self.act('hire',1);bad=dict(self.s,funds=100);self.assertEqual(self.r.step(bad,'/ro workshop 2 hire 2 0'),{});self.assertFalse(self.r.valid(bad))
    def test_save_and_reject_semantically_invalid_checksummed_save(self):
        self.act('hire',1);self.act('buy',1);self.act('equip',1,1);saved=self.r.save(self.s,'demo');self.assertEqual(self.r.load(saved),self.s)
        bad=dict(self.s,people='1:10:0:2');self.assertIsNone(self.r.load(pack(self.r.profile(),{'workshop':bad},'demo')))
    def test_save_bound_to_catalog(self):
        saved=self.r.save(self.s,'demo');s=copy.deepcopy(SPEC);s['members'][0]['cost']=21;self.assertIsNone(Roster(s).load(saved))
    def test_strict_messages(self):
        for m in ['/ro workshop 01 hire 1 0','/ro workshop 1 hire 1 1','/ro workshop 1 hire 01 0','/ro workshop 1 hire 1 0\n','quoted /ro workshop 1 hire 1 0','/ro other 1 hire 1 0']:
            self.assertEqual(self.r.step(self.s,m),{})
    def test_transient_save_chunks(self):
        patch=self.r.turn(self.s,'/save demo');self.assertEqual(''.join(patch[k] for k in ('save_a','save_b','save_c')),self.r.save(self.s,'demo'));self.s.update(patch);self.assertEqual(self.r.turn(self.s,'hello'),{'save_a':'','save_b':''} if not patch['save_c'] and patch['save_b'] else {k:'' for k in ('save_a','save_b','save_c') if patch[k]})
    def test_native_candidate(self):
        b=native_candidate(self.r);self.assertTrue(b['ready']);d=b['payload']['definition'];self.assertEqual(len(d['variables']),8);self.assertEqual(len(d['rules']['phase_1']),1);self.assertEqual(d['rules']['phase_2'],[])
    def test_invalid_catalogs(self):
        for field in ('members','stations','equipment'):
            s=copy.deepcopy(SPEC);s[field].append(s[field][0]);self.assertRaises(ValueError,Roster,s)
        s=copy.deepcopy(SPEC);s['members'][0]['max_hp']=True;self.assertRaises(ValueError,Roster,s)
