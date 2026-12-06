import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ('AGENT.md', 'CORE.md', 'PROJECT_INSTRUCTIONS.txt', 'README.md', 'QUICKSTART.md', 'skills/SKILL.md')
REF = re.compile(r'`((?:skills|references|rules|templates)/[A-Za-z0-9_./-]+\.(?:md|json|txt|py))`')

class StartupRouteTests(unittest.TestCase):
    def test_explicit_startup_references_resolve(self):
        missing = []
        for doc in ENTRY:
            if not (ROOT / doc).is_file():
                continue
            for ref in set(REF.findall((ROOT / doc).read_text(encoding='utf-8'))):
                if not (ROOT / ref).is_file():
                    missing.append((doc, ref))
        self.assertEqual(sorted(missing), [])
