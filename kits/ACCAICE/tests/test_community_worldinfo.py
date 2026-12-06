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


class LoreScopeTests(unittest.TestCase):
    def inventory(self, sources):
        from tavern_interchange import lore_inventory
        return lore_inventory({name: raw(value) for name, value in sources.items()})

    def test_hybrid_is_counted_once(self):
        source = hybrid()
        source['entries']['7'].update(content='Café', constant=True)
        r = self.inventory({'A': source})
        self.assertEqual(r['totals']['inventory'], {'entries': 1, 'characters': 4, 'utf8_bytes': 5})
        self.assertEqual(r['totals']['enabled_constant'], r['totals']['inventory'])
        self.assertEqual(r['books'][0]['format'], 'st-world-info')
        self.assertIsNone(r['token_count'])
        self.assertIsNone(r['activation'])
        self.assertFalse(r['native_verified'])

    def test_missing_native_flags_are_unknown_even_with_alias(self):
        source = hybrid()
        del source['entries']['7']['disable']
        source['entries']['7']['constant'] = True
        r = self.inventory({'A': source})
        self.assertEqual(r['totals']['enablement_unknown']['entries'], 1)
        self.assertEqual(r['totals']['enabled_constant']['entries'], 0)

    def test_partition(self):
        source = hybrid(); entry = source['entries']['7']
        entry['content'] = 'a'; entry['constant'] = False
        for i, patch in [(8, {'disable': True, 'enabled': False}), (9, {'constant': True}), (10, {})]:
            row = copy.deepcopy(entry); row.update(uid=i, id=i, **patch)
            if i == 10: del row['constant']
            source['entries'][str(i)] = row
        r = self.inventory({'A': source})['totals']
        for k in ('enabled_nonconstant', 'disabled', 'enabled_constant', 'enabled_constant_unknown'):
            self.assertEqual(r[k]['entries'], 1)
        self.assertEqual(r['inventory']['entries'], 4)

    def test_cross_book_keys_exact_and_duplicate_text_not_removed(self):
        a, b = hybrid(), hybrid()
        a['entries']['7'].update(key=['harbor', 'harbor', 'Harbor', '/x/i', '{{user}}'], keys=['harbor', 'harbor', 'Harbor', '/x/i', '{{user}}'])
        b['entries']['7'].update(key=['harbor', '/x/i', '{{user}}'], keys=['harbor', '/x/i', '{{user}}'])
        r = self.inventory({'A': a, 'B': b})
        self.assertEqual(r['totals']['inventory']['entries'], 2)
        self.assertEqual([x['key'] for x in r['shared_literal_keys']], ['harbor'])
        self.assertEqual([(x['book'], x['path']) for x in r['shared_literal_keys'][0]['occurrences']], [('A', '/entries/7'), ('B', '/entries/7')])
        self.assertEqual(len(r['duplicate_content']), 1)
        self.assertEqual(len(r['duplicate_content'][0]['occurrences']), 2)

    def test_supported_carriers(self):
        from test_tavern_interchange import card, book
        b = book(); b['entries'][0]['constant'] = False
        wrapped = copy.deepcopy(b); wrapped['entries'][0]['use_regex'] = False
        c2, c3 = card(), card(3)
        c2['data']['character_book'] = b; c3['data']['character_book'] = wrapped
        r = self.inventory({'raw': b, 'wrapper': {'spec': 'lorebook_v3', 'data': wrapped}, 'v2': c2, 'v3': c3})
        self.assertEqual([x['format'] for x in r['books']], ['character-book-unspecified', 'lorebook-v3', 'ccv2', 'ccv3'])
        self.assertEqual(r['totals']['enabled_nonconstant']['entries'], 4)
        self.assertEqual([x['path'] for x in r['shared_literal_keys'][0]['occurrences']], ['/entries/0', '/data/entries/0', '/data/character_book/entries/0', '/data/character_book/entries/0'])

    def test_explicit_regex_mode_is_not_literal_evidence(self):
        from test_tavern_interchange import book
        a, b = book(), book()
        a['entries'][0]['use_regex'] = True
        b['entries'][0]['use_regex'] = False
        r = self.inventory({'regex': a, 'literal': b})
        self.assertEqual(r['shared_literal_keys'], [])
        self.assertEqual(r['books'][0]['primary_key_review_entries'], 1)

    def test_source_error_and_missing_book_refused(self):
        from test_tavern_interchange import card
        a = hybrid(); a['entries']['7']['enabled'] = False
        for source in (a, card(), {'entries': 5}):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.inventory({'invalid': source})

    def test_no_invented_state_or_mutation(self):
        from tavern_interchange import lore_inventory
        source = hybrid(); before = copy.deepcopy(source); payload = raw(source)
        r = lore_inventory({'A': payload, 'B': payload})
        self.assertEqual(source, before)
        self.assertEqual(r['books'][0]['raw_sha256'], inspect_json(payload)['raw_sha256'])
        self.assertEqual(r['totals']['enabled_constant_unknown']['entries'], 2)
        self.assertEqual(r['duplicate_sources'], [{'raw_sha256': inspect_json(payload)['raw_sha256'], 'books': ['A', 'B']}])

    def test_invalid_scope_rejected(self):
        from tavern_interchange import lore_inventory
        for sources in ({}, [], {' ': raw(hybrid())}, {1: raw(hybrid())}, {'A': 'not bytes'}, {str(i): b'{}' for i in range(129)}):
            with self.subTest(kind=type(sources).__name__, size=len(sources)), self.assertRaises(ValueError):
                lore_inventory(sources)

    def test_cli_selected_books_and_exclusive_output(self):
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            a, b, out = [Path(d) / n for n in ('a.json', 'b.json', 'report.json')]
            a.write_bytes(raw(hybrid())); b.write_bytes(raw(hybrid()))
            cmd = [sys.executable, str(root / 'tool.py'), 'lore-volume', str(a)]
            result = subprocess.run(cmd + ['--also-book', str(b), '--output', str(out)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(report['totals']['inventory']['entries'], 2)
            self.assertEqual(len(report['duplicate_sources']), 1)
            self.assertIsNone(report['activation'])
            previous = out.read_bytes()
            result = subprocess.run(cmd + ['--output', str(out)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(out.read_bytes(), previous)
            result = subprocess.run(cmd + ['--also-book', str(a)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(a.read_bytes(), raw(hybrid()))
