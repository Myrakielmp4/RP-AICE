import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from STAICE_CORE.acceptance import audit_acceptance, compare_native
from STAICE_CORE.native import card


def report(profile='P0', cases=('N01','N04')):
    return {'profile':profile,'target':{'version':'test-commit','os':'Linux','api_family':'chat_completion','backend':'test backend','model':'test model','tokenizer':'test tokenizer','configuration':'test config'}, 'scope':list(cases), 'results':[{ 'id':c,'status':'PASS','method':'native','observation':'Observed in isolated test instance','evidence_ref':'private-evidence-'+c} for c in cases]}

class Acceptance(unittest.TestCase):
    def test_complete_scope_is_reported_not_certified(self):
        r=audit_acceptance(report()); self.assertTrue(r['valid']);self.assertEqual(r['status'],'reported_complete');self.assertFalse(r['native_verified']);self.assertFalse(r['stable_release_authorized'])
    def test_missing_result(self):
        x=report();x['results'].pop();r=audit_acceptance(x);self.assertEqual(r['status'],'incomplete');self.assertEqual(r['missing'],['N04'])
    def test_offline_pass_rejected(self):
        x=report();x['results'][0]['method']='offline';self.assertFalse(audit_acceptance(x)['valid'])
    def test_missing_evidence(self):
        x=report();x['results'][0]['evidence_ref']=' ';self.assertFalse(audit_acceptance(x)['valid'])
    def test_fail_blocks(self):
        x=report();x['results'][0]['status']='FAIL';self.assertEqual(audit_acceptance(x)['status'],'blocked')
    def test_blocked_blocks(self):
        x=report();x['results'][0]['status']='BLOCKED';self.assertEqual(audit_acceptance(x)['status'],'blocked')
    def test_na_cannot_complete_scoped_case(self):
        x=report();x['results'][0]['status']='NOT APPLICABLE';self.assertFalse(audit_acceptance(x)['valid'])
    def test_required_baseline(self):
        self.assertFalse(audit_acceptance(report(cases=('N01',)))['valid'])
    def test_optional_profiles(self):
        self.assertFalse(audit_acceptance(report('P0',('N01','N04','N08')))['valid']);self.assertFalse(audit_acceptance(report('P2'))['valid']);self.assertTrue(audit_acceptance(report('P2',('N01','N04','N08','N09')))['valid'])
    def test_duplicate_results(self):
        x=report();x['results'].append(copy.deepcopy(x['results'][0]));self.assertFalse(audit_acceptance(x)['valid'])
    def test_duplicate_scope(self):
        x=report();x['scope'].append('N01');self.assertFalse(audit_acceptance(x)['valid'])
    def test_unknown_id(self):
        self.assertFalse(audit_acceptance(report(cases=('N01','N04','N99')))['valid'])
    def test_unknown_target(self):
        x=report();x['target']['version']='unknown';self.assertFalse(audit_acceptance(x)['valid'])
    def test_out_of_scope_result(self):
        x=report();x['results'].append(dict(x['results'][0],id='N02'));self.assertFalse(audit_acceptance(x)['valid'])
    def test_no_echo(self):
        x=report();x['results'][0]['observation']='SECRET-TEST-STRING';x['target']['backend']='SECRET-TEST-STRING';self.assertNotIn('SECRET-TEST-STRING',json.dumps(audit_acceptance(x)))
    def test_bad_shapes(self):
        for x in (None,[],{'scope':[[1]],'results':[None]}, {'profile':[], 'scope':[], 'results':[]}):
            with self.subTest(x=x): self.assertFalse(audit_acceptance(x)['valid'])
    def test_equal_card(self):
        a=card({'name':'test'}); self.assertEqual(compare_native(a,copy.deepcopy(a))['status'],'identical')
    def test_metadata_loss_and_change(self):
        a=card({'name':'test','extensions':{'unknown':{'a':1}},'alternate_greetings':['one','two']}); b=copy.deepcopy(a); del b['data']['extensions']['unknown'];b['data']['alternate_greetings'].reverse();b['data']['creator_notes']='secret-test';r=compare_native(a,b);self.assertEqual(r['status'],'different');self.assertIn({'path':'/data/extensions/unknown','change':'removed'},r['differences']);self.assertIn({'path':'/data/alternate_greetings/0','change':'changed'},r['differences']);self.assertNotIn('secret-test',json.dumps(r))
    def test_different_native_kinds(self):
        self.assertFalse(compare_native(card({'name':'a'}),{'entries':{}})['valid'])
    def test_non_native(self):
        self.assertFalse(compare_native({}, {})['valid'])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'report.json';p.write_text(json.dumps(report()));r=subprocess.run([sys.executable,'staice.py','audit-acceptance',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'reported_complete')
            p.write_text(json.dumps(report(cases=('N01',))));r=subprocess.run([sys.executable,'staice.py','audit-acceptance',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,2)
    def test_world_roundtrip(self):
        from STAICE_CORE.native import world
        a=world([{'key':['test'],'content':'a'}]);b=copy.deepcopy(a);b['entries']['0']['content']='b';r=compare_native(a,b);self.assertEqual(r['differences'],[{'path':'/entries/0/content','change':'changed'}])
    def test_json_pointer_escape_and_type(self):
        a=card({'name':'test','extensions':{'a/b~c':1}});b=copy.deepcopy(a);b['data']['extensions']['a/b~c']=True;r=compare_native(a,b);self.assertEqual(r['differences'],[{'path':'/data/extensions/a~1b~0c','change':'type_changed'}])
    def test_bounded_report(self):
        a=card({'name':'test','extensions':{'a':0,'b':0}});b=copy.deepcopy(a);b['data']['extensions'].update(a=1,b=1);r=compare_native(a,b,limit=1);self.assertEqual(r['difference_count'],2);self.assertTrue(r['truncated'])
    def test_pending_scope(self):
        x=report();x['results'][0]={'id':'N01','status':'PENDING'};r=audit_acceptance(x);self.assertTrue(r['valid']);self.assertEqual(r['status'],'incomplete');self.assertEqual(r['pending'],['N01'])
    def test_cli_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a.json',Path(d)/'b.json';a.write_text(json.dumps(card({'name':'test'})));b.write_text(a.read_text());cmd=[sys.executable,'staice.py','compare-native',str(a),str(b)];r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,0);b.write_text(json.dumps(card({'name':'different'})));r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['status'],'different')
