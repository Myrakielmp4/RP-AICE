import copy,json,tempfile,unittest,zipfile,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from VFAICE_CORE.batch import prepare_batch,verify_batch,write_batch,load_batch_files
from VFAICE_CORE.revision import fingerprint
from test_revision import avatar,plan as revision

def bundle():
    a=avatar(); w={'schema':'vflip_world_v1','schema_version':1,'world':{'name':'World','rooms':[],'cast':[]}}
    return {'schema':'vfaice.native-batch/v1','resources':[
        {'key':'a','platform_id':'a-1','package':a,'source_sha256':fingerprint(a),'output':'a.vflip.json','revision':revision(a,(['avatar','bio'],'New bio')),'requires':['w']},
        {'key':'w','platform_id':'world-1','package':w,'source_sha256':fingerprint(w),'output':'w.world.json'}]}
class BatchTests(unittest.TestCase):
    def setUp(self):self.p=bundle()
    def runplan(self):return prepare_batch(self.p)
    def block(self):self.assertIsNone(self.runplan()[1])
    def test_batch(self):
        old=copy.deepcopy(self.p);r,c=self.runplan();self.assertEqual(r['status'],'reviewable');self.assertEqual(c['a.vflip.json']['avatar']['bio'],'New bio');self.assertEqual(c['w.world.json'],old['resources'][1]['package']);self.assertEqual(self.p,old);self.assertEqual(r['collection']['counts']['resolved_links'],1)
    def test_stale_unchanged(self):self.p['resources'][1]['source_sha256']='bad';self.block()
    def test_stale_revision(self):self.p['resources'][0]['revision']['source_sha256']='bad';self.block()
    def test_blocked_second(self):self.p['resources'][1]['revision']=revision(self.p['resources'][1]['package'],(['world','name'],'Bad'));self.block()
    def test_missing_dependency(self):self.p['resources'][0]['requires']=['missing'];self.block()
    def test_cycle(self):self.p['resources'][1]['requires']=['a'];self.block()
    def test_duplicate_key(self):self.p['resources'][1]['key']='a';self.block()
    def test_duplicate_output(self):self.p['resources'][1]['output']='A.VFLIP.JSON';self.block()
    def test_traversal(self):self.p['resources'][0]['output']='../bad.json';self.block()
    def test_windows_path(self):self.p['resources'][0]['output']='a\\b.json';self.block()
    def test_reserved_name(self):self.p['resources'][0]['output']='CON.json';self.block()
    def test_wrong_extension(self):self.p['resources'][0]['output']='a.txt';self.block()
    def test_unknown_plan_key(self):self.p['resources'][0]['remove']=True;self.block()
    def test_no_operations(self):del self.p['resources'][0]['revision'];self.block()
    def test_two_operations(self):self.p['resources'][0]['structure']={};self.block()
    def test_unresolved_retained(self):del self.p['resources'][1]['platform_id'];r,c=self.runplan();self.assertIsNotNone(c);self.assertEqual(r['collection']['counts']['unresolved_links'],1)
    def test_no_content(self):r,c=self.runplan();self.assertNotIn('New bio',json.dumps(r));self.assertNotIn('Original',json.dumps(r))
    def test_zip(self):
        with tempfile.TemporaryDirectory() as t:
            r,c=self.runplan();o=Path(t)/'out.zip';write_batch(c,o);self.assertEqual(verify_batch(self.p,o)['status'],'reviewable');self.assertEqual(set(zipfile.ZipFile(o).namelist()),set(c));before=o.read_bytes();self.assertRaises(FileExistsError,write_batch,c,o);self.assertEqual(o.read_bytes(),before)
    def test_zip_extra(self):
        with tempfile.TemporaryDirectory() as t:
            r,c=self.runplan();o=Path(t)/'out.zip';write_batch(c,o)
            with zipfile.ZipFile(o,'a') as z:z.writestr('extra.json','{}')
            self.assertEqual(verify_batch(self.p,o)['status'],'blocked')
    def test_zip_drift(self):
        with tempfile.TemporaryDirectory() as t:
            r,c=self.runplan();c['a.vflip.json']['avatar']['bio']='drift';o=Path(t)/'out.zip';write_batch(c,o);self.assertEqual(verify_batch(self.p,o)['status'],'blocked')
    def test_publish_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as t:
            r,c=self.runplan();o=Path(t)/'out.zip'
            with patch('VFAICE_CORE.batch.os.link',side_effect=OSError('failure')):self.assertRaises(OSError,write_batch,c,o)
            self.assertEqual(list(Path(t).iterdir()),[])
    def test_file_loading(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'p.json';s=Path(t)/'source.json';s.write_text(json.dumps(self.p['resources'][0].pop('package')));self.p['resources'][0]['file']='source.json';loaded=load_batch_files(self.p,p,lambda x:json.loads(x.read_text()));self.assertIsNotNone(prepare_batch(loaded)[1]);self.p['resources'][0]['file']='../source.json';self.assertRaises(ValueError,load_batch_files,self.p,p,lambda x:None)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'p.json';o=Path(t)/'out.zip';p.write_text(json.dumps(self.p));cmd=[sys.executable,'vfaice.py'];self.assertEqual(subprocess.run(cmd+['revise-batch',str(p),str(o)],capture_output=True).returncode,0);self.assertEqual(subprocess.run(cmd+['verify-batch',str(p),str(o)],capture_output=True).returncode,0);self.assertEqual(subprocess.run(cmd+['revise-batch',str(p),str(o)],capture_output=True).returncode,2)
    def test_structure_in_batch(self):
        from test_structure import source,plan
        book=source();self.p['resources'].append({'key':'book','package':book,'source_sha256':fingerprint(book),'output':'book.lorebook.json','structure':plan(book,[{'keep':i} for i in (1,0,2,3)],reindex=['write'])});r,c=self.runplan();self.assertEqual(c['book.lorebook.json']['entries'][2:],book['entries'][2:]);self.assertEqual(c['book.lorebook.json']['entries'][0]['title'],'B')
    def test_corrupt_zip(self):
        with tempfile.TemporaryDirectory() as t:
            o=Path(t)/'out.zip';o.write_bytes(b'not an archive');self.assertEqual(verify_batch(self.p,o)['status'],'blocked')
    def test_duplicate_native_identity(self):
        row=copy.deepcopy(self.p['resources'][0]);row['key']='another';row['output']='other.json';self.p['resources'].append(row);self.block()
    def test_source_file_unchanged(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'p.json';s=Path(t)/'source.json';s.write_text(json.dumps(self.p['resources'][0].pop('package')));self.p['resources'][0]['file']='source.json';p.write_text(json.dumps(self.p));before=s.read_bytes();o=Path(t)/'out.zip';self.assertEqual(subprocess.run([sys.executable,'vfaice.py','revise-batch',str(p),str(o)],capture_output=True).returncode,0);self.assertEqual(s.read_bytes(),before)
