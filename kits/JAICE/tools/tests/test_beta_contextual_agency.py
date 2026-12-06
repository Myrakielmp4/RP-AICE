import unittest
from JAICE_CORE.narrative_semantics import detect_player_agency
from JAICE_CORE.audit import narrative, example_agency

class ContextualAgency(unittest.TestCase):
    def test_hypothesis_not_declaration(self):
        self.assertFalse(detect_player_agency('His reading is a hypothesis, not a declaration of what {{user}} feels.', 'opening'))
    def test_explicit_noncontrol(self):
        self.assertFalse(detect_player_agency('She waits without dictating what {{user}} feels.', 'opening'))
    def test_unresolved_discovery(self):
        self.assertFalse(detect_player_agency('She waits, waiting to discover what {{user}} chooses to make of it.', 'opening'))
    def test_free_relative_choice(self):
        self.assertFalse(detect_player_agency('Whatever you choose determines the route.', 'opening'))
    def test_locative_inversion(self):
        self.assertFalse(detect_player_agency('On the desk between Mina and {{user}} sits a letter.', 'opening'))
    def test_pending_response(self):
        self.assertFalse(detect_player_agency('Before {{user}} answers, a bell rings.', 'opening'))
    def test_ooc_scene_selection(self):
        self.assertFalse(detect_player_agency('Out of character. Describe the point at which {{user}} reaches the village.', 'opening'))
    def test_conditional_heading_not_assertion(self):
        self.assertFalse(example_agency({'example_dialogs':'{{char}}: The bell rings.\n# WHEN {{user}} HESITATES\nThe guard waits.'}))
    def test_fenced_speaker_label(self):
        self.assertFalse(narrative('```text\n{{user}}: sample label\n```\nThe guard waits.'))
    def test_actual_actions_remain_detectable(self):
        for s in ('{{user}} sits at the desk.', 'Before {{user}} answered, the guard left.', 'When {{user}} enters, the guard waves.', 'She waits without dictating what {{user}} feels. {{user}} nods.', 'Whatever the guard chooses, {{user}} nods.', 'On the desk is a letter. {{user}} sits on a chair.'):
            with self.subTest(s=s): self.assertTrue(detect_player_agency(s,'opening'))
    def test_actual_opening_speaker(self):
        self.assertTrue(any(x['rule']=='BOT_PLAYER_VOICE_OPENING' for x in narrative('{{user}}: I agree.')))
