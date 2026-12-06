import copy,json,subprocess,tempfile,unittest
from pathlib import Path
from dynamic_state import simulate
from SPAICE_CORE.confirmed_native import pack,decode

def plan():
    p=json.loads(Path('templates/internal-review/dynamic-state.request.json.example').read_text());p['events']=[];p['actions'].pop('move');p['dynamics']['grids']={};p['dynamics']['positions']={};p['dynamics']['objectives']={};p['effects']={};p['quests']={};p['dynamics']['modifiers']={};p['dynamics']['views']={}
    p['actions']['fail']={'steps':[{'op':'advance','minutes':2},{'op':'resource','id':'wallet','delta':-100}], 'requires':{'all':[],'any':[],'none':[]},'cooldown':0}
    return p

def cmd(b,n,r,a):return f'[rpa:{b["token"]}:{n}:{r}:{a}]'
def lua(b,s,m):
    code=b['playbook_request']['draft']['definition']['rules']['phase_1'][0]['actions'][0]['code']
    # Inputs here are ASCII synthetic strings; JSON string syntax is compatible with Lua for these fixtures.
    src='local state={rpa_state='+json.dumps(s)+'}; local user_message='+json.dumps(m)+'\nlocal function run()\n'+code+'\nend\nlocal r=run(); print(r.rpa_state or "NO_UPDATE")\n'
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'test.lua';f.write_text(src);return subprocess.run(['texlua',str(f)],check=True,text=True,capture_output=True).stdout.strip()

class PackedNative(unittest.TestCase):
    def test_requires_ack(self):
        with self.assertRaises(ValueError):pack(plan())
    def test_single_owner(self):
        b=pack(plan(),public_only=True);self.assertEqual(len(b['portfolio_row']['plan']['variables']),1);self.assertTrue(b['ready']);self.assertFalse(b['native_verified']);self.assertLessEqual(len(b['initial_state']['rpa_state']),200)
    def test_differential(self):
        p=plan();b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];q=copy.deepcopy(p)
        for n,(a,r) in enumerate([('pay',0),('fail',1),('wait',1),('pay',1)],1):
            s=lua(b,s,cmd(b,n,r,a));q['events'].append(dict(id='e'+str(n),revision=r,action=a));expected=simulate(q);observed=decode(p,s);snap=expected['snapshot'];self.assertEqual(observed['revision'],snap['revision']);self.assertEqual(observed['minute'],snap['minute']);self.assertEqual(observed['resources'],{k:v['value'] for k,v in snap['resources'].items()});self.assertEqual(observed['status'],expected['events'][-1]['status'])
    def test_repeated_attempt_and_gap(self):
        b=pack(plan(),public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'pay'));self.assertEqual(lua(b,s,cmd(b,1,0,'pay')),'NO_UPDATE');self.assertEqual(lua(b,s,cmd(b,3,1,'wait')),'NO_UPDATE')
    def test_invalid_state(self):
        b=pack(plan(),public_only=True);self.assertEqual(lua(b,'bad',cmd(b,1,0,'pay')),'NO_UPDATE');self.assertEqual(lua(b,b['initial_state']['rpa_state']+'0',cmd(b,1,0,'pay')),'NO_UPDATE')
    def test_foreign_token(self):
        p=plan();b=pack(p,public_only=True);p['scope']['epoch']='other';other=pack(p,public_only=True);self.assertEqual(lua(b,other['initial_state']['rpa_state'],cmd(b,1,0,'pay')),'NO_UPDATE')
    def test_quoted_command(self):
        b=pack(plan(),public_only=True);self.assertEqual(lua(b,b['initial_state']['rpa_state'],'quote '+cmd(b,1,0,'pay')),'NO_UPDATE')
    def test_reject_spatial_or_quest(self):
        p=plan();p['quests']={'a':[]};
        with self.assertRaises(ValueError):pack(p,public_only=True)
    def test_blocking_tick(self):
        p=plan();p['dynamics']['recurring']['hunger'].update(policy='block',delta=-50);b=pack(p,public_only=True);s=decode(p,lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'wait')));self.assertEqual(s['status'],'blocked');self.assertEqual(s['minute'],0);self.assertEqual(s['attempt'],1)
    def test_no_reset(self):
        b=pack(plan(),public_only=True);self.assertEqual(lua(b,b['initial_state']['rpa_state'],f'[rpa:{b["token"]}:start]'),'NO_UPDATE')
    def test_production_and_conditional_tick(self):
        p=plan();p['actions']['produce']={'steps':[{'op':'produce','inputs':{'food':2},'outputs':{'strength':3}}], 'requires':{'all':[],'any':[],'none':[]},'cooldown':0}
        p['dynamics']['recurring']['hunger']['when']={'resource':'wallet','minimum':7};b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];q=copy.deepcopy(p)
        for n,(a,r) in enumerate([('pay',0),('produce',1),('wait',2)],1):
            s=lua(b,s,cmd(b,n,r,a));q['events'].append(dict(id='e'+str(n),revision=r,action=a));expected=simulate(q)['snapshot'];self.assertEqual(decode(p,s)['resources'],{k:v['value'] for k,v in expected['resources'].items()})
    def test_unknown_action(self):
        b=pack(plan(),public_only=True);self.assertEqual(lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'unknown')),'NO_UPDATE')
    def test_native_candidate_shape(self):
        from SPAICE_CORE.builder import build
        b=pack(plan(),public_only=True);r=build(dict(b['playbook_request'],reviewed=True));self.assertTrue(r['ready'],r['errors']);self.assertFalse(r['native_verified']);self.assertEqual(r['payload']['definition']['status_template'],None)
    def test_tied_recurrence_order(self):
        p=plan();p['dynamics']['recurring']['a']={'first':2,'last':6,'interval':2,'resource':'wallet','delta':-4,'policy':'clamp'};p['dynamics']['recurring']['hunger']['when']={'resource':'wallet','minimum':7};b=pack(p,public_only=True);s=decode(p,lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'wait')));self.assertEqual(s['resources']['food'],10)
    def test_tick_limit_rollback(self):
        p=plan();p['dynamics']['recurring']['hunger'].update(first=1,last=4097,interval=1,delta=-1);p['actions']['wait']['steps'][0]['minutes']=4097;b=pack(p,public_only=True);s=decode(p,lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'wait')));self.assertEqual(s['minute'],0);self.assertEqual(s['status'],'blocked');self.assertEqual(s['resources']['food'],10)
