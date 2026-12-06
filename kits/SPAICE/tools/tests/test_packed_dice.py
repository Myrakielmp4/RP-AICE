import copy,unittest
from test_confirmed_native import plan,cmd,lua
from SPAICE_CORE.confirmed_native import pack,decode
from dynamic_state import simulate

def diceplan():
    p=plan();p['actions']['roll']={'steps':[{'op':'roll','id':'hit','sides':6}], 'requires':{'all':[],'any':[],'none':[]},'cooldown':0};p['actions']['fail']['steps'].insert(0,{'op':'roll','id':'miss','sides':20});return p
class Dice(unittest.TestCase):
    def test_differential(self):
        p=diceplan();b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];q=copy.deepcopy(p)
        for n,(a,r) in enumerate([('roll',0),('fail',1),('roll',1),('wait',2),('roll',3)],1):
            s=lua(b,s,cmd(b,n,r,a));q['events'].append(dict(id='e'+str(n),revision=r,action=a));expected=simulate(q)['snapshot'];observed=decode(p,s);self.assertEqual(observed['seed'],expected['seed']);self.assertEqual(observed['last_draw'],expected['draws'][-1]['value']);self.assertEqual(observed['revision'],expected['revision']);self.assertEqual(observed['resources'],{k:v['value'] for k,v in expected['resources'].items()})
    def test_initial_and_legacy(self):
        p=diceplan();b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];self.assertTrue(s.startswith('v2|'));self.assertEqual(decode(p,s)['seed'],42);self.assertIsNone(decode(p,s)['last_draw']);self.assertTrue(pack(plan(),public_only=True)['initial_state']['rpa_state'].startswith('v1|'))
    def test_duplicate_draw_rejected(self):
        p=diceplan();p['actions']['roll']['steps']*=2
        with self.assertRaises(ValueError):pack(p,public_only=True)
    def test_corrupt_seed(self):
        p=diceplan();b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];bad=s.rsplit('|',2)[0]+'|0|0';self.assertEqual(lua(b,bad,cmd(b,1,0,'roll')),'NO_UPDATE');self.assertRaises(ValueError,decode,p,bad)
    def test_replay(self):
        p=diceplan();b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'roll'));self.assertEqual(lua(b,s,cmd(b,1,0,'roll')),'NO_UPDATE')
    def test_native_builder(self):
        from SPAICE_CORE.builder import build
        b=pack(diceplan(),public_only=True);r=build(dict(b['playbook_request'],reviewed=True));self.assertTrue(r['ready'],r['errors']);self.assertFalse(r['native_verified'])
    def test_no_commits_cannot_change_balance(self):
        for p in (plan(),diceplan()):
            b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];s=s.replace('|0|0|0|i|','|1|0|0|b|');parts=s.split('|');parts[6]='9,'+parts[6].split(',',1)[1];s='|'.join(parts)
            with self.assertRaises(ValueError):decode(p,s)
            self.assertEqual(lua(b,s,cmd(b,2,0,'wait')),'NO_UPDATE')
    def test_multiple_unique_rolls_and_large_seed(self):
        p=diceplan();p['initial']['seed']=2147483646;p['actions']['roll']['steps']+=[{'op':'roll','id':'second','sides':1000}];b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'roll'));expected=simulate(dict(p,events=[dict(id='e1',action='roll',revision=0)]))['snapshot'];d=decode(p,s);self.assertEqual(d['seed'],expected['seed']);self.assertEqual(d['last_draw'],expected['draws'][-1]['value'])
    def test_bad_last_value(self):
        p=diceplan();b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'roll'));s=s.rsplit('|',1)[0]+'|1001';self.assertRaises(ValueError,decode,p,s);self.assertEqual(lua(b,s,cmd(b,2,1,'roll')),'NO_UPDATE')
