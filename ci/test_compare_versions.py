import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from compare_versions import compare, load_review


class VersionComparisonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = {'templates/card.json': b'{"fields":{"name":"A","voice":"B"}}',
                     'rules/SCORING.md': b'Quality: 10\n', 'core.py': b'pass\n'}

    def kit(self, version, members, root='Example', name='EXAMPLE', manifest=None):
        archive = self.root / f'{name} V {version}.zip'
        payload = dict(members, **{'VERSION.txt': f'V {version}\n'.encode()})
        if manifest is None:
            manifest = ''.join(f'{hashlib.sha256(data).hexdigest()}  {path}\n' for path, data in sorted(payload.items()))
        with zipfile.ZipFile(archive, 'w') as z:
            for path, data in payload.items():
                z.writestr(f'{root}/{path}', data)
            z.writestr(f'{root}/MANIFEST.sha256', manifest)
        return archive, hashlib.sha256(archive.read_bytes()).hexdigest()

    def pair(self, modified=None, **kwargs):
        return (*self.kit('1.0.0', self.base), *self.kit('1.0.1', self.base if modified is None else modified, **kwargs))

    def review(self, report):
        return {'baseline_sha256': report['baseline']['sha256'],
                'candidate_sha256': report['candidate']['sha256'],
                'changes': [{k: row[k] for k in ('path', 'before_sha256', 'after_sha256')} | {'reason': 'Reviewed exact bytes'} for row in report['changes']]}

    def test_detects_removed_even_with_new_valid_manifest(self):
        altered = dict(self.base); del altered['templates/card.json']
        report = compare(*self.pair(altered))
        self.assertEqual(report['status'], 'review_required')
        self.assertEqual(report['summary']['removed'], 1)
        self.assertEqual(next(x for x in report['changes'] if x['path'] == 'templates/card.json')['kind'], 'removed')

    def test_identifies_scoring_and_json_fields(self):
        altered = dict(self.base, **{'rules/SCORING.md': b'Quality: 5\n', 'templates/card.json': b'{"fields":{"name":"A"}}'})
        rows = {x['path']: x for x in compare(*self.pair(altered))['changes']}
        self.assertIn('scoring', rows['rules/SCORING.md']['categories'])
        self.assertEqual(rows['templates/card.json']['json_delta']['examples'], [{'path': '/fields/voice', 'kind': 'removed'}])

    def test_new_file_requires_review(self):
        r = compare(*self.pair(dict(self.base, **{'extra.md': b'new'})))
        self.assertEqual(r['summary']['added'], 1)
        self.assertEqual(r['status'], 'review_required')

    def test_manifest_not_counted_as_content(self):
        r = compare(*self.pair())
        self.assertEqual([x['path'] for x in r['changes']], ['VERSION.txt'])
        self.assertEqual(r['summary']['unchanged'], 3)

    def test_identical_archive_no_review(self):
        a, h = self.kit('1.0.0', self.base)
        self.assertEqual(compare(a,h,a,h)['status'], 'unchanged')

    def test_review_approves_exact_changes(self):
        pair = self.pair(); report = compare(*pair)
        self.assertEqual(compare(*pair, review=self.review(report))['status'], 'reviewed')

    def test_partial_review_not_passed(self):
        pair = self.pair(dict(self.base, **{'extra.md': b'new'})); review = self.review(compare(*pair)); review['changes'].pop()
        self.assertEqual(compare(*pair, review=review)['status'], 'review_required')

    def test_stale_review_archive_refused(self):
        pair = self.pair(); review = self.review(compare(*pair)); review['candidate_sha256'] = '0'*64
        with self.assertRaises(ValueError): compare(*pair, review=review)

    def test_stale_file_digest_refused(self):
        pair = self.pair(); review = self.review(compare(*pair)); review['changes'][0]['after_sha256'] = '0'*64
        with self.assertRaises(ValueError): compare(*pair, review=review)

    def test_unknown_approval_refused(self):
        pair = self.pair(); review = self.review(compare(*pair)); review['changes'][0]['path'] = 'invented'
        with self.assertRaises(ValueError): compare(*pair, review=review)

    def test_duplicate_approval_refused(self):
        pair = self.pair(); review = self.review(compare(*pair)); review['changes'] *= 2
        with self.assertRaises(ValueError): compare(*pair, review=review)

    def test_empty_reason_refused(self):
        pair = self.pair(); review = self.review(compare(*pair)); review['changes'][0]['reason'] = '  '
        with self.assertRaises(ValueError): compare(*pair, review=review)

    def test_external_digest_mismatch_refused(self):
        a, h, b, j = self.pair()
        with self.assertRaises(ValueError): compare(a,h,b,'0'*64)

    def test_different_kit_refused(self):
        with self.assertRaises(ValueError): compare(*self.pair(name='OTHER'))

    def test_changed_root_refused(self):
        with self.assertRaises(ValueError): compare(*self.pair(root='Other'))

    def test_manifest_mismatch_refused(self):
        with self.assertRaises(ValueError): compare(*self.pair(manifest=''))

    def test_exact_rename_reported_not_approved(self):
        altered = dict(self.base); altered['renamed.py'] = altered.pop('core.py')
        r = compare(*self.pair(altered))
        self.assertEqual(r['rename_hints'], [{'from': 'core.py', 'to': 'renamed.py'}])
        self.assertEqual(r['status'], 'review_required')

    def test_invalid_json_diagnostic_not_silently_ignored(self):
        r = compare(*self.pair(dict(self.base, **{'templates/card.json': b'{"a":1,"a":2}'})))
        self.assertEqual(next(x for x in r['changes'] if x['path']=='templates/card.json')['json_delta']['status'], 'unavailable')

    def test_duplicate_review_keys_refused(self):
        p = self.root / 'review.json'; p.write_text('{"changes":[],"changes":[]}', encoding='utf-8')
        with self.assertRaises(ValueError): load_review(p)

    def test_cli_exit_and_json_report(self):
        a,h,b,j = self.pair()
        proc = subprocess.run([sys.executable,str(Path(__file__).with_name('compare_versions.py')),str(a),str(b),'--baseline-sha256',h,'--candidate-sha256',j], capture_output=True,text=True)
        self.assertEqual(proc.returncode,1,proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['status'],'review_required')

    def test_cli_invalid_input_exit(self):
        a,h,b,j = self.pair()
        proc = subprocess.run([sys.executable,str(Path(__file__).with_name('compare_versions.py')),str(a),str(b),'--baseline-sha256',h,'--candidate-sha256','0'*64], capture_output=True,text=True)
        self.assertEqual(proc.returncode,2,proc.stderr)

    def test_json_pointer_escapes(self):
        altered = dict(self.base, **{'templates/card.json': b'{"fields":{"name":"A","voice":"B","a/b~c":1}}'})
        r=compare(*self.pair(altered))
        self.assertEqual(next(x for x in r['changes'] if x['path']=='templates/card.json')['json_delta']['examples'], [{'path':'/fields/a~1b~0c','kind':'added'}])

    def test_numeric_precision_diagnostic(self):
        a, h = self.kit('1.0.0', dict(self.base, **{'data.json': b'{"x":1.0000000000000000000001}'}))
        b, j = self.kit('1.0.1', dict(self.base, **{'data.json': b'{"x":1.0000000000000000000002}'}))
        row = next(x for x in compare(a,h,b,j)['changes'] if x['path'] == 'data.json')
        self.assertEqual(row['json_delta']['examples'], [{'path':'/x','kind':'value_changed'}])

    def test_filename_version_mismatch(self):
        a,h,b,j=self.pair()
        renamed=b.with_name('EXAMPLE V 2.0.0.zip'); b.rename(renamed)
        with self.assertRaises(ValueError): compare(a,h,renamed,j)

    def test_same_version_different_payload_not_unchanged(self):
        a,h=self.kit('1.0.0', self.base)
        old_dir=self.root/'old'; old_dir.mkdir(); old=old_dir/a.name; a.rename(old)
        b,j=self.kit('1.0.0',dict(self.base, **{'core.py':b'changed\n'}))
        self.assertEqual(compare(old,h,b,j)['status'],'review_required')

    def test_json_examples_are_bounded_but_total_count_preserved(self):
        a,h=self.kit('1.0.0',dict(self.base, **{'data.json':b'{}'}))
        b,j=self.kit('1.0.1',dict(self.base, **{'data.json':json.dumps({str(i):i for i in range(110)}).encode()}))
        delta=next(x for x in compare(a,h,b,j)['changes'] if x['path']=='data.json')['json_delta']
        self.assertEqual(delta['counts'],{'added':110}); self.assertEqual(len(delta['examples']),100); self.assertTrue(delta['truncated'])

    def test_cli_reviewed_exit(self):
        a,h,b,j=self.pair(); p=self.root/'review.json'; p.write_text(json.dumps(self.review(compare(a,h,b,j))), encoding='utf-8')
        proc=subprocess.run([sys.executable,str(Path(__file__).with_name('compare_versions.py')),str(a),str(b),'--baseline-sha256',h,'--candidate-sha256',j,'--review',str(p)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['status'],'reviewed')
