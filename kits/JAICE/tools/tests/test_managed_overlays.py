"""Local tests of the four toolkit-owned lightweight templates, not a host emulator."""
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2] / 'templates' / 'scripts'
SPECS = {
    'base': ('[Ambient cue:', 'hello', 'An NPC may acknowledge a greeting naturally; never decide the player\'s reply.'),
    'commands': ('[JAICE_COMMAND:', '/status', 'Summarize observable location, NPC activity, and unresolved hazards without inventing the player\'s feelings.'),
    'triggers': ('[JAICE_TRIGGER:', 'storm', 'Weather may be unsettled; describe observable conditions before consequences.'),
    'events': ('[JAICE_EVENT:', 'ordinary', 'A distant bell rings once, then the settlement grows quiet.'),
}


def marker(name):
    prefix, _, body = SPECS[name]
    return '\n' + prefix + ' ' + body + ']'


def invoke(names, scenario, message='ordinary', count=0, random=0):
    payload = {'sources': [(ROOT / (name + '.js')).read_text(encoding='utf-8') for name in names],
               'context': {'character': {'scenario': scenario, 'personality': 'Keep this.', 'name': 'Example'},
                           'chat': {'last_message': message, 'message_count': count}}, 'random': random}
    js = """
const vm = require('node:vm');
const p = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const math = Object.create(Math); math.random = () => p.random;
for (const source of p.sources) vm.runInNewContext(source, {context: p.context, Math: math}, {timeout: 1000});
console.log(JSON.stringify(p.context));
"""
    result = subprocess.run(['node', '-e', js], input=json.dumps(payload), text=True,
                            capture_output=True, check=True, timeout=5)
    observed = json.loads(result.stdout)
    if observed['character']['personality'] != 'Keep this.' or observed['character']['name'] != 'Example' or observed['chat'] != payload['context']['chat']:
        raise AssertionError('Unowned context changed')
    return observed['character']['scenario']


@unittest.skipUnless(shutil.which('node'), 'Optional local Node tests of toolkit-owned templates')
class ManagedOverlays(unittest.TestCase):
    def test_normal_and_repeated_activation(self):
        for name, (_, message, _) in SPECS.items():
            with self.subTest(name=name):
                base = 'Authored scenario.\nForeign note.'
                expected = base + marker(name)
                self.assertEqual(invoke([name], base, message, 5), expected)
                self.assertEqual(invoke([name], expected, message, 5), expected)
                self.assertEqual(invoke([name], expected), base)

    def test_unrelated_author_notes_are_never_removed(self):
        for name, (prefix, message, _) in SPECS.items():
            for note in ('\n' + prefix + ' author-written note]', '\n' + prefix + ' unclosed', ' quoted ' + prefix + ' example]'):
                with self.subTest(name=name, note=note):
                    original = 'Authored scenario.' + note + '\nTail.'
                    self.assertEqual(invoke([name], original), original)
                    self.assertEqual(invoke([name], original, message, 5), original)

    def test_ambiguous_marker_shapes_are_preserved(self):
        for name, (prefix, message, _) in SPECS.items():
            tag = marker(name)
            for original in ('Base' + tag + tag, tag[1:] + '\nTail', 'Base' + tag + ' suffix',
                             'Base\r' + tag, 'Base' + tag + '\r\nTail',
                             'Base' + tag + '\n' + prefix + ' incomplete', 'Base' + tag + '\n' + prefix + ' author note]'):
                with self.subTest(name=name, original=original):
                    self.assertEqual(invoke([name], original), original)
                    self.assertEqual(invoke([name], original, message, 5), original)

    def test_foreign_overlays_and_whitespace(self):
        for name, (_, message, _) in SPECS.items():
            foreign = ''.join(marker(other) for other in SPECS if other != name)
            base = '  Author\n\n' + foreign + '\nTail\n'
            with self.subTest(name=name):
                self.assertEqual(invoke([name], base, message, 5), base + marker(name))
                mid = '  Author\n\n' + marker(name) + foreign + '\nTail\n'
                self.assertEqual(invoke([name], mid), base)

    def test_nontext_scenario_is_not_overwritten(self):
        for name, (_, message, _) in SPECS.items():
            for original in (None, 0, False, {'unknown': 'retain'}, ['retain']):
                with self.subTest(name=name, original=original):
                    self.assertEqual(invoke([name], original, message, 5), original)

    def test_budget_and_stale_owned_overlay(self):
        for name, (_, message, _) in SPECS.items():
            base = 'x' * (24000 - len(marker(name)))
            with self.subTest(name=name):
                self.assertEqual(invoke([name], base, message, 5), base + marker(name))
                self.assertEqual(invoke([name], base + 'x', message, 5), base + 'x')
                self.assertEqual(invoke([name], 'x' * 24001 + marker(name), message, 5), 'x' * 24001)

    def test_all_orders_cleanup_without_cross_owner_loss(self):
        base = 'Author\nForeign text.'
        for names in itertools.permutations(SPECS):
            with self.subTest(order=names):
                before = base + ''.join(marker(name) for name in names)
                self.assertEqual(invoke(names, before), base)
                # Preserve author text shaped like a different, unrecognized note.
                author = base + '\n[JAICE_TRIGGER: custom author note]'
                before = author + ''.join(marker(name) for name in names if name != 'triggers')
                self.assertEqual(invoke(names, before), author)

    def test_existing_trigger_selection_and_event_gate(self):
        self.assertEqual(invoke(['base'], 'Base', 'helloworld'), 'Base')
        self.assertEqual(invoke(['commands'], 'Base', 'quoted /status'), 'Base')
        self.assertIn('verified past events', invoke(['commands'], 'Base', ' /RECAP '))
        self.assertIn('opportunities', invoke(['commands'], 'Base', '/options'))
        self.assertIn('Weather may', invoke(['triggers'], 'Base', 'storm and trade'))
        self.assertIn('reconciliation', invoke(['triggers'], 'Base', 'sorry'))
        self.assertIn('Merchants', invoke(['triggers'], 'Base', 'trade'))
        self.assertEqual(invoke(['events'], 'Base', count=3), 'Base')
        self.assertEqual(invoke(['events'], 'Base', count=4, random=.08), 'Base')
        self.assertEqual(invoke(['events'], 'Base', count=4, random=.079), 'Base' + marker('events'))
