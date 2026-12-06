import unittest
from public_layout import render, THEMES

def sample():
    return {'title':'The Last Archive','hook':'A lost letter returns.','sections':{'premise':'A library at night.','player_role':'A visitor may choose how to respond.','warnings':'Grief.'}}

def evidence(mode):
    return {'mode':mode,'current':True,'free':True,'source':'synthetic editor witness'}

class PublicLayoutTests(unittest.TestCase):
    def test_unknown_capability_defaults_to_text(self):
        r=render(sample(),requested='html');self.assertEqual(r['mode'],'text');self.assertEqual(r['status'],'PROVISIONAL')
    def test_html_requires_free_current_evidence(self):
        for key in ('current','free','source'):
            e=evidence('html');e[key]=False
            self.assertEqual(render(sample(),requested='html',evidence=e)['mode'],'text')
    def test_html_escapes_supplied_markup(self):
        d=sample();d['sections']['premise']='<script>alert(1)</script> & hello'
        s=render(d,requested='html',evidence=evidence('html'))['output'];self.assertNotIn('<script>',s);self.assertIn('&lt;script&gt;',s)
    def test_markdown_preserves_literal_markup(self):
        d=sample();d['sections']['premise']='[x](https://evil.example) <img src=x>'
        s=render(d,requested='markdown',evidence=evidence('markdown'))['output'];self.assertIn(r'\[x\]',s);self.assertNotIn('<img',s)
    def test_no_private_unknown_section(self):
        d=sample();d['sections']['hidden_prompt']='secret'
        with self.assertRaises(ValueError):render(d)
    def test_order_and_no_empty_sections(self):
        d=sample();d['sections']['cast']='';s=render(d)['output'];self.assertNotIn('Cast',s);self.assertLess(s.index('Premise'),s.index('Your role'))
    def test_limit_no_silent_truncation(self):
        r=render(sample(),limit=5);self.assertEqual(r['status'],'BLOCKED_LENGTH');self.assertIn('Grief.',r['output'])
    def test_html_downgrades_to_verified_markdown_when_shorter(self):
        d=sample();r=render(d,requested='html',evidence=[evidence('html'),evidence('markdown')],limit=250)
        self.assertEqual(r['mode'],'markdown');self.assertIn(r'Grief\.',r['output'])
    def test_utf16_and_utf8_distinct(self):
        d=sample();d['title']='A 🎭';r=render(d);self.assertGreater(r['counts']['utf16'],r['counts']['codepoints']);self.assertGreater(r['counts']['utf8'],r['counts']['utf16'])
    def test_theme_shapes_and_contrast(self):
        self.assertGreaterEqual(len(THEMES),8)
        a=render(sample(),requested='html',evidence=evidence('html'),theme='cozy');b=render(sample(),requested='html',evidence=evidence('html'),theme='industrial');self.assertNotEqual(a['output'],b['output']);self.assertGreaterEqual(a['contrast_min'],4.5);self.assertGreaterEqual(b['contrast_min'],4.5)
    def test_custom_theme_invalid_rejected(self):
        with self.assertRaises(ValueError):render(sample(),theme={'bg':'red;url(x)'})
    def test_custom_theme_valid(self):
        t={'bg':'#101010','panel':'#202020','text':'#FFFFFF','accent':'#DDDDDD','radius':8,'font':'serif'}
        r=render(sample(),requested='html',evidence=evidence('html'),theme=t);self.assertIn('border-radius:8px',r['output'])
    def test_no_automatic_release_approval(self):
        r=render(sample(),requested='html',evidence=evidence('html'),limit=99999);self.assertFalse(r['native_verified']);self.assertFalse(r['free_release_certified'])
    def test_invalid_budget(self):
        for l in (-1,True,'100'):
            with self.assertRaises(ValueError):render(sample(),limit=l)
    def test_required_fields(self):
        for key in ('title','hook'):
            d=sample();d.pop(key)
            with self.assertRaises(ValueError):render(d)
    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError):render(sample(),requested='javascript')
    def test_low_contrast_rejected(self):
        t={'bg':'#FFFFFF','panel':'#FFFFFF','text':'#EEEEEE','accent':'#DDDDDD','radius':8,'font':'serif'}
        with self.assertRaises(ValueError):render(sample(),theme=t)
    def test_duplicate_hook_removed(self):
        d=sample();d['sections']['premise']=d['hook'];r=render(d);self.assertEqual(r['output'].count(d['hook']),1)
    def test_text_fallback_still_reports_unknown_counter(self):
        r=render(sample());self.assertIsNone(r['limit']);self.assertEqual(r['status'],'PROVISIONAL')
    def test_native_model_fields_never_rendered(self):
        d=sample();d['personality']='private';
        with self.assertRaises(ValueError):render(d)
