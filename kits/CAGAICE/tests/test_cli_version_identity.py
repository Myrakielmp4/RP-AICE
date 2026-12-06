import json, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
class CLIVersionIdentity(unittest.TestCase):
    def test_cli_version_matches_manifest_header_from_other_cwd(self):
        expected = (ROOT / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ', 1)[1]
        with tempfile.TemporaryDirectory() as d:
            actual = json.loads(subprocess.check_output([sys.executable, str(ROOT / 'tool.py'), 'version'], cwd=d, text=True))
        self.assertEqual(actual['version'], expected)
