"""Cross-adapter contract regressions: native candidates, not runtime equivalence."""
import copy
import unittest
from bridge_core.lore_profiles import plan_lore_profile, build_lore_profile
from bridge_core.risu_lore import plan_risu, build_risu
from bridge_core.agnai_memory import plan_agnai, build_agnai
from bridge_core.editor_targets import plan_editor


def book():
    return {'extensions': {}, 'name': 'Harbor', 'entries': [
        {'id': 7, 'keys': ['port'], 'content': 'The harbor is tidal.',
         'enabled': True, 'insertion_order': 20, 'extensions': {},
         'position': 'after_char', 'use_regex': False}]}


def wrapped():
    return {'spec': 'lorebook_v3', 'data': book()}


def request(source=None, fmt='lorebook-v3'):
    return {'source_format': fmt, 'source': wrapped() if source is None else source,
            'target_format': 'st-world-info', 'target_profile': 'sillytavern'}


def approved(r, plan):
    p = plan(r)
    return dict(r, reviewed=True, classification_reviewed=True,
                source_sha256=p['source_sha256'], candidate_sha256=p['candidate_sha256'],
                accepted_losses=[x['path'] for x in p['losses']])


ROUTES = ((plan_lore_profile, build_lore_profile), (plan_risu, build_risu), (plan_agnai, build_agnai))


class ConsolidatedLore(unittest.TestCase):
    def test_wrapped_v3_matches_raw_candidate(self):
        for plan, build in ROUTES:
            with self.subTest(route=plan.__name__):
                r = request(); original = copy.deepcopy(r)
                p = plan(r); raw = plan(request(book(), 'ccv3-book'))
                self.assertEqual(p['candidate'], raw['candidate'])
                self.assertNotEqual(p['source_sha256'], raw['source_sha256'])
                self.assertEqual(p['candidate_sha256'], raw['candidate_sha256'])
                self.assertEqual(p['mapping'][0]['source'], '/data/entries/0')
                self.assertTrue(all(x['path'].startswith(('/data/', '@')) for x in p['losses']))
                self.assertEqual(build(approved(r, plan))['payload'], p['candidate'])
                self.assertFalse(p['native_verified']); self.assertEqual(r, original)

    def test_world_info_to_standalone_v3(self):
        source = {'entries': {'7': {'uid': 7, 'key': ['port'], 'content': 'Harbor.',
                   'order': 20, 'position': 4, 'depth': 3, 'role': 1,
                   'keysecondary': ['rain'], 'selective': True, 'selectiveLogic': 3,
                   'probability': 40, 'useProbability': True, 'sticky': 2,
                   'cooldown': 3, 'delay': 1, 'excludeRecursion': True, 'disable': True}}}
        r = dict(request(source, 'st-world-info'), target_format='lorebook-v3')
        p = plan_lore_profile(r)
        self.assertEqual(set(p['candidate']), {'spec', 'data'})
        self.assertEqual(p['candidate']['spec'], 'lorebook_v3')
        self.assertEqual(p['mapping'][0]['target'], '/data/entries/0')
        self.assertEqual(build_lore_profile(approved(r, plan_lore_profile))['payload'], p['candidate'])
        back = plan_lore_profile(request(p['candidate']))['candidate']['entries']['7']
        for k, v in source['entries']['7'].items(): self.assertEqual(back[k], v, k)

    def test_wrapper_unknown_metadata_not_silently_discarded(self):
        for plan, _ in ROUTES:
            for change in ({'spec_version': '3.0'}, {'vendor': {'private': True}}, {'spec': 'chara_card_v3'}):
                with self.subTest(route=plan.__name__, change=change):
                    with self.assertRaises(ValueError): plan(request(dict(wrapped(), **change)))

    def test_duplicate_source_ids_refused(self):
        for plan, _ in ROUTES:
            for dup in (7, 7.0):
                b = book(); b['entries'].append(dict(b['entries'][0], id=dup))
                with self.subTest(route=plan.__name__, dup=dup), self.assertRaises(ValueError):
                    plan(request(b, 'ccv3-book'))

    def test_wrapper_review_bound_to_complete_source(self):
        for plan, build in ROUTES:
            r = approved(request(), plan)
            with self.subTest(route=plan.__name__):
                with self.assertRaises(ValueError): build(dict(r, source=book(), source_format='ccv3-book'))
                with self.assertRaises(ValueError): build(dict(r, classification_reviewed=1))
                with self.assertRaises(ValueError): build(dict(r, accepted_losses=r['accepted_losses']+['/invented']))
                self.assertTrue(build(r)['ready'])

    def test_foreign_active_controls_rejected(self):
        for plan, _ in ROUTES:
            for changes in ({'use_regex': True}, {'extensions': {'unknown': 1}}, {'keys': ['{{user}}']}, {'content': '@@activate\nHarbor.'}):
                b = book(); b['entries'][0].update(changes)
                with self.subTest(route=plan.__name__, changes=changes), self.assertRaises(ValueError):
                    plan(request(b, 'ccv3-book'))

    def test_manual_lore_does_not_translate_dynamic_macros(self):
        for target in ('spicychat', 'moescape', 'caveduck'):
            for key in ('{{user}}', 'port{{char}}', 'port}}'):
                r = {'target': target, 'name': 'Harbor', 'source': {'entries': {'7': {'key': [key], 'comment': 'Port', 'content': 'Harbor.'}}}}
                with self.subTest(target=target,key=key), self.assertRaises(ValueError): plan_editor(r)

    def test_manual_lore_literal_success(self):
        for target in ('spicychat', 'moescape', 'caveduck'):
            r = {'target': target, 'name': 'Harbor', 'source': {'entries': {'7': {'key': ['port'], 'comment': 'Port', 'content': 'Harbor.'}}}}
            p = plan_editor(r)
            self.assertEqual(p['draft']['sections']['entries'][0]['keywords'], ['port'])

    def test_separate_agnai_priority_and_weight(self):
        b = book(); b['entries'][0].update(priority=60, insertion_order=15)
        p = plan_agnai(request(b, 'ccv3-book'))
        self.assertEqual((p['candidate']['entries'][0]['priority'], p['candidate']['entries'][0]['weight']), (60, 15))
        for plan in (plan_lore_profile, plan_risu):
            with self.assertRaises(ValueError): plan(request(b, 'ccv3-book'))

    def test_disabled_states_not_promoted(self):
        b = book(); b['entries'][0]['enabled'] = False
        self.assertTrue(plan_lore_profile(request(b, 'ccv3-book'))['candidate']['entries']['7']['disable'])
        self.assertFalse(plan_agnai(request(b, 'ccv3-book'))['candidate']['entries'][0]['enabled'])
        with self.assertRaises(ValueError): plan_risu(request(b, 'ccv3-book'))
