import hashlib
import tempfile
import unittest
from pathlib import Path
from run_kits import git_digest, check_inventory, classify

class KitRunnerTests(unittest.TestCase):
    def test_digest_includes_git_header(self):
        self.assertEqual(git_digest(b'abc'), hashlib.sha256(b'blob 3\0abc').hexdigest())

    def test_missing_kit(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                check_inventory(Path(d), {'A.zip':'0'*64})

    def test_untracked_kit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'A.zip').touch(); (p/'B.zip').touch()
            with self.assertRaises(ValueError):
                check_inventory(p, {'A.zip':'0'*64})

    def test_complete_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'A.zip').touch()
            check_inventory(p, {'A.zip':'0'*64})

    def test_empty_suite_fails_closed(self):
        self.assertEqual(classify(0, 'Ran 0 tests in 0.000s\n\nOK\n')[0], 'incomplete')

    def test_skip_not_counted_as_success(self):
        self.assertEqual(classify(0, 'Ran 12 tests in 0.200s\n\nOK (skipped=1)\n')[0], 'incomplete')

    def test_failed_suite(self):
        self.assertEqual(classify(1, 'Ran 12 tests in 0.200s\n\nFAILED (failures=1)\n'), ('failed',12))

    def test_successful_suite(self):
        self.assertEqual(classify(0, 'Ran 12 tests in 0.200s\n\nOK\n'), ('passed',12))

    def test_missing_summary(self):
        self.assertEqual(classify(0, 'unexpected output'), ('incomplete',0))
