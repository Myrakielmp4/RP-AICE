import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from run_ci import verified_extract, resolve_pinned_kit

class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.archive = self.base / 'test.zip'
        self.out = self.base / 'out'

    def build(self, members, manifest=None):
        if manifest is None:
            manifest = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in members)
        with zipfile.ZipFile(self.archive, 'w') as z:
            for name, data in members:
                z.writestr(name, data)
            z.writestr('MANIFEST.sha256', manifest)
        return hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_valid(self):
        digest = self.build([('payload.txt', b'good')])
        self.assertEqual((verified_extract(self.archive, self.out, digest) / 'payload.txt').read_bytes(), b'good')

    def test_wrong_archive_digest(self):
        self.build([('payload.txt', b'good')])
        with self.assertRaises(ValueError):
            verified_extract(self.archive, self.out, '0' * 64)
        self.assertFalse(self.out.exists())

    def test_resigned_tampered_member(self):
        digest = self.build([('payload.txt', b'bad')], f'{hashlib.sha256(b"good").hexdigest()}  payload.txt\n')
        with self.assertRaises(ValueError):
            verified_extract(self.archive, self.out, digest)
        self.assertFalse(self.out.exists())

    def test_unlisted_member(self):
        digest = self.build([('payload.txt', b'good'), ('extra.txt', b'extra')], f'{hashlib.sha256(b"good").hexdigest()}  payload.txt\n')
        with self.assertRaises(ValueError):
            verified_extract(self.archive, self.out, digest)
        self.assertFalse(self.out.exists())

    def test_traversal(self):
        digest = self.build([('../escape', b'bad')])
        with self.assertRaises(ValueError):
            verified_extract(self.archive, self.out, digest)
        self.assertFalse(self.out.exists())

    def test_duplicate_manifest_row(self):
        row = f'{hashlib.sha256(b"good").hexdigest()}  payload.txt\n'
        digest = self.build([('payload.txt', b'good')], row * 2)
        with self.assertRaises(ValueError):
            verified_extract(self.archive, self.out, digest)
        self.assertFalse(self.out.exists())

class HistoricalLookupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.active = self.repo / 'kits'
        self.history = self.repo / 'archives' / 'kits'
        self.active.mkdir()
        self.history.mkdir(parents=True)
        self.name = 'JAICE V 1.26.3.2026.11.30.zip'
        self.pin = hashlib.sha256(b'old').hexdigest()
    def test_active(self):
        p = self.active / self.name; p.write_bytes(b'old')
        self.assertEqual(resolve_pinned_kit(self.repo, self.name, self.pin), p)
    def test_historical_after_promotion(self):
        p = self.history / self.name; p.write_bytes(b'old')
        (self.active / 'JAICE V 1.26.4.2026.12.01.zip').write_bytes(b'new')
        self.assertEqual(resolve_pinned_kit(self.repo, self.name, self.pin), p)
    def test_wrong_digest(self):
        (self.history / self.name).write_bytes(b'new')
        with self.assertRaises(ValueError):
            resolve_pinned_kit(self.repo, self.name, self.pin)
    def test_corrupt_active_not_hidden_by_archive(self):
        (self.active / self.name).write_bytes(b'bad')
        (self.history / self.name).write_bytes(b'old')
        with self.assertRaises(ValueError):
            resolve_pinned_kit(self.repo, self.name, self.pin)
    def test_missing(self):
        with self.assertRaises(ValueError):
            resolve_pinned_kit(self.repo, self.name, self.pin)
    def test_unsafe_filename(self):
        with self.assertRaises(ValueError):
            resolve_pinned_kit(self.repo, '../' + self.name, self.pin)

if __name__ == '__main__':
    unittest.main()
