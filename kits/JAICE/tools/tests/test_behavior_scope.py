import unittest
from JAICE_CORE.narrative_semantics import audit_formal_narrative, detect_player_agency


def findings(**fields):
    return [f['rule'] for f in audit_formal_narrative(fields)]


class BehaviorScopeTests(unittest.TestCase):
    def test_quoted_rule_not_actual_conflict(self):
        self.assertNotIn('CONTRADICTION_BEHAVIOR', findings(personality='Alice always agrees with {{user}}.', scenario='Bob says "Alice always disagrees with {{user}}."'))
    def test_different_topic_speech_not_conflict(self):
        self.assertNotIn('CONTRADICTION_COMMUNICATION', findings(personality='Alice never talks about work.', scenario='Alice always talks about music.'))
    def test_same_topic_speech_conflict(self):
        self.assertIn('CONTRADICTION_COMMUNICATION', findings(personality='Alice never talks about work.', scenario='Alice always talks about work.'))
    def test_conditional_behavior_not_absolute(self):
        self.assertNotIn('CONTRADICTION_BEHAVIOR', findings(personality='If challenged, Alice always disagrees with {{user}}.', scenario='Alice always agrees with {{user}}.'))
    def test_past_relationship_not_current(self):
        self.assertNotIn('CONTRADICTION_RELATIONSHIP', findings(personality='Alice was already married to {{user}} in a dream.', scenario='Alice has never met {{user}}.'))
    def test_later_actor_pair_is_checked(self):
        self.assertIn('CONTRADICTION_BEHAVIOR', findings(personality='Alice always agrees with {{user}}. Bob always agrees with {{user}}. Casey always agrees with {{user}}.', scenario='Dana always disagrees with {{user}}. Erin always disagrees with {{user}}. Casey always disagrees with {{user}}.'))
    def test_distinct_npc_disclosure_not_tension(self):
        self.assertNotIn('POTENTIAL_BEHAVIOR_TENSION', findings(personality='Alice does not like to talk about her past.', scenario='Bob will reveal his past immediately.'))
    def test_quoted_response_count_not_rule(self):
        self.assertNotIn('RULES_INCOMPATIBLE', findings(personality='Alice says "Always write 4 paragraphs."', scenario='At most 2 paragraphs.'))
    def test_two_counts_same_clause(self):
        self.assertIn('RULES_INCOMPATIBLE', findings(personality='Always write 4 paragraphs; at most 2 paragraphs.'))
    def test_must_write_at_least_is_lower_bound(self):
        self.assertIn('RULES_INCOMPATIBLE', findings(personality='Write at least 4 paragraphs.', scenario='At most 2 paragraphs.'))
    def test_negated_player_action(self):
        self.assertFalse(detect_player_agency('You never speak for the NPC.', 'instructions'))
    def test_negated_opening_action_is_still_imposed(self):
        self.assertTrue(detect_player_agency('You never speak to Alice.', 'opening'))
    def test_coordinated_negative_directive(self):
        self.assertFalse(detect_player_agency('Never write dialogue or narrate {{user}} actions.', 'instructions'))

    def test_global_silence_conflicts_with_specific_speech(self):
        self.assertIn('CONTRADICTION_COMMUNICATION', findings(personality='Alice never speaks.', scenario='Alice always speaks to Bob.'))
    def test_specific_silence_and_general_speech_can_coexist(self):
        self.assertNotIn('CONTRADICTION_COMMUNICATION', findings(personality='Alice never speaks about work.', scenario='Alice always speaks.'))
    def test_sentence_bounds_conflict(self):
        self.assertIn('RULES_INCOMPATIBLE', findings(personality='Write at least 6 sentences.', scenario='At most 4 sentences.'))
    def test_ambiguous_pronouns_not_resolved_across_fields(self):
        self.assertNotIn('CONTRADICTION_BEHAVIOR', findings(personality='She always agrees with {{user}}.', scenario='She always disagrees with {{user}}.'))
    def test_explicit_character_placeholder_conflict(self):
        self.assertIn('CONTRADICTION_BEHAVIOR', findings(personality='{{char}} always agrees with {{user}}.', scenario='{{char}} always disagrees with {{user}}.'))
