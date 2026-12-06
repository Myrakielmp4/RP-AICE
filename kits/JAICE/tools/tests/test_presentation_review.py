import tempfile
import unittest
from pathlib import Path
from JAICE_CORE.audit import analyze_text


def rules(filename, text, root=None):
    return [f['rule'] for f in analyze_text(filename, text, root)['findings']]


class PresentationReview(unittest.TestCase):
    def test_duplicate_declaration_counted_once(self):
        self.assertEqual(rules('x.css', 'p{color:red;color:blue}').count('CSS_DUPLICATE_DECLARATION'), 1)

    def test_quoted_external_url_detected(self):
        self.assertIn('CSS_EXTERNAL_ASSET', rules('x.css', 'p{background:url("https://example.com/image.png")}'))

    def test_data_uri_semicolon_not_declaration(self):
        self.assertNotIn('CSS_DECLARATION', rules('x.css', 'p{background:url(data:image/png;base64,AAAA); color:red}'))

    def test_custom_property_case_sensitive(self):
        self.assertNotIn('CSS_DUPLICATE_DECLARATION', rules('x.css', ':root{--Color:red;--color:blue}'))

    def test_unclosed_css_function(self):
        self.assertIn('CSS_DELIMITER', rules('x.css', 'p{width:calc(2px + 3px}'))

    def test_nested_declarations_are_checked(self):
        self.assertIn('CSS_DUPLICATE_DECLARATION', rules('x.css', 'p{color:red; color:blue; &:hover{color:green}}'))

    def test_inline_style_audited(self):
        self.assertIn('CSS_UNSAFE_URL', rules('x.html', '<p style="background:url(javascript:foo)">Hi</p>'))

    def test_inline_style_valid(self):
        self.assertNotIn('CSS_DECLARATION', rules('x.html', '<p style="color:red; padding:2px">Hi</p>'))

    def test_duplicate_html_attribute(self):
        self.assertIn('HTML_DUPLICATE_ATTRIBUTE', rules('x.html', '<a href="#one" href="#two">Hi</a>'))

    def test_empty_markdown_link_does_not_crash(self):
        self.assertIn('MD_EMPTY_LINK', rules('x.md', '[name]( )'))

    def test_inline_code_is_not_a_link(self):
        self.assertNotIn('MD_UNSAFE_URL', rules('x.md', '`[example](javascript:foo)`'))

    def test_fenced_bot_example_is_not_live_opener(self):
        self.assertNotIn('BOT_PLAYER_AGENCY', rules('x.md', '```md\n# First Message\n{{user}} walks into the room.\n```'))

    def test_real_opener_still_checked(self):
        self.assertIn('BOT_PLAYER_AGENCY', rules('x.md', '# First Message\n{{user}} walks into the room.'))

    def test_plain_markdown_code_braces_are_not_html(self):
        self.assertNotIn('HTML_UNCLOSED', rules('x.md', '`<span>`'))

    def test_nested_openers_are_reviewed(self):
        self.assertIn('BOT_PLAYER_AGENCY', rules('x.md', '# First Messages\n## Opening 1\n{{user}} walks into the room.\n# Notes\nOther information.'))

    def test_numbered_opener_is_reviewed(self):
        self.assertIn('BOT_PLAYER_AGENCY', rules('x.md', '# First Message 2\n{{user}} walks into the room.'))

    def test_unrelated_section_is_not_an_opener(self):
        self.assertNotIn('BOT_PLAYER_AGENCY', rules('x.md', '# First Messages\n## Opening 1\nThe archivist waits.\n# Notes\n{{user}} walks into the room.'))

    def test_css_syntax_status_matches_blocking_delimiter(self):
        self.assertFalse(analyze_text('x.css', 'p{width:calc(2px + 3px}')['syntax_ok'])

    def test_json_duplicate_key_invalid_for_delivery(self):
        result=analyze_text('x.json', '{"a": 1, "a": 2}')
        self.assertTrue(any(f['rule']=='JSON_DUPLICATE_KEY' and f['severity']=='blocking' for f in result['findings']))

    def test_css_relative_filename_not_executable(self):
        self.assertNotIn('CSS_UNSAFE_URL', rules('x.css', 'p{background:url("javascript-logo.png")}'))

    def test_css_comment_and_string_not_executable(self):
        self.assertNotIn('CSS_UNSAFE_URL', rules('x.css', '/* url(javascript:foo) */ p{content:"url(javascript:foo)"}'))
