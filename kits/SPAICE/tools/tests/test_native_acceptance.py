import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from SPAICE_CORE.native_acceptance import audit_acceptance,CASES,PLATFORM

H='a'*64
CLI="spaice.py"
class Acceptance(unittest.TestCase):
    def fixture(self):
        case=next(iter(CASES));kind=CASES[case]['kinds'][0]
        return {'schema':'rp-aice.native-evidence/v1','target':{'platform':PLATFORM,'deployment':'Dated test deployment','configuration':'Disposable local test configuration','observed_at':'2026-11-27'},'resources':{'example':{'kind':kind,'sha256':H}},'scope':[{'id':'trial','case':case,'resources':['example']}],'results':[{'id':'trial','status':'PASS','method':'native','observation':'Observed expected result in isolated test.','evidence_ref':'private-test-record-01','resource_hashes':{'example':H}}]}
    def test_complete_is_not_certification(self):
        r=audit_acceptance(self.fixture());self.assertEqual(r['status'],'reported_complete');self.assertTrue(r['valid']);self.assertFalse(r['native_verified']);self.assertFalse(r['release_authorized'])
    def test_offline_pass_refused(self):
        d=self.fixture();d['results'][0]['method']='local_test';self.assertFalse(audit_acceptance(d)['valid'])
    def test_stale_resource(self):
        d=self.fixture();d['resources']['example']['sha256']='b'*64;self.assertFalse(audit_acceptance(d)['valid'])
    def test_absent_evidence(self):
        d=self.fixture();d['results'][0]['evidence_ref']='unknown';self.assertFalse(audit_acceptance(d)['valid'])
    def test_pending(self):
        d=self.fixture();d['results'][0]={'id':'trial','status':'PENDING'};self.assertEqual(audit_acceptance(d)['status'],'incomplete')
    def test_missing_result(self):
        d=self.fixture();d['results']=[];r=audit_acceptance(d);self.assertEqual(r['status'],'incomplete');self.assertEqual(r['missing'],['trial'])
    def test_failure_blocks(self):
        d=self.fixture();d['results'][0]['status']='FAIL';self.assertEqual(audit_acceptance(d)['status'],'blocked')
    def test_failure_requires_reason(self):
        d=self.fixture();d['results'][0]={'id':'trial','status':'BLOCKED'};self.assertFalse(audit_acceptance(d)['valid'])
    def test_wrong_platform(self):
        d=self.fixture();d['target']['platform']='foreign';self.assertFalse(audit_acceptance(d)['valid'])
    def test_bad_date(self):
        d=self.fixture();d['target']['observed_at']='2026-02-31';self.assertFalse(audit_acceptance(d)['valid'])
    def test_empty_scope(self):
        d=self.fixture();d['scope']=[];d['results']=[];self.assertFalse(audit_acceptance(d)['valid'])
    def test_wrong_kind_for_case(self):
        d=self.fixture();d['resources']['example']['kind']='unrecognized';self.assertFalse(audit_acceptance(d)['valid'])
    def test_duplicate_trial(self):
        d=self.fixture();d['scope'].append(copy.deepcopy(d['scope'][0]));self.assertFalse(audit_acceptance(d)['valid'])
    def test_out_of_scope_result(self):
        d=self.fixture();d['results'][0]['id']='other';self.assertFalse(audit_acceptance(d)['valid'])
    def test_no_evidence_values_echoed(self):
        d=self.fixture();d['results'][0]['observation']='PRIVATE_SENTINEL';self.assertNotIn('PRIVATE_SENTINEL',json.dumps(audit_acceptance(d)))
    def test_malformed_input(self):
        for d in (None,[],{'target':None,'resources':None,'scope':[{'id':[]}],'results':[{'id':[]}]}):
            with self.subTest(d=d):self.assertFalse(audit_acceptance(d)['valid'])
    def test_integration_requires_owner(self):
        d=self.fixture(); case=next(k for k,v in CASES.items() if v.get('requires') and len(v['kinds'])>1); d['scope'][0]['case']=case; d['resources']['example']['kind']=next(k for k in CASES[case]['kinds'] if k not in CASES[case]['requires']); self.assertFalse(audit_acceptance(d)['valid'])
    def test_cli(self):
        root=next(p for p in Path(__file__).resolve().parents if (p/CLI).exists())
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'report.json';p.write_text(json.dumps(self.fixture()));r=subprocess.run([sys.executable,str(root/CLI),'audit-acceptance',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'reported_complete')
            failed=self.fixture();failed['results'][0]['status']='FAIL';p.write_text(json.dumps(failed));r=subprocess.run([sys.executable,str(root/CLI),'audit-acceptance',str(p)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0)
            p.write_text('{}');r=subprocess.run([sys.executable,str(root/CLI),'audit-acceptance',str(p)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0)
