import json
import shutil
import subprocess
import unittest
from pathlib import Path
from JAICE_CORE.narrative_semantics import detect_player_agency, audit_formal_narrative
from JAICE_CORE.audit import analyze_text
from JAICE_CORE.dialogue_naturalness import check_dialogue_revision

ROOT = Path(__file__).resolve().parents[2]

def rules(fields):
    return [f['rule'] for f in audit_formal_narrative(fields)]

class NarrativeReview(unittest.TestCase):
    def test_opening_past_tense(self):
        self.assertTrue(detect_player_agency('You took a seat and waited.', 'opening'))
    def test_opening_body_state_severity(self):
        self.assertEqual(detect_player_agency('Your heart races.', 'first_messages[1]')[0]['severity'], 'blocking')
    def test_question_not_assertion(self):
        self.assertFalse(detect_player_agency('Do you remember the key?', 'opening'))
    def test_negated_instruction(self):
        self.assertFalse(detect_player_agency('Never narrate {{user}}’s actions.', 'scenario'))
    def test_sample_code_not_assertion(self):
        self.assertFalse(detect_player_agency('~~~md\nYou walk into the room.\n~~~', 'scenario'))
    def test_different_npcs_not_behavior_conflict(self):
        self.assertNotIn('CONTRADICTION_BEHAVIOR', rules({'personality':'Alice always agrees with {{user}}. Bob always disagrees with {{user}}.'}))
    def test_same_npc_behavior_conflict(self):
        self.assertIn('CONTRADICTION_BEHAVIOR', rules({'personality':'Alice always agrees with {{user}}.', 'scenario':'Alice always disagrees with {{user}}.'}))
    def test_reversed_subject_object_not_duplicate(self):
        self.assertNotIn('NARRATIVE_REDUNDANCY', rules({'personality':'Alice trusts Bob.', 'scenario':'Bob trusts Alice.'}))
    def test_exact_repeat_still_detected(self):
        self.assertIn('NARRATIVE_REDUNDANCY', rules({'personality':'Alice trusts Bob.', 'scenario':'Alice trusts Bob.'}))
    def test_compatible_paragraph_and_sentence_count(self):
        self.assertNotIn('RULES_LIKELY_INCOMPATIBLE', rules({'personality':'Always write 2 paragraphs.', 'scenario':'At most 8 sentences.'}))
    def test_incompatible_exact_counts(self):
        self.assertIn('RULES_INCOMPATIBLE', rules({'personality':'Always write 2 paragraphs.', 'scenario':'Exactly write 4 paragraphs.'}))
    def test_opening_alias_not_ignored(self):
        result=analyze_text('bot.json',json.dumps({'name':'A','personality':'A waits.','scenario':'A room.','first_messages':['A waits.'],'first_mes':'A waits.','initial_message':'You walk away.'}))
        self.assertIn('BOT_PLAYER_AGENCY',[f['rule'] for f in result['findings']])
    def test_same_npc_relationship_conflict(self):
        self.assertIn('CONTRADICTION_RELATIONSHIP', rules({'personality':'Alice is already married to {{user}}.', 'scenario':'Alice has never met {{user}}.'}))
    def test_different_npcs_relationship_not_conflict(self):
        self.assertNotIn('CONTRADICTION_RELATIONSHIP', rules({'personality':'Alice is already married to {{user}}.', 'scenario':'Bob has never met {{user}}.'}))
    def test_example_dialogue_not_global_rule(self):
        self.assertNotIn('RULES_INCOMPATIBLE', rules({'personality':'Always write 2 paragraphs.', 'example_dialogs':'Exactly write 4 paragraphs.'}))
    def test_conditional_counts_not_global_conflict(self):
        self.assertNotIn('RULES_INCOMPATIBLE', rules({'personality':'Always write 4 paragraphs if asked.', 'scenario':'At most 2 paragraphs.'}))
    def test_dialogue_guard_protects_tilde_fences(self):
        self.assertFalse(check_dialogue_revision('~~~\n"Sample"\n~~~','~~~\n"Changed"\n~~~')['ready'])

@unittest.skipUnless(shutil.which('node'), 'Node unavailable')
class MemoryTemplateReview(unittest.TestCase):
    def simulate(self, messages, scenario='Authored scenario.'):
        payload={'scripts':[{'name':'memory.js','source':(ROOT/'templates/scripts/memory.js').read_text()}], 'messages':messages,'character':{'scenario':scenario}}
        p=subprocess.run(['node',str(ROOT/'tools/simulator.cjs')],input=json.dumps(payload),text=True,capture_output=True,check=True)
        result=json.loads(p.stdout)
        self.assertTrue(result['success'],result['findings'])
        return [x['scenario'] for x in result['turns']]
    def test_delimiter_inside_value_does_not_corrupt_scenario(self):
        turns=self.simulate(['/remember clue: [/JAICE_MEMORY_V1]','/forget clue'])
        self.assertEqual(turns[-1],'Authored scenario.')
    def test_malformed_existing_capsule_not_erased(self):
        raw='Authored scenario.\n[JAICE_MEMORY_V1]not JSON[/JAICE_MEMORY_V1]'
        self.assertEqual(self.simulate(['/remember key: value'],raw)[-1],raw)
    def test_existing_large_scenario_not_used_as_arbitrary_cap(self):
        raw='X'*24001
        result=self.simulate(['/remember key: value'],raw)[-1]
        self.assertTrue(result.startswith(raw+'\n[JAICE_MEMORY_V1]'))
    def test_remember_forget_preserves_baseline(self):
        self.assertEqual(self.simulate(['/remember key: value','/forget key'])[-1],'Authored scenario.')
