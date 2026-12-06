import unittest
from SPAICE_CORE.game_domains import pack,step
from SPAICE_CORE.game_save import validate_profile,check_state
from SPAICE_CORE.builder import build

class GameDomains(unittest.TestCase):
    def init(self,k):return pack(k)['initial_state']
    def test_calendar_rollover(self):
        s=self.init('calendar');s['minute']=1439
        self.assertEqual(step('calendar',s,'[gd:calendar=1:advance:2]'),{'day':2,'minute':1,'seq':1})
    def test_calendar_limit(self):
        s=self.init('calendar');s.update(day=99999,minute=1439)
        self.assertEqual(step('calendar',s,'[gd:calendar=1:advance:1]'),{})
    def test_dice_known(self):
        self.assertEqual(step('dice',self.init('dice'),'[gd:dice=1:roll:2d6+3]'),{'rng':182605794,'result':10,'seq':1})
    def test_dice_replay(self):
        s=self.init('dice');m='[gd:dice=1:roll:1d20]';s.update(step('dice',s,m));self.assertEqual(step('dice',s,m),{})
    def test_dice_bad(self):
        for raw in ['0d6','21d6','1d0','1d101','1d6+1001','1d6+0','1d6x']:
            self.assertEqual(step('dice',self.init('dice'),f'[gd:dice=1:roll:{raw}]'),{})
    def test_inventory(self):
        s=self.init('inventory');s.update(step('inventory',s,'[gd:inventory=1:add:potion:2]'));s.update(step('inventory',s,'[gd:inventory=2:add:apple:3]'))
        self.assertEqual(s['items'],'apple:3,potion:2');s.update(step('inventory',s,'[gd:inventory=3:take:potion:2]'));self.assertEqual(s['items'],'apple:3')
    def test_inventory_overdraw(self):
        self.assertEqual(step('inventory',self.init('inventory'),'[gd:inventory=1:take:apple:1]'),{})
    def test_inventory_malformed(self):
        for value in ['apple:1,apple:2','apple:01','z:1,a:2','apple:0','a:1,','a:1\n','a:1000']:
            s=self.init('inventory');s['items']=value;self.assertEqual(step('inventory',s,'[gd:inventory=1:add:b:1]'),{})
    def test_inventory_overflow(self):
        s=self.init('inventory');s['items']='a:999';self.assertEqual(step('inventory',s,'[gd:inventory=1:add:a:1]'),{})
    def test_isolation(self):
        for k in ['calendar','dice','inventory']:
            self.assertEqual(step(k,self.init(k),'[gd:other=1:advance:1]'),{})
            self.assertEqual(step(k,self.init(k),'quote [gd:calendar=1:advance:1]'),{})
    def test_save_profiles(self):
        for k in ['calendar','dice','inventory']:
            p=pack(k);profile={'game':'test','ruleset':'v1','domains':{k:p['save_fields']}};validate_profile(profile);check_state(profile,{k:p['initial_state']})
    def test_native(self):
        for k in ['calendar','dice','inventory']:
            p=pack(k);self.assertTrue(p['ready']);self.assertFalse(p['native_verified']);r=p['playbook_request'];r['reviewed']=True;self.assertTrue(build(r)['ready'])
    def test_bad_state(self):
        s=self.init('dice');s['rng']=0;self.assertEqual(step('dice',s,'[gd:dice=1:roll:1d6]'),{})
    def test_inventory_full_no_truncation(self):
        s=self.init('inventory');s['items']=','.join(f'a{i:015d}:1' for i in range(10))
        self.assertEqual(len(s['items']),189)
        self.assertEqual(step('inventory',s,'[gd:inventory=1:add:zzzzzzzzzzzzzzzz:1]'),{})
    def test_rps1_rng_resume(self):
        from SPAICE_CORE.chat_save import pack as save,unpack
        keys=['calendar','dice','inventory'];profile={'game':'demo','ruleset':'v1','domains':{k:pack(k)['save_fields'] for k in keys}};state={k:self.init(k) for k in keys}
        state['dice'].update(step('dice',state['dice'],'[gd:dice=1:roll:3d8-1]'))
        state['inventory'].update(step('inventory',state['inventory'],'[gd:inventory=1:add:apple:4]'))
        recovered=unpack(profile,save(profile,state,'checkpoint'))['state']
        self.assertEqual(recovered,state)
        self.assertEqual(step('dice',recovered['dice'],'[gd:dice=2:roll:2d20]'),step('dice',state['dice'],'[gd:dice=2:roll:2d20]'))
    def test_save_portfolio(self):
        from SPAICE_CORE.game_domains import save_portfolio
        from SPAICE_CORE.portfolio import audit_portfolio
        p=save_portfolio();self.assertTrue(audit_portfolio({'playbooks':[b['portfolio_row'] for b in p['packs'].values()]})['ready'])
        for b in p['packs'].values():
            r=b['playbook_request'];r['reviewed']=True;self.assertTrue(build(r)['ready']);self.assertEqual(len(r['draft']['definition']['rules']['phase_1']),3)
