import copy
import unittest
from VFAICE_CORE.script_design import audit_script_design


def plan(count=2):
    p = {'schema': 'vfaice.script-design/v1', 'entries': [], 'mechanics': [], 'states': []}
    for i in range(count):
        entry, mech, state = f'entry-{i}', f'owner-{i}', f'state-{i}'
        p['entries'].append({'id': entry, 'estimates': {'state_bytes': 48, 'text_bytes': 24, 'source_bytes': 300}})
        p['mechanics'].append({'id': mech, 'entry': entry, 'domain': 'fictional-game', 'reads': [state], 'writes': [state], 'replay': 'idempotent'})
        p['states'].append({'id': state, 'owner': mech, 'retention': 'fixed'})
    return p


class StateScope(unittest.TestCase):
    def findings(self, p):
        return [f for f in audit_script_design(p)['findings'] if f['code'] == 'state_scope_review']

    def test_multiple_stateful_entries(self):
        p = plan(4)
        before = copy.deepcopy(p)
        r = audit_script_design(p)
        self.assertEqual(len(self.findings(p)), 1)
        self.assertEqual(self.findings(p)[0]['severity'], 'warning')
        self.assertEqual(r['status'], 'reviewable')
        self.assertFalse(r['runtime_verified'])
        self.assertEqual(p, before)

    def test_two_stateful_entries(self):
        self.assertEqual(len(self.findings(plan())), 1)

    def test_single_owner_entry(self):
        p = plan()
        p['mechanics'][1]['entry'] = 'entry-0'
        self.assertEqual(self.findings(p), [])

    def test_one_stateful_one_stateless(self):
        p = plan()
        p['mechanics'][1].update(reads=[], writes=[], replay='not_applicable')
        p['states'].pop()
        self.assertEqual(self.findings(p), [])

    def test_no_state(self):
        self.assertEqual(self.findings(plan(0)), [])

    def test_bad_owner_does_not_count(self):
        p = plan()
        p['states'][1]['owner'] = 'missing'
        self.assertEqual(self.findings(p), [])
        self.assertEqual(audit_script_design(p)['status'], 'blocked')

    def test_missing_entry_does_not_count(self):
        p = plan()
        p['mechanics'][1]['entry'] = 'missing'
        self.assertEqual(self.findings(p), [])
        self.assertEqual(audit_script_design(p)['status'], 'blocked')

    def test_read_only_not_counted(self):
        p = plan()
        p['mechanics'][1]['writes'] = []
        self.assertEqual(self.findings(p), [])

    def test_cross_entry_write_still_blocked(self):
        p = plan()
        p['mechanics'][1]['writes'].append('state-0')
        self.assertEqual(audit_script_design(p)['status'], 'blocked')
        self.assertTrue(any(f['code'] == 'cross_entry_state' for f in audit_script_design(p)['findings']))

    def test_no_automatic_merge_or_native_certification(self):
        p = plan(2)
        before = copy.deepcopy(p)
        r = audit_script_design(p)
        self.assertEqual(p, before)
        self.assertFalse(r['platform_limits_verified'])
        self.assertFalse(r['runtime_verified'])
        self.assertEqual(r['counts']['entries'], 2)
