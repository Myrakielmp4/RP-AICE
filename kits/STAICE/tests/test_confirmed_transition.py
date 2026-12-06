import copy, json, re, unittest
from pathlib import Path
from dynamic_state import simulate
from confirmed_transition import build, receipt
from STAICE_CORE.automation import audit_qr, EVENTS

def fixture():
    return json.loads((Path(__file__).resolve().parents[1]/'templates/internal-review/dynamic-state.request.json.example').read_text())

def execute_restricted(script, current):
    # Model of only the generated two-branch pattern, NOT an STscript interpreter.
    m=re.fullmatch(r'/if left=([a-z0-9_]+) right=([a-z0-9.]+) rule=eq else=\{: /echo Stale or missing receipt :\} \{: /setvar key=\1 ([a-z0-9.]+) \| /echo ([a-zA-Z0-9 _.-]+) :\}',script)
    if not m: raise ValueError('Unexpected command pattern')
    return m[3] if current==m[2] else current

class TransitionTests(unittest.TestCase):
    def test_explicit_opt_in(self):
        with self.assertRaises(ValueError):build(fixture())
    def test_sequence_and_stale(self):
        p=fixture();r=build(p,public_only=True);s=r['initial_receipt']
        for row,qr in zip(r['transitions'],r['native']['qrList']):
            self.assertEqual(s,row['before']);s=execute_restricted(qr['message'],s)
            self.assertEqual(s,row['after']);self.assertEqual(execute_restricted(qr['message'],s),s)
        self.assertEqual(s,receipt(p,len(p['events'])))
        self.assertEqual(execute_restricted(r['native']['qrList'][0]['message'],s),s)
    def test_single_owner_no_auto(self):
        r=build(fixture(),public_only=True);self.assertTrue(audit_qr(r['native'])['valid'])
        for row in r['native']['qrList']:
            self.assertEqual(row['message'].count('/setvar'),1);self.assertFalse(any(row[k] for k in EVENTS));self.assertFalse(row['automationId'])
        self.assertFalse(r['native_verified']);self.assertFalse(r['auto_commit'])
    def test_prefix_stable_and_branch_bound(self):
        p=fixture();q=copy.deepcopy(p);q['events']=q['events'][:1];self.assertEqual(receipt(p,1),receipt(q,1));q['scope']['branch']='other';self.assertNotEqual(receipt(p,1),receipt(q,1))
    def test_blocked_and_duplicate_advance_receipt_only(self):
        p=fixture();p['events']=[dict(id='x',action='pay',revision=9)]*2;r=build(p,public_only=True);self.assertEqual([x['status'] for x in r['transitions']],['blocked','replayed']);self.assertEqual(r['transitions'][0]['snapshot_sha256'],r['transitions'][1]['snapshot_sha256']);self.assertNotEqual(r['transitions'][0]['after'],r['transitions'][1]['after'])
    def test_initialization_separate(self):
        r=build(fixture(),public_only=True);self.assertNotIn(r['initialize'],[q['message'] for q in r['native']['qrList']]);self.assertEqual(r['initialize'],f"/setvar key={r['key']} {r['initial_receipt']}")
    def test_empty_and_budget(self):
        p=fixture();p['events']=[];self.assertEqual(build(p,public_only=True)['transitions'],[]);p['events']=[dict(id='x',action='pay',revision=0)]*65
        with self.assertRaises(ValueError):build(p,public_only=True)
    def test_mismatch_and_missing(self):
        r=build(fixture(),public_only=True);script=r['native']['qrList'][0]['message'];self.assertEqual(execute_restricted(script,''),'');self.assertEqual(execute_restricted(script,'other'),'other')
