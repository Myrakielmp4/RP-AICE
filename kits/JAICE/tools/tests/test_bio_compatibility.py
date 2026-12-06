import json
import tempfile
import unittest
from JAICE_CORE.audit import analyze_text
from JAICE_CORE.bot_folders import check_bio, create_bot_directory, read_bot_directory
from JAICE_CORE.workspace import Workspace


def findings(html):
    return analyze_text('02_Bio.html',html)['findings']


def rules(html):
    return {f['rule'] for f in findings(html)}


class BioCompatibility(unittest.TestCase):
    def test_reported_layout_not_rejected(self):
        errors, notes = check_bio('<div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem"><p style="font-family:Inter;line-height:1.6">One</p><p>Two</p></div>')
        self.assertEqual(errors,[])
        self.assertFalse(any('STYLE_UNVERIFIED' in n for n in notes))

    def test_static_data_svg_semicolon(self):
        html='<div style="background-image:url(\'data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%3E%3Crect%20width=%2210%22%20height=%222%22%20fill=%22%23fff%22/%3E%3C/svg%3E\');height:2px"></div>'
        self.assertEqual(check_bio(html)[0],[])
        self.assertIn('BIO_SVG_REVIEW',rules(html))

    def test_stripped_properties_reported(self):
        self.assertTrue({'BIO_STRIPPED_PROPERTY','BIO_Z_INDEX_LITERAL'} <= rules('<p style="position:relative;z-index:2">Text</p>'))
        self.assertTrue(check_bio('<p style="position:relative">Text</p>')[0])

    def test_style_blocks_not_delivery_ready(self):
        self.assertIn('BIO_STRIPPED_TAG',rules('<style>p{color:red}</style><p>Text</p>'))
        self.assertTrue(check_bio('<style>p{color:red}</style><p>Text</p>')[0])

    def test_paragraph_grid_and_viewport_warning(self):
        self.assertTrue({'BIO_GRID_PARAGRAPH','BIO_VIEWPORT_SIZE'} <= rules('<p style="display:grid;width:100vw">Text</p>'))

    def test_font_fallback_and_animation(self):
        self.assertIn('BIO_FONT_UNVERIFIED',rules('<p style="font-family:CustomFont,serif">Text</p>'))
        self.assertNotIn('BIO_FONT_UNVERIFIED',rules('<p style="font-family:Fraunces,Georgia,serif">Text</p>'))
        self.assertIn('BIO_ANIMATION_UNVERIFIED',rules('<p style="animation:spin 2s infinite">Text</p>'))

    def test_literal_not_property(self):
        self.assertNotIn('BIO_STRIPPED_PROPERTY',rules('<p style="content:\'position:fixed\';background-position:center;--position:0">Text</p>'))
        self.assertIn('BIO_Z_INDEX_LITERAL',rules('<p>z-index</p>'))

    def test_unsafe_urls_and_handlers_remain_rejected(self):
        for h in ['<p onclick="foo()">Text</p>','<p style="background:url(javascript:foo)">Text</p>','<p style="background:url(j\\61 vascript:foo)">Text</p>','<iframe src="https://example.org"></iframe>']:
            with self.subTest(h=h):self.assertTrue(check_bio(h)[0])

    def test_no_false_positive_in_comment_or_literal(self):
        self.assertNotIn('BIO_STRIPPED_TAG',rules('<!-- <style>p{color:red}</style> --><p>&lt;style&gt;</p>'))
        self.assertNotIn('BIO_VIEWPORT_SIZE',rules('<p style="content:\'width:100vw\';width:100%;max-width:100%">Text</p>'))

    def test_json_bio_evidence_relative_to_field(self):
        data={'name':'Archivist','personality':'An archivist.','scenario':'A library.','first_mes':'The archivist waits.','bio_html':'<div>Text</div>\n<p style="position:relative">Text</p>'}
        hits=[f for f in analyze_text('bot.json',json.dumps(data))['findings'] if f['rule']=='BIO_STRIPPED_PROPERTY']
        self.assertEqual(len(hits),1)
        self.assertEqual(hits[0]['source_field'],'bio_html')
        self.assertEqual(hits[0]['source_line'],2)
        self.assertIn('position:relative',hits[0]['evidence'])

    def test_folder_creation_preserves_inline_design(self):
        html='<div style="display:flex;flex-wrap:wrap;gap:1rem"><p style="font-family:Inter">An archive.</p></div>'
        with tempfile.TemporaryDirectory() as tmp:
            ws=Workspace(tmp)
            create_bot_directory(ws,'bot.single','bot',{'bio_html':html})
            self.assertEqual(ws.read('bot/02_Bio.html'),html)
            self.assertTrue(read_bot_directory(ws,'bot')['ready'])
