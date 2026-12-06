import copy,json,subprocess,unittest
from pathlib import Path
from dynamic_state import simulate
from confirmed_native import build,token

def plan():
    p=json.loads(Path('templates/internal-review/dynamic-state.request.json.example').read_text())
    p['events']=[];p['actions'].pop('move');p['dynamics']['grids']={};p['dynamics']['positions']={}
    p['actions']['combo']={'steps':[{'op':'roll','id':'die','sides':6},{'op':'resource','id':'food','delta':-99}], 'requires':{'all':[],'any':[],'none':[]},'cooldown':0}
    p['actions']['roll']={'steps':[{'op':'roll','id':'die','sides':6}], 'requires':{'all':[],'any':[],'none':[]},'cooldown':0}
    return p

def command(p,seq,revision,action):return f'[rpa:{token(p)}:{seq}:{revision}:{action}]'
def start(p):return f'[rpa:{token(p)}:start]'

def native(p,commands,scenario='Original',last=None):
    source=build(p,public_only=True);messages=[{'is_bot':False,'message':m} if isinstance(m,str) else m for m in commands]
    ctx={'character':{'scenario':scenario,'personality':'untouched'},'chat':{'last_messages':messages,'last_message':last if last is not None else (messages[-1]['message'] if messages else '')}}
    out=subprocess.run(['node','-e','const fs=require("fs"),vm=require("vm"); const p=JSON.parse(fs.readFileSync(0,"utf8")); vm.runInNewContext(p.source,{context:p.context},{timeout:2000}); console.log(JSON.stringify(p.context));'],input=json.dumps({'source':source,'context':ctx}),text=True,capture_output=True,check=True)
    return json.loads(out.stdout)

def cue(out):
    s=out['character']['scenario'];return json.loads(s.split('::BEGIN]]\n')[1].split('\n[[URE::')[0])

class NativeTests(unittest.TestCase):
    def test_requires_ack(self):
        with self.assertRaises(ValueError):build(plan())
    def test_reject_unsupported(self):
        p=plan();p['actions']['move']={'steps':[{'op':'move','dx':1,'dy':0}],'requires':{'all':[],'any':[],'none':[]},'cooldown':0}
        with self.assertRaises(ValueError):build(p,public_only=True)
    def test_reject_nonempty_journal(self):
        p=plan();p['events']=[dict(id='e1',action='pay',revision=0)]
        with self.assertRaises(ValueError):build(p,public_only=True)
    def test_binding_changes(self):
        p=plan();q=copy.deepcopy(p);q['initial']['seed']=99;self.assertNotEqual(token(p),token(q))
    def test_differential(self):
        p=plan();events=[('pay',0),('combo',1),('wait',1),('roll',2),('pay',1)]
        for i in range(len(events)+1):
            commands=[start(p)]+[command(p,j+1,r,a) for j,(a,r) in enumerate(events[:i])]
            c=cue(native(p,commands));q=copy.deepcopy(p);q['events']=[dict(id='e'+str(j+1),action=a,revision=r) for j,(a,r) in enumerate(events[:i])];expected=simulate(q);s=expected['snapshot']
            self.assertEqual(c['revision'],s['revision']);self.assertEqual(c['minute'],s['minute']);self.assertEqual(c['resources'],{k:v['value'] for k,v in s['resources'].items()});self.assertEqual(c['draws'],s['draws']);self.assertEqual(c['status'],expected['events'][-1]['status'] if i else 'initialized')
    def test_repeated_event(self):
        p=plan();m=command(p,1,0,'pay');c=cue(native(p,[start(p),m,m]));self.assertEqual(c['resources']['wallet'],6);self.assertEqual(c['status'],'replayed')
    def test_missing_start(self):
        p=plan();c=cue(native(p,[command(p,1,0,'pay')]));self.assertEqual(c['status'],'unavailable');self.assertNotIn('resources',c)
    def test_gap(self):
        p=plan();c=cue(native(p,[start(p),command(p,2,0,'pay')]));self.assertEqual(c['status'],'unavailable')
    def test_conflicting_repeat(self):
        p=plan();c=cue(native(p,[start(p),command(p,1,0,'pay'),command(p,1,0,'wait')]));self.assertEqual(c['status'],'unavailable')
    def test_ignore_bot(self):
        p=plan();c=cue(native(p,[start(p),{'is_bot':True,'message':command(p,1,0,'pay')},'Hello']));self.assertEqual(c['revision'],0)
    def test_ignore_quoted(self):
        p=plan();c=cue(native(p,[start(p),'I quote '+command(p,1,0,'pay')]));self.assertEqual(c['revision'],0)
    def test_latest_mismatch(self):
        p=plan();c=cue(native(p,[start(p)],last=command(p,1,0,'pay')));self.assertEqual(c['status'],'unavailable')
    def test_no_anchor_no_command(self):
        p=plan();self.assertEqual(native(p,['Hello'])['character']['scenario'],'Original')
    def test_repeated_anchor(self):
        p=plan();c=cue(native(p,[start(p),start(p)]));self.assertEqual(c['status'],'unavailable')
    def test_scenario_replacement(self):
        p=plan();o=native(p,[start(p)]);new=native(p,[start(p),command(p,1,0,'pay')],o['character']['scenario']);self.assertEqual(new['character']['scenario'].count('::BEGIN]]'),1);self.assertTrue(new['character']['scenario'].startswith('Original\n\n'));self.assertEqual(new['character']['personality'],'untouched')
    def test_malformed_owned_marker(self):
        p=plan();o=native(p,[start(p)]);s=o['character']['scenario'].split('::END]]')[0];self.assertEqual(native(p,[start(p)],s)['character']['scenario'],s)
    def test_output_budget(self):
        p=plan();self.assertLess(len(build(p,public_only=True).encode()),400000)

    def test_placeholder_in_scope(self):
        p=plan();p['scope']['world']='/*TOKEN*/';self.assertEqual(cue(native(p,[start(p)]))['revision'],0)
    def test_full_state_differential(self):
        p=plan();a=lambda *steps,cooldown=0:dict(steps=list(steps),requires=dict(all=[],any=[],none=[]),cooldown=cooldown)
        p['actions'].update(init=a(dict(op='flag',id='key'),dict(op='quest',id='start'),dict(op='effect',id='boost',duration=3),dict(op='deadline',id='clock',duration=2),cooldown=5),finish=a(dict(op='require_stat',id='strength',minimum=7),dict(op='resolve',id='end',outcome='success')),produce=a(dict(op='produce',inputs={'food':1},outputs={'strength':1})),clear=a(dict(op='clear_deadline',id='clock')))
        events=[('init',0),('init',1),('finish',1),('produce',2),('wait',3),('clear',4),('finish',5)]
        for i in range(len(events)+1):
            c=cue(native(p,[start(p)]+[command(p,j+1,r,a) for j,(a,r) in enumerate(events[:i])]))
            q=copy.deepcopy(p);q['events']=[dict(id='e'+str(j+1),action=a,revision=r) for j,(a,r) in enumerate(events[:i])];expected=simulate(q);s=expected['snapshot']
            for k in ('revision','minute','flags','quests','failed','effects','deadlines','overdue','cooldowns','effective','draws'):self.assertEqual(c[k],s[k],k)
            self.assertEqual(c['resources'],{k:v['value'] for k,v in s['resources'].items()})
            if i:self.assertEqual(c['status'],expected['events'][-1]['status']);self.assertEqual(c['reason'],expected['events'][-1].get('reason'))
    def test_blocking_recurrence_rolls_back(self):
        p=plan();p['dynamics']['recurring']['hunger'].update(policy='block',delta=-50)
        c=cue(native(p,[start(p),command(p,1,0,'wait')]));self.assertEqual(c['status'],'blocked');self.assertEqual(c['minute'],0);self.assertEqual(c['resources']['food'],10)
    def test_conditional_recurrence(self):
        p=plan();p['dynamics']['recurring']['hunger']['when']={'resource':'wallet','minimum':7};c=cue(native(p,[start(p),command(p,1,0,'pay'),command(p,2,1,'wait')]));self.assertEqual(c['resources']['food'],10)
    def test_unknown_action_does_not_partial_replay(self):
        p=plan();c=cue(native(p,[start(p),command(p,1,0,'pay'),command(p,2,1,'nope')]));self.assertEqual(c['status'],'unavailable');self.assertNotIn('resources',c)
    def test_trailing_newline_is_not_command(self):
        p=plan();c=cue(native(p,[start(p),command(p,1,0,'pay')+'\n']));self.assertEqual(c['status'],'unavailable')
    def test_unknown_speaker(self):
        p=plan();c=cue(native(p,[start(p),{'message':command(p,1,0,'pay')},'Hello']));self.assertEqual(c['status'],'unavailable')
    def test_stale_projection_removed(self):
        p=plan();o=native(p,[start(p),command(p,1,0,'pay')]);c=cue(native(p,['Hello'],o['character']['scenario']));self.assertEqual(c['status'],'unavailable');self.assertNotIn('resources',c)
