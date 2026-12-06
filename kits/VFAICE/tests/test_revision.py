import copy,json,tempfile,subprocess,sys,unittest
from pathlib import Path
from VFAICE_CORE.revision import fingerprint,prepare_revision,verify_revision

def avatar():
    return {'schema':'vflip_character_v1','schema_version':1,'avatar':{'name':'Example','bio':'Original','scenario':'Scene','worldId':'world-1','unknown':{'id':7,'text':'keep'},'firstMessages':[{'text':'Hello','setup':'At dusk','unknown':True}]}}
def plan(d,*edits):
    return {'schema':'vfaice.native-revision/v1','source_sha256':fingerprint(d),'edits':[{'path':p,'value':v} for p,v in edits]}
class RevisionTests(unittest.TestCase):
    def setUp(self):self.d=avatar();self.p=plan(self.d,(['avatar','bio'],'New bio'))
    def result(self,p=None):return prepare_revision(self.d,p or self.p)
    def test_edit_preserves_source(self):
        old=copy.deepcopy(self.d);r,c=self.result();self.assertEqual(r['status'],'reviewable');self.assertEqual(c['avatar']['bio'],'New bio');self.assertEqual(self.d,old);self.assertEqual(c['avatar']['unknown'],old['avatar']['unknown']);self.assertFalse(r['native_validated'])
    def test_fingerprint_order(self):self.assertEqual(fingerprint(self.d),fingerprint(dict(reversed(list(self.d.items())))))
    def test_fingerprint_type(self):self.assertNotEqual(fingerprint({'v':1}),fingerprint({'v':True}))
    def test_stale(self):self.d['avatar']['scenario']='changed';self.assertIsNone(self.result()[1])
    def test_schema_protected(self):self.assertIsNone(self.result(plan(self.d,(['schema'],'foreign')))[1])
    def test_id_protected(self):self.assertIsNone(self.result(plan(self.d,(['avatar','worldId'],'new')))[1])
    def test_name_protected(self):self.assertIsNone(self.result(plan(self.d,(['avatar','name'],'New name')))[1])
    def test_unknown_protected(self):self.assertIsNone(self.result(plan(self.d,(['avatar','unknown','text'],'new')))[1])
    def test_no_add(self):self.assertIsNone(self.result(plan(self.d,(['avatar','personality'],'new')))[1])
    def test_no_type_change(self):self.assertIsNone(self.result(plan(self.d,(['avatar','bio'],False)))[1])
    def test_duplicate_path(self):self.assertIsNone(self.result(plan(self.d,(['avatar','bio'],'one'),(['avatar','bio'],'two')))[1])
    def test_nested_text(self):self.assertEqual(self.result(plan(self.d,(['avatar','firstMessages',0,'text'],'Goodbye')))[1]['avatar']['firstMessages'][0]['text'],'Goodbye')
    def test_negative_index(self):self.assertIsNone(self.result(plan(self.d,(['avatar','firstMessages',-1,'text'],'Goodbye')))[1])
    def test_boolean_index(self):self.assertIsNone(self.result(plan(self.d,(['avatar','firstMessages',False,'text'],'Goodbye')))[1])
    def test_string_index(self):self.assertIsNone(self.result(plan(self.d,(['avatar','firstMessages','0','text'],'Goodbye')))[1])
    def test_transaction(self):self.assertIsNone(self.result(plan(self.d,(['avatar','bio'],'new'),(['avatar','worldId'],'new')))[1]);self.assertEqual(self.d['avatar']['bio'],'Original')
    def test_noop(self):self.assertIsNone(self.result(plan(self.d,(['avatar','bio'],'Original')))[1])
    def test_warning(self):r,c=self.result(plan(self.d,(['avatar','bio'],'x'*20001)));self.assertIsNotNone(c);self.assertTrue(any(x['code']=='source_limit' for x in r['new_findings']))
    def test_verify_expected(self):r,c=self.result();self.assertEqual(verify_revision(self.d,self.p,c)['status'],'reviewable')
    def test_verify_drift(self):r,c=self.result();c['avatar']['unknown']['id']=8;self.assertEqual(verify_revision(self.d,self.p,c)['status'],'blocked')
    def test_verify_type_drift(self):r,c=self.result();c['avatar']['unknown']['id']=7.0;self.assertEqual(verify_revision(self.d,self.p,c)['status'],'blocked')
    def test_no_content_in_report(self):r,c=self.result();self.assertNotIn('New bio',json.dumps(r));self.assertNotIn('Original',json.dumps(r))
    def test_world_room_name_protected(self):d={'schema':'vflip_world_v1','schema_version':1,'world':{'name':'World','rooms':[{'name':'Room','description':'Old'}],'cast':[]}};self.assertIsNone(prepare_revision(d,plan(d,(['world','rooms',0,'name'],'New')))[1]);self.assertIsNotNone(prepare_revision(d,plan(d,(['world','rooms',0,'description'],'New')))[1])
    def test_persona(self):d={'schema':'vflip_persona_v1','schema_version':1,'persona':{'name':'P','details':'Old'}};self.assertIsNotNone(prepare_revision(d,plan(d,(['persona','details'],'New')))[1])
    def test_lore(self):d={'schema':'vflip_lorebook_v1','schema_version':1,'name':'L','entries':[{'title':'T','content':'Old','activation':'auto','keys':['a']}]};self.assertIsNotNone(prepare_revision(d,plan(d,(['entries',0,'content'],'New')))[1]);self.assertIsNone(prepare_revision(d,plan(d,(['entries',0,'keys',0],'New')))[1])
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            s,p,o=[Path(t)/x for x in ('source.json','plan.json','out.json')];s.write_text(json.dumps(self.d));p.write_text(json.dumps(self.p));before=s.read_bytes()
            cmd=[sys.executable,'vfaice.py','revise-native',str(s),str(p),str(o)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text())['avatar']['bio'],'New bio');self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2);self.assertEqual(s.read_bytes(),before)
    def test_invalid_source(self):self.d['schema_version']=2;self.assertIsNone(self.result(plan(self.d,(['avatar','bio'],'new')))[1])
