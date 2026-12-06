import hashlib
import tempfile
import unittest
from pathlib import Path
from run_kits import verify_kit, check_inventory, compare_manifests, classify, shared_module_inventory, shared_module_report

class DirectoryKitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'KIT'
        self.root.mkdir()
        (self.root / 'VERSION.txt').write_bytes(b'V 0.1.0\n')
        (self.root / 'AGENT.md').write_bytes(b'Example\n')
        (self.root / 'PROJECT_INSTRUCTIONS.txt').write_bytes(b'Instructions\n')
        (self.root / 'README.md').write_bytes(b'Readme\n')
        (self.root / 'tests').mkdir()
        (self.root / 'tests/test_example.py').write_bytes(b'# test\n')
        files = sorted(p for p in self.root.rglob('*') if p.is_file())
        self.manifest = ''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(self.root).as_posix()}\n' for p in files)
        (self.root / 'MANIFEST.sha256').write_bytes(self.manifest.encode())
        self.pin = {'version': 'V 0.1.0', 'members': 6, 'manifest_sha256': hashlib.sha256(self.manifest.encode()).hexdigest()}

    def test_exact_unpacked_kit(self):
        self.assertEqual(len(verify_kit(self.root, self.pin)), 5)

    def test_modified_file_rejected(self):
        (self.root / 'AGENT.md').write_text('changed')
        with self.assertRaises(ValueError):
            verify_kit(self.root, self.pin)

    def test_unlisted_file_rejected(self):
        (self.root / 'unexpected.txt').write_text('extra')
        with self.assertRaises(ValueError):
            verify_kit(self.root, self.pin)

    def test_zip_rejected(self):
        (self.root / 'anything.zip').write_bytes(b'zip')
        with self.assertRaises(ValueError):
            verify_kit(self.root, self.pin)

    def test_wrong_version_rejected(self):
        with self.assertRaises(ValueError):
            verify_kit(self.root, dict(self.pin, version='V 9.0.0'))

    def test_wrong_manifest_pin_rejected(self):
        with self.assertRaises(ValueError):
            verify_kit(self.root, dict(self.pin, manifest_sha256='0'*64))

    def test_symlink_rejected(self):
        (self.root / 'link').symlink_to(self.root / 'AGENT.md')
        with self.assertRaises(ValueError):
            verify_kit(self.root, self.pin)

    def test_inventory_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            check_inventory(self.root.parent, {'OTHER': self.pin})

    def test_compare_classifies_changed_added_removed(self):
        self.assertEqual(compare_manifests({'a':'1','b':'2'}, {'a':'3','c':'4'}), [{'path':'a','before_sha256':'1','after_sha256':'3'}, {'path':'b','before_sha256':'2','after_sha256':None}, {'path':'c','before_sha256':None,'after_sha256':'4'}])


class RegressionResultTests(unittest.TestCase):
    def test_success_without_skips(self):
        self.assertEqual(classify(0, 'Ran 4 tests in 0.1s\n\nOK\n'), ('passed', 4, 0))

    def test_success_with_reported_skips(self):
        self.assertEqual(classify(0, 'Ran 608 tests in 1.553s\n\nOK (skipped=1)\n'), ('passed', 608, 1))

    def test_all_skipped_is_incomplete(self):
        self.assertEqual(classify(0, 'Ran 2 tests in 0.1s\n\nOK (skipped=2)\n'), ('incomplete', 2, 2))

    def test_nonzero_exit_is_failure(self):
        self.assertEqual(classify(1, 'Ran 1260 tests in 3.048s\n\nFAILED (errors=24, skipped=3)\n'), ('failed', 1260, 3))

    def test_no_tests_is_incomplete(self):
        self.assertEqual(classify(0, 'Ran 0 tests in 0.0s\n\nOK\n'), ('incomplete', 0, 0))

    def test_missing_summary_is_incomplete(self):
        self.assertEqual(classify(0, 'Ran 3 tests in 0.1s\n'), ('incomplete', 3, 0))

    def test_expected_failure_not_unqualified_success(self):
        self.assertEqual(classify(0, 'Ran 3 tests in 0.1s\n\nOK (expected failures=1)\n'), ('incomplete', 3, 0))

    def test_skipped_count_cannot_exceed_total(self):
        self.assertEqual(classify(0, 'Ran 2 tests in 0.1s\n\nOK (skipped=3)\n'), ('incomplete', 2, 3))


class SharedModuleInventoryTests(unittest.TestCase):
    def test_identical_and_divergent_variants(self):
        inventory = shared_module_inventory({'A': {'module.py': 'x'}, 'B': {'module.py': 'x'}, 'C': {'module.py': 'y'}, 'D': {}})
        self.assertEqual(inventory, [{'path': 'module.py', 'variants': [{'sha256': 'x', 'kits': ['A', 'B']}, {'sha256': 'y', 'kits': ['C']}], 'absent_from': ['D']}])

    def test_same_bytes_at_different_paths_are_not_equated(self):
        self.assertEqual(shared_module_inventory({'A': {'a.py': 'x'}, 'B': {'b.py': 'x'}}), [])

    def test_non_python_files_excluded(self):
        self.assertEqual(shared_module_inventory({'A': {'README.md': 'x'}, 'B': {'README.md': 'x'}}), [])

    def test_inventory_order_deterministic(self):
        a = {'A': {'z.py': 'x', 'a.py': 'y'}, 'B': {'a.py': 'z', 'z.py': 'x'}}
        self.assertEqual(shared_module_inventory(a), shared_module_inventory(dict(reversed(list(a.items())))))
        self.assertEqual([x['path'] for x in shared_module_inventory(a)], ['a.py', 'z.py'])

    def test_report_verifies_actual_member_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            pins = {}
            for name in ('A', 'B'):
                root = folder / name
                root.mkdir()
                files = {'AGENT.md': b'agent', 'PROJECT_INSTRUCTIONS.txt': b'instructions', 'README.md': b'readme', 'VERSION.txt': b'V 0.1.0\n', 'module.py': b'raise RuntimeError("never execute during inventory")\n'}
                manifest = ''
                for path, data in sorted(files.items()):
                    (root / path).write_bytes(data)
                    manifest += f'{hashlib.sha256(data).hexdigest()}  {path}\n'
                (root / 'MANIFEST.sha256').write_bytes(manifest.encode())
                pins[name] = {'version': 'V 0.1.0', 'members': 6, 'manifest_sha256': hashlib.sha256(manifest.encode()).hexdigest()}
            report = shared_module_report(folder, pins)
            self.assertEqual(report['kits'], ['A', 'B'])
            self.assertEqual(report['shared_paths'][0]['variants'][0]['kits'], ['A', 'B'])
            (folder / 'B' / 'module.py').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                shared_module_report(folder, pins)
