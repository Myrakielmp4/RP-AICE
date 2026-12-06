import unittest
from pathlib import Path
from html.parser import HTMLParser
from JAICE_CORE.bot_folders import check_bio

ROOT = Path(__file__).resolve().parents[2]

class RootParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth = 0; self.roots = []
    def handle_starttag(self, tag, attrs):
        if self.depth == 0: self.roots.append(tag)
        self.depth += 1
    def handle_endtag(self, tag):
        self.depth -= 1

class BioPublishingTemplates(unittest.TestCase):
    def test_advanced_templates_are_passive_valid_fragments(self):
        for kind in ('single','duo','world'):
            with self.subTest(kind=kind):
                html=(ROOT/'templates'/'bots'/kind/'02_Bio.html').read_text(encoding='utf-8')
                self.assertEqual(check_bio(html), ([], []))
                parser=RootParser(); parser.feed(html)
                self.assertEqual(parser.roots, ['div']); self.assertEqual(parser.depth, 0)
                self.assertIn('flex-wrap:wrap', html)
                self.assertIn('Your role', html)
    def test_workflow_routed_from_operating_instructions(self):
        for file in ('AGENT.md','CORE.md','PROJECT_INSTRUCTIONS.txt'):
            self.assertIn('references/BIO_PUBLISHING.md',(ROOT/file).read_text(encoding='utf-8'))
        guide=(ROOT/'references/BIO_PUBLISHING.md').read_text(encoding='utf-8')
        for phrase in ('https://dezea.cat/publisher','Load unpacked','Publish to JAI','Import HTML from JAI','Firefox'):
            self.assertIn(phrase,guide)
