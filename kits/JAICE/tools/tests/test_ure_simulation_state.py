import json, shutil, subprocess, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SCRIPT=next((ROOT/'templates/scripts').glob('04_*.js'))
KEY='ure_simulation_v06'

@unittest.skipUnless(shutil.which('node'),'Node unavailable')
class SimulationState(unittest.TestCase):
    def run_commands(self,*commands,scenario='Canon.'):
        js='''const fs=require('fs'),vm=require('vm');const r=JSON.parse(fs.readFileSync(0,'utf8'));const character={scenario:r.scenario,name:'Mira'};const history=[];const result=[];for(const text of r.commands){history.push({role:'user',content:text});const chat={last_message:text,last_messages:history.slice(),message_count:history.length};vm.runInNewContext(r.src,{context:{character,chat}},{timeout:1000});result.push(character.scenario);}console.log(JSON.stringify(result));'''
        p=subprocess.run(['node','-e',js],input=json.dumps(dict(src=SCRIPT.read_text(),scenario=scenario,commands=commands)),text=True,capture_output=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        return [json.loads(s.split(f'[[URE::{KEY}::BEGIN]]')[1].split(f'[[URE::{KEY}::END]]')[0]) for s in json.loads(p.stdout)]
    def test_repeat_advance(self):
        p=self.run_commands('/worldsim time: day 1 23:00','/worldsim advance: 2 hours','/worldsim advance: 2 hours')[-1]['b']['world_sim']['scene'];self.assertEqual((p['day'],p['minute']),(2,180))
    def test_initial_resource_cap(self):
        p=self.run_commands('/worldsim resource add Mira | wood | 99999')[-1]['b']['world_sim'];self.assertEqual(p['resources'][0]['quantity'],9999)
    def test_repeat_resources(self):
        p=self.run_commands('/worldsim resource add Mira | wood | 3','/worldsim resource add Mira | wood | 3')[-1]['b']['world_sim'];self.assertEqual(p['resources'][0]['quantity'],6)
    def test_no_replay_after_reset(self):
        p=self.run_commands('/worldsim resource add Mira | wood | 3','/worldsim reset',*['Continue '+str(i) for i in range(16)])[-1]['b']['world_sim'];self.assertFalse(p.get('resources'))
    def test_position_retained(self):
        p=self.run_commands('/worldsim position Mira: library','Continue.')[-1]['b']['world_sim'];self.assertEqual(p['positions']['mira'],'library')
    def test_schedule_retained(self):
        p=self.run_commands('/worldsim schedule meeting | day 3 10:00 | Council meeting','Continue.')[-1]['b']['world_sim'];self.assertEqual(p['schedule'][0]['id'],'meeting')
    def test_reputation_retained(self):
        p=self.run_commands('/society reputation Mira | guild | 3','Continue.')[-1]['b']['society_economy'];self.assertEqual(p['reputations']['mira']['guild']['value'],3)
    def test_physics_settings_retained(self):
        p=self.run_commands('/physics config gravity_relative: 0.5','Continue.')[-1]['b']['physical_core'];self.assertEqual(p['config']['gravity_relative'],0.5)
    def test_uppercase_remove(self):
        p=self.run_commands('/worldsim resource add Mira | wood | 5','/worldsim resource REMOVE Mira | wood | 2')[-1]['b']['world_sim'];self.assertEqual(p['resources'][0]['quantity'],3)
    def test_shutdown(self):
        p=self.run_commands('Hello.',scenario='Canon.\nSIMULATION_MODE: off')[-1];self.assertEqual(p['b']['world_adaptation']['mode'],'off');self.assertEqual(p['g'],'')
    def test_repeat_transfer(self):
        p=self.run_commands('/economy set Mira | gold | 10','/economy set Nora | gold | 0','/economy transfer Mira -> Nora | gold | 2','/economy transfer Mira -> Nora | gold | 2')[-1]['b']['society_economy'];self.assertEqual(p['balances'],{'mira':{'gold':6},'nora':{'gold':4}})
    def test_unknown_recipient_balance(self):
        p=self.run_commands('/economy set Mira | gold | 10','/economy transfer Mira -> Nora | gold | 2')[-1]['b']['society_economy'];self.assertEqual(p['balances']['mira']['gold'],10);self.assertNotIn('nora',p['balances'])
    def test_gameplay_check_retains_complete_record(self):
        p=self.run_commands('/gameplay check climbing | dc 15 | roll 12 | bonus 3')[-1]['b']['gameplay_checks']['last'];self.assertEqual((p['total'],p['verdict'],p['storyOutcome']),(15,'success','unresolved'))
