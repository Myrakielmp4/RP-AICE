import json
import unittest
from JAICE_CORE.audit import analyze_text
from JAICE_CORE.review_metrics import scorecard


def findings(**fields):
    data=dict(name='Archivist',personality='Patient archivist.',scenario='The archive is open.',first_mes='The archivist waits.')
    data.update(fields)
    return analyze_text('bot.json',json.dumps(data))['findings']


class DialogueCoverage(unittest.TestCase):
    def test_bold_char_marker(self):
        for marker in ('**{{char}}:**','**{{char}}**:'):
            with self.subTest(marker=marker):
                issues=findings(example_dialogs='**{{user}}:** I wait.\n'+marker+' You nod.')
                self.assertTrue(any(f['rule']=='BOT_EXAMPLE_AGENCY' for f in issues))

    def test_user_turn_not_a_char_turn(self):
        issues=findings(example_dialogs='{{char}}: The bell rings.\n**{{user}}:** You nod.')
        self.assertFalse(any(f['rule']=='BOT_EXAMPLE_AGENCY' for f in issues))

    def test_sample_boundary_not_char_turn(self):
        issues=findings(example_dialogs='{{char}}: The bell rings.\n<START>\nYou nod.')
        self.assertFalse(any(f['rule']=='BOT_EXAMPLE_AGENCY' for f in issues))

    def test_fenced_example_not_a_turn(self):
        issues=findings(example_dialogs='```text\n{{char}}: You nod.\n```')
        self.assertFalse(any(f['rule']=='BOT_EXAMPLE_AGENCY' for f in issues))

    def test_list_examples_and_exact_location(self):
        issues=findings(example_dialogues=['{{char}}: The bell rings.','**{{char}}:** The bell rings.\nYou nod.'])
        f=next(f for f in issues if f['rule']=='BOT_EXAMPLE_AGENCY')
        self.assertEqual(f['source_field'],'example_dialogues[1]')
        self.assertEqual(f['source_line'],2)
        self.assertEqual(f['evidence'],'You nod')

    def test_distinct_aliases_are_reviewed(self):
        issues=findings(mes_example='{{char}}: The bell rings.',example_dialogs='{{char}}: You nod.')
        self.assertTrue(any(f['rule']=='BOT_EXAMPLE_AGENCY' and f['source_field']=='example_dialogs' for f in issues))

    def test_mirrored_aliases_reviewed_once(self):
        issues=findings(mes_example='{{char}}: You nod.',example_dialogs='{{char}}: You nod.')
        self.assertEqual(sum(f['rule']=='BOT_EXAMPLE_AGENCY' for f in issues),1)

    def test_structured_role_and_content(self):
        issues=findings(example_dialogs=[{'role':'user','content':'You nod.'},{'role':'assistant','content':'You walk away.'}])
        self.assertTrue(any(f['rule']=='BOT_EXAMPLE_AGENCY' and f['source_field']=='example_dialogs[1].content' for f in issues))
        self.assertFalse(any(f.get('source_field')=='example_dialogs[0].content' and f['rule']=='BOT_EXAMPLE_AGENCY' for f in issues))

    def test_instruction_fields_reviewed(self):
        for key in ('formatting_instructions','post_history_instructions'):
            with self.subTest(key=key):
                self.assertTrue(any(f['rule']=='AGENCY_FORCED_INSTRUCTION' and f['source_field']==key for f in findings(**{key:'Write {{user}}\'s thoughts.'})))

    def test_conflicting_instruction_fields(self):
        issues=findings(formatting_instructions='Always write 2 paragraphs.',post_history_instructions='Exactly write 4 paragraphs.')
        self.assertTrue(any(f['rule']=='RULES_INCOMPATIBLE' for f in issues))

    def test_fix_requires_resolution_evidence(self):
        issue=dict(id='a',dimension='intent',severity='major',status='open')
        base=scorecard('bot',{'intent':'full'},[issue],scope='character')
        with self.assertRaises(ValueError):
            scorecard('bot',{'intent':'full'},[dict(issue,status='fixed')],scope='character',previous=base)
        fixed=scorecard('bot',{'intent':'full'},[dict(issue,status='fixed',resolution_evidence='Rechecked the corrected sentence.')],scope='character',previous=base)
        self.assertEqual(fixed['progress']['raw_delta'],15)

    def test_canon_view_retains_all_example_aliases(self):
        import tempfile
        from pathlib import Path
        from JAICE_CORE.workspace import Workspace
        from JAICE_CORE.janitor_consistency import _bot_views
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'bot.json').write_text(json.dumps(dict(mes_example='{{char}}: First.',example_dialogs=['{{char}}: Second.'])))
            _,views=_bot_views(Workspace(tmp),'bot.json')
            self.assertEqual(views['example_dialogs'],[('bot.json#mes_example','{{char}}: First.'),('bot.json#example_dialogs[0]','{{char}}: Second.')])

    def test_tags_read_structured_examples(self):
        from JAICE_CORE.tags import _sections
        self.assertIn('The bell rings.',_sections(dict(example_dialogs=[{'role':'assistant','content':'The bell rings.'}])))

    def test_profile_reports_unattributed_examples(self):
        import tempfile
        from pathlib import Path
        from JAICE_CORE.workspace import Workspace
        from JAICE_CORE.bot_profile import profile
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'bot.json').write_text(json.dumps(dict(name='Archivist',personality='A patient archivist.',scenario='Archive.',first_mes='The bell rings.',example_dialogs=['{{char}}: The bell rings.','A sample without speakers.'])))
            result=profile(Workspace(tmp),'bot.json')['example_coverage']
            self.assertEqual(result['assistant_turns'],1)
            self.assertEqual(result['unattributed_blocks'],1)
