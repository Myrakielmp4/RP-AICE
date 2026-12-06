import hashlib, io, json, tempfile, unittest, zipfile
from pathlib import Path
from final_package import audit, read_zip, read_folder

def digest(b): return hashlib.sha256(b).hexdigest()
def enc(v): return json.dumps(v,ensure_ascii=False).encode()
class FinalPackageTest(unittest.TestCase):
    def setUp(self):
        self.card={'name':'Iris','openings':['Hello','At dusk'],'note':'','private':False}
        self.files={'card.json':enc(self.card),'lore.json':enc({'entries':[{'id':1,'content':'Fog'}]}),'avatar.png':b'fixture-not-a-real-image'}
        self.plan={'complete':True,'files':{p:{'format':'json' if p.endswith('.json') else 'binary','sha256':digest(b),'checks':[],'forbidden':[]} for p,b in self.files.items()},'links':[['card.json','lore.json'],['card.json','avatar.png']],'unresolved':[]}
        self.plan['files']['card.json']['checks']=[{'pointer':'/name','op':'nonblank'},{'pointer':'/openings','op':'count','value':2},{'pointer':'/note','op':'equals','value':''},{'pointer':'/private','op':'equals','value':False}]
    def result(self): return audit(self.files,self.plan)
    def codes(self): return {f['code'] for f in self.result()['findings']}
    def changed(self): self.files['card.json']=enc(self.card);self.plan['files']['card.json']['sha256']=digest(self.files['card.json'])
    def test_exact_package(self):
        r=self.result();self.assertEqual(r['status'],'matched_declared_package');self.assertFalse(r['native_verified']);self.assertFalse(r['release_authorized'])
    def test_missing_file(self):
        del self.files['lore.json'];self.assertEqual(self.result()['status'],'blocked');self.assertIn('missing_file',self.codes());self.assertIn('missing_dependency',self.codes())
    def test_alternate_removed_even_with_new_digest(self):
        self.card['openings'].pop();self.changed();self.assertIn('field_check_failed',self.codes())
    def test_missing_optional_source_field(self):
        del self.card['note'];self.changed();self.assertIn('missing_field',self.codes())
    def test_false_not_integer(self):
        self.card['private']=0;self.changed();self.assertIn('field_check_failed',self.codes())
    def test_stale_reviewed_bytes(self):
        self.files['card.json']+=b' ';self.assertIn('byte_mismatch',self.codes())
    def test_undeclared_file(self):
        self.files['qa.json']=b'{}';self.assertEqual(self.result()['status'],'provisional');self.assertIn('unexpected_file',self.codes())
    def test_incomplete_plan(self):
        self.plan['complete']=False;self.assertEqual(self.result()['status'],'provisional')
    def test_no_digest(self):
        self.plan['files']['avatar.png']['sha256']=None;self.assertEqual(self.result()['status'],'provisional')
    def test_external_attachment_unknown(self):
        self.plan['unresolved']=['Remote portrait ID not verified'];self.assertEqual(self.result()['status'],'provisional')
    def test_explicit_placeholder_only(self):
        self.card['name']='[Name]';self.changed();self.plan['files']['card.json']['forbidden']=['[Name]'];self.assertIn('placeholder',self.codes())
    def test_duplicate_json(self):
        self.files['card.json']=b'{"name":"A","name":"B"}';self.plan['files']['card.json']['sha256']=digest(self.files['card.json']);self.assertIn('invalid_payload',self.codes())
    def test_bad_pointer(self):
        self.plan['files']['card.json']['checks']=[{'pointer':'/a~2b','op':'present'}];self.assertRaises(ValueError,self.result)
    def test_pointer_escape(self):
        self.card['a/b~c']={'x':0};self.changed();self.plan['files']['card.json']['checks']=[{'pointer':'/a~1b~0c/x','op':'equals','value':0}];self.assertEqual(self.result()['status'],'matched_declared_package')
    def test_zip_readback(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for p,b in self.files.items():z.writestr(p,b)
        self.assertEqual(read_zip(buf.getvalue()),self.files)
    def test_zip_duplicate(self):
        import warnings
        buf=io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with zipfile.ZipFile(buf,'w') as z:z.writestr('x',b'a');z.writestr('x',b'b')
        self.assertRaises(ValueError,read_zip,buf.getvalue())
    def test_zip_traversal(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:z.writestr('../x',b'a')
        self.assertRaises(ValueError,read_zip,buf.getvalue())
    def test_folder_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            for p,b in self.files.items():(Path(tmp)/p).write_bytes(b)
            self.assertEqual(read_folder(tmp),self.files)
    def test_empty_binary(self):
        self.files['avatar.png']=b'';self.plan['files']['avatar.png']['sha256']=digest(b'');self.assertIn('empty_file',self.codes())
    def test_empty_inventory(self):
        self.assertRaises(ValueError,audit,{},dict(self.plan,files={}))
    def test_unplanned_dependency(self):
        self.plan['links'].append(['card.json','script.js']);self.assertIn('missing_dependency',self.codes())
    def test_nonfinite_json(self):
        self.files['card.json']=b'{"x":1e999}';self.plan['files']['card.json']['sha256']=digest(self.files['card.json']);self.assertIn('invalid_payload',self.codes())
    def test_invalid_text(self):
        self.plan['files']['card.json']['format']='text';self.plan['files']['card.json']['checks']=[];self.files['card.json']=b'\xff';self.assertIn('invalid_payload',self.codes())
    def test_symlink_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'a').write_bytes(b'a');(root/'b').symlink_to(root/'a');self.assertRaises(ValueError,read_folder,root)
    def test_encoded_json_placeholder(self):
        self.files['card.json']=b'{"name":"\\u005bName]"}';row=self.plan['files']['card.json'];row.update(sha256=digest(self.files['card.json']),checks=[],forbidden=['[Name]']);self.assertIn('placeholder',self.codes())
    def test_whitespace_only_text(self):
        p='opening.md';self.files[p]=b' \n';self.plan['files'][p]={'format':'text','sha256':digest(self.files[p]),'checks':[],'forbidden':[]};self.assertIn('empty_file',self.codes())
    def test_explicit_intentionally_empty_field_file(self):
        p='optional.md';self.files[p]=b'';self.plan['files'][p]={'format':'text','sha256':digest(b''),'checks':[],'forbidden':[],'allow_empty':True};self.assertEqual(self.result()['status'],'matched_declared_package')
