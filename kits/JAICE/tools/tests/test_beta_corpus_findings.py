import unittest
from JAICE_CORE.narrative_semantics import detect_player_agency

class CorpusAgency(unittest.TestCase):
    def test_end_before_response_is_a_boundary(self):
        self.assertFalse(detect_player_agency('Stop before {{user}} responds.', 'personality'))
    def test_conditional_npc_reaction_is_not_player_action(self):
        self.assertFalse(detect_player_agency('The guard relaxes when {{user}} speaks softly.', 'personality'))
    def test_explicit_delegation_is_not_control(self):
        self.assertFalse(detect_player_agency('{{user}} decides what to do next.', 'scenario'))
    def test_conversational_idiom(self):
        self.assertFalse(detect_player_agency('Before you ask, the shop is closed.', 'opening'))
    def test_unconditional_action_remains(self):
        self.assertTrue(detect_player_agency('{{user}} decides to leave.', 'opening'))
    def test_elapsed_action_in_opening_remains(self):
        self.assertTrue(detect_player_agency('When you enter, the guard waves.', 'opening'))
    def test_actual_action_after_conditional(self):
        self.assertTrue(detect_player_agency('When the guard speaks, {{user}} nods.', 'personality'))
    def test_past_action_in_opening_remains(self):
        self.assertTrue(detect_player_agency('Before you entered, the guard closed the gate.', 'opening'))

class CorpusSimulation(unittest.TestCase):
    def test_personality_persists_and_is_reported(self):
        from JAICE_CORE.simulate import simulate
        r=simulate([{'name':'x','source':'context.character.personality += "X";'}],['one','two'],character={'personality':'P'},persist=True)
        self.assertEqual([t['personality'] for t in r['turns']],['PX','PXX'])
        self.assertEqual(r['turns'][-1]['personality_bytes'],3)
    def test_personality_reset_is_reported(self):
        from JAICE_CORE.simulate import simulate
        r=simulate([{'name':'x','source':'context.character.personality += "X";'}],['one','two'],character={'personality':'P'},persist=False)
        self.assertEqual([t['personality'] for t in r['turns']],['PX','PX'])
    def test_runtime_exception_has_gate_fields(self):
        from JAICE_CORE.simulate import simulate
        r=simulate([{'name':'x','source':'throw new Error("test");'}],['one'])
        self.assertFalse(r['success'])
        self.assertEqual(r['findings'][0]['severity'],'blocking')
        self.assertEqual(r['findings'][0]['rule'],'SIM_RUNTIME_ERROR')
