"""Synthetic community-format regression; no native import or execution."""
import copy
import json
import unittest
from tavern_interchange import inspect_json, plan_reuse, compare_readback


def raw(value):
    return json.dumps(value, ensure_ascii=False).encode('utf-8')


def hybrid():
    return {'name': 'Harbor', 'entries': {'7': {
        'uid': 7, 'key': ['harbor'], 'keysecondary': ['tide'],
        'content': 'The harbor opens at low tide.', 'disable': False,
        'order': 100, 'position': 1, 'id': 7, 'keys': ['harbor'],
        'secondary_keys': ['tide'], 'enabled': True, 'priority': 100,
        'insertion_order': 0, 'extensions': {'weight': 100},
    }}}


class CommunityWorldInfoTests(unittest.TestCase):
    def test_consistent_aliases_are_reported(self):
        source = hybrid()
        report = inspect_json(raw(source))
        self.assertEqual(report['format'], 'st-world-info')
        self.assertFalse(report['errors'])
        self.assertEqual(report['book_entries'], 1)
        self.assertEqual(set(report['mirrors']), {
            '/entries/7/id', '/entries/7/keys',
            '/entries/7/secondary_keys', '/entries/7/enabled',
        })
        self.assertFalse(report['native_verified'])

    def assert_conflict(self, alias, value):
        source = hybrid()
        source['entries']['7'][alias] = value
        report = inspect_json(raw(source))
        self.assertTrue(any(f['path'] == '/entries/7/' + alias
                            for f in report['errors']))

    def test_id_conflict(self):
        self.assert_conflict('id', 8)

    def test_primary_conflict(self):
        self.assert_conflict('keys', ['market'])

    def test_secondary_conflict(self):
        self.assert_conflict('secondary_keys', [])

    def test_enabled_conflict(self):
        self.assert_conflict('enabled', False)

    def test_alias_types(self):
        for alias, value in [('id', True), ('id', 7.0), ('keys', 'harbor'),
                             ('secondary_keys', [42]), ('enabled', 1)]:
            with self.subTest(alias=alias, value=value):
                self.assert_conflict(alias, value)

    def test_optional_counterpart_not_invented(self):
        source = hybrid()
        del source['entries']['7']['disable']
        del source['entries']['7']['keysecondary']
        report = inspect_json(raw(source))
        self.assertFalse(report['errors'])
        self.assertNotIn('/entries/7/enabled', report['mirrors'])
        self.assertIn('/entries/7/enabled', report['review_paths'])
        source['entries']['7']['enabled'] = 1
        self.assertTrue(inspect_json(raw(source))['errors'])

    def test_conflict_blocks_reuse_even_with_review_evidence(self):
        source = hybrid()
        source['entries']['7']['enabled'] = False
        payload = raw(source)
        report = inspect_json(payload)
        evidence = {'destination': 'AICharacterCards', 'format': report['format'],
                    'carrier': 'json', 'direction': 'import', 'checked_on': '2026-12-06',
                    'source': 'https://example.test/docs', 'source_sha256': report['raw_sha256'],
                    'reviewed_paths': report['review_paths']}
        plan = plan_reuse(payload, 'AICharacterCards', '2026-12-06', evidence)
        self.assertEqual(plan['status'], 'review_required')
        self.assertIn('Source preflight errors', plan['issues'])

    def test_order_and_priority_not_forced_equal(self):
        source = hybrid()
        source['entries']['7']['priority'] = 20
        source['entries']['7']['insertion_order'] = 3
        report = inspect_json(raw(source))
        self.assertFalse(report['errors'])
        self.assertIn('/entries/7/priority', report['review_paths'])
        self.assertIn('/entries/7/insertion_order', report['review_paths'])

    def test_plain_world_and_readback(self):
        source = hybrid()
        row = source['entries']['7']
        for field in ('id', 'keys', 'secondary_keys', 'enabled'):
            del row[field]
        report = inspect_json(raw(source))
        self.assertFalse(report['errors'])
        self.assertEqual(report['mirrors'], [])
        modified = copy.deepcopy(source)
        modified['entries']['7']['content'] = 'Different.'
        self.assertFalse(compare_readback(raw(source), raw(modified))['equal_data'])

    def test_alias_arrays_preserve_order(self):
        source = hybrid()
        source['entries']['7']['key'] = ['harbor', 'dock']
        source['entries']['7']['keys'] = ['dock', 'harbor']
        self.assertTrue(inspect_json(raw(source))['errors'])
