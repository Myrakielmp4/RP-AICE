import json
import tempfile
import unittest
from pathlib import Path
from JAICE_CORE.audit import analyze_text
from JAICE_CORE.bot_profile import profile
from JAICE_CORE.janitor_consistency import opening_matrix
from JAICE_CORE.janitor_review import review_bot
from JAICE_CORE.workspace import Workspace


def bot(**kwargs):
    return dict(name='Archivist', personality='Patient archivist.', scenario='The archive is open.', **kwargs)


def report(data):
    return analyze_text('bot.json',json.dumps(data))


class RealBotShapes(unittest.TestCase):
    def test_labelled_openings_are_text(self):
        r=report(bot(first_messages=[{'title':'Entrance','message':'You nod.'},{'title':'Desk','text':'The archivist waits.'}]))
        self.assertNotIn('BOT_MISSING_FIELD',[f['rule'] for f in r['findings']])
        self.assertNotIn('BOT_TYPE',[f['rule'] for f in r['findings']])
        self.assertTrue(any(f['rule']=='BOT_PLAYER_AGENCY' and f['source_field']=='first_messages[0].message' for f in r['findings']))
    def test_conflicting_text_aliases(self):
        r=report(bot(first_messages=[{'message':'One opening.','text':'Different opening.'}]))
        self.assertTrue(any(f['rule']=='BOT_OPENING_TEXT_CONFLICT' for f in r['findings']))
    def test_malformed_entry_not_ignored(self):
        r=report(bot(first_messages=[{'title':'No message'},'Valid opening.']))
        self.assertTrue(any(f['rule']=='BOT_TYPE' and f['source_field']=='first_messages[0]' for f in r['findings']))
    def test_parallel_primary_alias_conflict(self):
        r=report(bot(first_messages=['One opening.'],first_message='Different opening.'))
        self.assertTrue(any(f['rule']=='BOT_INCONSISTENT_OPENING_ALIAS' for f in r['findings']))
    def test_mirror_is_not_duplicate(self):
        r=report(bot(first_messages=['An opening.'],first_message='An opening.'))
        self.assertFalse(any(f['rule']=='BOT_DUPLICATE_OPENER' for f in r['findings']))
    def test_duplicate_within_list(self):
        r=report(bot(first_messages=['An opening.','An opening.']))
        self.assertTrue(any(f['rule']=='BOT_DUPLICATE_OPENER' for f in r['findings']))
    def test_bio_html_review(self):
        r=report(bot(first_messages=['An opening.'],bio_html='<div id="a" id="b">Hello</div>'))
        self.assertTrue(any(f['source_field']=='bio_html' and f['rule'].startswith('HTML_') for f in r['findings']))
    def test_parallel_labels_length(self):
        r=report(bot(first_messages=['An opening.'],first_message_labels=['A','B']))
        self.assertTrue(any(f['rule']=='BOT_OPENING_METADATA_MISMATCH' for f in r['findings']))
    def test_alternate_and_wrapped_views_agree(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=bot(first_mes='The archivist waits.',alternate_greetings=['The door opens.'])
            Path(tmp,'card.json').write_text(json.dumps({'spec':'chara_card_v2','data':d}))
            ws=Workspace(tmp)
            self.assertEqual(profile(ws,'card.json')['name'],'Archivist')
            self.assertEqual(profile(ws,'card.json')['openers'],2)
            self.assertEqual(opening_matrix(ws,'card.json')['opening_count'],2)
            self.assertEqual(len(review_bot(ws,'card.json')['openings']),2)
    def test_review_labelled_views_agree(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=bot(first_messages=[{'title':'Entrance','message':'The archivist waits.'},{'title':'Desk','text':'The door opens.'}],first_message='The archivist waits.')
            Path(tmp,'card.json').write_text(json.dumps(d))
            ws=Workspace(tmp)
            self.assertEqual(profile(ws,'card.json')['openers'],2)
            self.assertEqual(opening_matrix(ws,'card.json')['opening_count'],2)
            self.assertEqual(len(review_bot(ws,'card.json')['openings']),2)

    def test_tag_review_reads_labelled_and_alternate_openings(self):
        from JAICE_CORE.tags import _sections
        d=bot(first_messages=[{'title':'Entrance','message':'The bells ring.'}],alternate_greetings=['The door opens.'])
        self.assertIn('The bells ring.',_sections(d))
        self.assertIn('The door opens.',_sections(d))
    def test_opening_evidence_uses_field_text(self):
        r=report(bot(first_messages=[{'title':'Entrance','message':'The archivist waits.\nYou nod.'}]))
        f=next(f for f in r['findings'] if f['rule']=='BOT_PLAYER_AGENCY')
        self.assertEqual(f['source_line'],2)
        self.assertIn('You nod',f['evidence'])
