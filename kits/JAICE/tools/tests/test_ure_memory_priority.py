import json
import shutil
import unittest
from pathlib import Path
from JAICE_CORE.simulate import simulate

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = next((ROOT / 'templates/scripts').glob('01_*.js'))
KEY = 'ure_memory_v06'

def block(key, value):
    return f'[[URE::{key}::BEGIN]]\n{json.dumps(value)}\n[[URE::{key}::END]]'

def packet(scene):
    return json.loads(scene.split(f'[[URE::{KEY}::BEGIN]]', 1)[1].split(f'[[URE::{KEY}::END]]', 1)[0])

@unittest.skipUnless(shutil.which('node'), 'Node unavailable')
class MemoryPriority(unittest.TestCase):
    def run_memory(self, messages, seed='', name='Mira'):
        r = simulate([{'name':SCRIPT.name,'source':SCRIPT.read_text()}], messages, character={'name':name,'scenario':'Canon.\n'+seed}, time_ms=500)
        self.assertTrue(r['success'],r['findings'])
        return [packet(t['scenario']) for t in r['turns']]

    def test_secret_with_neutral_topic_not_promoted(self):
        result = self.run_memory(['/evidence secret nora.route: Blue lantern', 'Nora enters the room.'],name='Nora')[-1]
        self.assertNotIn('Blue lantern',result['g'])
        self.assertNotIn('Blue lantern',str(result['b'].get('retrieval_core',{})))

    def test_private_note_not_in_generic_hint(self):
        result = self.run_memory(['/remember secret.route: Green lantern', 'A quiet room.'],name='user')[-1]
        self.assertNotIn('Green lantern',result['g'])

    def test_note_not_silently_truncated(self):
        text = 'A carefully recorded boundary requires an explicit request before any change. ' * 2 + 'Never assume permission.'
        result = self.run_memory(['/remember boundary.limit: '+text])[-1]
        record = next(n for n in result['b']['memory']['notes'] if n['id']=='m:boundary.limit')
        self.assertEqual(record['text'],text)

    def test_knowledge_keeps_actor_and_stance(self):
        result = self.run_memory(['/knowledge set Mira | bridge | knows | Bridge is closed','The bridge is ahead.'])[-1]
        self.assertRegex(result['g'],r'(?i)mira[^|]{0,100}knows[^|]{0,100}Bridge is closed')

    def test_continuity_report_cannot_override_confirmed_fact(self):
        result = self.run_memory(['/canon object user.key: The key is lost','I have the key.'])[-1]
        fact = next(f for f in result['b']['continuity']['facts'] if f['topic']=='key')
        self.assertEqual(fact['value'],'The key is lost')
        self.assertEqual(fact['certainty'],'confirmed')

    def test_hierarchy_settings_persist(self):
        result = self.run_memory(['/remember fact.route: Cedar road','/memory pin m.m_fact.route','/memory tier m.m_fact.route working','A quiet room.'])[-1]
        h = result['b']['memory_hierarchy']
        self.assertIn('m.m_fact.route',h['pins'])
        self.assertEqual(h['tiers']['m.m_fact.route'],'working')

    def test_confirmed_continuity_keeps_subject(self):
        result = self.run_memory(['/canon location nora.home: Cedar house','Nora is at the gate.'])[-1]
        self.assertRegex(result['g'],r'nora[^|]{0,100}Cedar house')
        self.assertNotIn('world.c.location.nora.home',result['g'])

    def test_open_episode_survives_recent_resolved_episodes(self):
        events=[{'id':'open_one','text':'Unfinished investigation','status':'open','source':'explicit-command','turn':0}]+[{'id':f'closed{i}','text':'Finished task','status':'resolved','source':'explicit-command','turn':0} for i in range(10)]
        result=self.run_memory(['A quiet room.'],block('memory',{'notes':[],'episodes':events}))[-1]
        self.assertIn('open_one',[e['id'] for e in result['b']['memory']['episodes']])

    def test_forgotten_note_does_not_reappear_after_receipt_eviction(self):
        results = self.run_memory(['/remember fact.route: Cedar road','/forget fact.route']+[f'Quiet moment {i}.' for i in range(18)])
        for i, p in enumerate(results[1:],2):
            with self.subTest(turn=i):
                self.assertNotIn('m:fact.route',[n['id'] for n in p['b']['memory']['notes']])
                self.assertNotIn('Cedar road',p['g'])

    def test_deliberate_repeat_after_forget(self):
        result = self.run_memory(['/remember fact.route: Cedar road','/forget fact.route','/remember fact.route: Cedar road'])[-1]
        self.assertIn('m:fact.route',[n['id'] for n in result['b']['memory']['notes']])

    def test_pin_prioritizes_low_ranked_note(self):
        notes=[{'id':'m:boundary.rule'+str(i),'text':f'Boundary {i}','type':'boundary','actor':'user','turn':0} for i in range(9)]
        notes.append({'id':'m:fact.route','text':'Cedar road','type':'fact','actor':'user','turn':0})
        result=self.run_memory(['/memory pin m.m_fact.route'],block('memory',{'notes':notes,'episodes':[]}))[-1]
        self.assertIn('m:fact.route',[n['id'] for n in result['b']['memory']['notes']])

    def test_confirmed_report_of_belief_is_not_canon(self):
        result=self.run_memory(['/evidence belief nora.route: Cedar road'])[-1]
        self.assertIn('belief',result['g'])
        self.assertNotIn('[confirmed/evidence]',result['g'])

    def test_foreign_knower_not_promoted_by_name_mention(self):
        result=self.run_memory(['/knowledge set Nora | bridge | knows | Bridge is closed','Nora enters.'])[-1]
        self.assertNotIn('Bridge is closed',result['g'])
