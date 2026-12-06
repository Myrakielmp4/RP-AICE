import json
import shutil
import unittest
from pathlib import Path
from JAICE_CORE.simulate import simulate

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = next((ROOT / 'templates/scripts').glob('02_*.js'))
KEY = 'ure_social_v06'

@unittest.skipUnless(shutil.which('node'), 'Node unavailable')
class SocialState(unittest.TestCase):
    def run_social(self, messages, source=None, persist=True):
        r = simulate([{'name':SCRIPT.name,'source':source or SCRIPT.read_text()}], messages, character={'name':'Mira','scenario':'Canon.'}, time_ms=500,persist=persist)
        self.assertTrue(r['success'],r['findings'])
        return [json.loads(t['scenario'].split(f'[[URE::{KEY}::BEGIN]]',1)[1].split(f'[[URE::{KEY}::END]]',1)[0]) for t in r['turns']]

    def test_deliberate_repeat_counts_distinct_events(self):
        p = self.run_social(['/social event Mira -> user | kept_promise']*2)[-1]['b']
        self.assertEqual(p['social_core']['actors']['mira']['relations']['user']['trust'],2)
        self.assertEqual(p['relationship_dynamics']['edges']['mira>user']['trust'],2)
        self.assertAlmostEqual(p['affect']['actors']['mira']['levels']['hope'],1.4)

    def test_new_social_delta_keeps_bond_adjustment(self):
        p = self.run_social(['/social relation Mira -> user | trust | 1','/bond set Mira -> user | trust | 3','/social event Mira -> user | kept_promise'])[-1]['b']
        self.assertEqual(p['relationship_dynamics']['edges']['mira>user']['trust'],4)

    def test_forgotten_knowledge_does_not_reappear(self):
        results=self.run_social(['/social know Mira.bridge | knows | Bridge is closed','/npc forget Mira.bridge']+[f'Quiet moment {i}.' for i in range(20)])
        for p in results[1:]:
            self.assertFalse(any(k['topic']=='bridge' for k in p['b']['social_core']['actors']['mira']['knowledge']))

    def test_repeat_after_forget_is_new_command(self):
        cmd='/social know Mira.bridge | knows | Bridge is closed'
        p=self.run_social([cmd,'/npc forget Mira.bridge',cmd])[-1]['b']
        self.assertEqual(p['social_core']['actors']['mira']['knowledge'][0]['value'],'Bridge is closed')

    def test_cast_presence_persists(self):
        p=self.run_social(['/cast present: Mira, Nora','Quiet.'])[-1]['b']
        self.assertIn('nora',p['group_core']['present'])
        self.assertIn('nora',p['npc_participation']['active'])

    def test_absent_primary_does_not_get_initiative(self):
        p=self.run_social(['/agenda goal Mira | trade | 3 | Open shop','/cast exit Mira','Mira is mentioned.'])[-1]
        self.assertNotIn('mira pursues',p['g'])
        self.assertIn('mira',p['b']['group_core']['absent'])
        self.assertIn('absent',p['g'].lower())

    def test_npc_present_updates_group(self):
        p=self.run_social(['/npc present: Nora','Quiet.'])[-1]['b']['group_core']
        self.assertEqual(p['present'],['nora'])

    def test_cast_register_survives_next_turn(self):
        p=self.run_social(['/cast register Nora: scholar','Quiet.'])[-1]['b']
        self.assertEqual(p['npc_participation']['register']['nora'],'scholar')

    def test_author_goal_not_reopened_each_turn(self):
        src=SCRIPT.read_text().replace('enabled: false,','enabled: true,',1).replace('goals: [','goals: [{actor:"Mira",id:"trade",priority:3,description:"Open shop"},',1)
        p=self.run_social(['/agenda status Mira | trade | completed','Quiet.'],src)[-1]['b']
        self.assertEqual(p['agenda_core']['actors']['mira']['goals']['trade']['status'],'completed')

    def test_author_speaker_override_persists(self):
        src=SCRIPT.read_text().replace('enabled: false,','enabled: true,',1).replace('speakers: [','speakers: [{id:"Mira",register:"common"},',1)
        p=self.run_social(['/language speaker Mira | register | scholar','Quiet.'],src)[-1]['b']
        self.assertEqual(p['language']['speakers']['mira']['register'],'scholar')

    def test_knowledge_preserves_selected_record_text(self):
        text='The bridge is closed until the engineer approves the repairs. ' * 2 + 'Do not use the bridge before inspection.'
        p=self.run_social(['/social know Mira.bridge | knows | '+text])[-1]['b']
        self.assertEqual(p['social_core']['actors']['mira']['knowledge'][0]['value'],text)

    def test_no_persistence_replays_ordered_history(self):
        p=self.run_social(['/social event Mira -> user | kept_promise']*2,persist=False)[-1]['b']
        self.assertEqual(p['social_core']['actors']['mira']['relations']['user']['trust'],2)
