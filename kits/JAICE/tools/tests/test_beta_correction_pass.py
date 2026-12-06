import unittest
from JAICE_CORE.narrative_semantics import detect_player_agency

class FreeOpeningChoices(unittest.TestCase):
    def test_explicit_free_opening_prompt(self):
        for text in ('Write the opening you want.', 'Describe the opening premise you want in natural language.', 'Describe the opening scene, the mood, and any boundaries you want.'):
            with self.subTest(text=text):
                self.assertFalse(detect_player_agency(text,'opening',legacy=True))
    def test_indirect_unresolved_choice(self):
        self.assertFalse(detect_player_agency('She waited to learn which word {{user}} would choose through action.', 'opening',legacy=True))
    def test_actual_preference_is_not_hidden(self):
        self.assertTrue(detect_player_agency('Describe the opening. You want to leave.', 'opening',legacy=True))
    def test_actual_action_after_choice_prompt(self):
        self.assertTrue(detect_player_agency('Write the opening you want. You enter the room.', 'opening',legacy=True))
    def test_actual_choice_is_not_hidden(self):
        self.assertTrue(detect_player_agency('{{user}} chooses the red door.', 'opening',legacy=True))
    def test_independent_clause_is_not_hidden(self):
        self.assertTrue(detect_player_agency('Describe the opening, you want to leave.', 'opening',legacy=True))
