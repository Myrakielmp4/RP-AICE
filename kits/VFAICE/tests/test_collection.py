import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from VFAICE_CORE.collection import audit_collection

def pack(kind,name,**kw):
    p={'schema':f'vflip_{kind}_v1','schema_version':1}
    body={'name':name,**kw}
    if kind=='lorebook':p.update({'entries':[],**body})
    else:p[{'character':'avatar','persona':'persona','world':'world'}[kind]]=body
    return p

def plan():
    return {'schema':'vfaice.collection/v1','resources':[
        {'key':'a','platform_id':'char-1','package':pack('character','A',worldId='world-1')},
        {'key':'w','platform_id':'world-1','package':pack('world','W',lorebookIds=['lb-1'],cast=[{'name':'A','existingAvatarId':'char-1'}])},
        {'key':'l','platform_id':'lb-1','package':pack('lorebook','L')},
        {'key':'p','package':pack('persona','P')}
    ]}

def codes(p):return {x['code'] for x in audit_collection(p)['findings']}
class Collection(unittest.TestCase):
    def test_inventory(self):
        r=audit_collection(plan());self.assertEqual(r['status'],'reviewable');self.assertEqual(r['counts']['resources'],4);self.assertEqual(r['counts']['resolved_links'],3);self.assertFalse(r['native_validated'])
    def test_duplicate_local_key(self):
        p=plan();p['resources'].append(copy.deepcopy(p['resources'][0]));self.assertIn('duplicate_key',codes(p));self.assertEqual(audit_collection(p)['status'],'blocked')
    def test_duplicate_platform_id(self):
        p=plan();p['resources'].append({'key':'a2','platform_id':'char-1','package':pack('character','B')});self.assertIn('ambiguous_platform_id',codes(p))
    def test_typed_ids(self):
        p=plan();p['resources'][2]['platform_id']='world-1';r=audit_collection(p);self.assertNotIn('ambiguous_platform_id',codes(p));self.assertIn('unresolved_native_reference',codes(p))
    def test_external(self):
        p=plan();p['resources'].pop(2);p['external']=[{'kind':'lorebook','platform_id':'lb-1'}];r=audit_collection(p);self.assertEqual(r['counts']['external_links'],1);self.assertNotIn('unresolved_native_reference',codes(p))
    def test_unknown_not_blocked(self):
        p=plan();p['resources'].pop(2);r=audit_collection(p);self.assertEqual(r['counts']['unresolved_links'],1);self.assertEqual(r['status'],'reviewable')
    def test_no_inferred_link_by_name(self):
        p=plan();del p['resources'][1]['package']['world']['cast'][0]['existingAvatarId'];r=audit_collection(p);self.assertEqual(r['counts']['resolved_links'],2);self.assertEqual(r['counts']['compact_cast_without_id'],1)
    def test_equal_package_different_key_order(self):
        p=plan();q=p['resources'][0]['package'];p['resources'].append({'key':'copy','package':dict(reversed(list(q.items())))});self.assertIn('duplicate_package',codes(p))
    def test_same_name_different_content(self):
        p=plan();p['resources'].append({'key':'different','package':pack('character','A',bio='changed')});self.assertIn('name_collision',codes(p));self.assertNotIn('duplicate_package',codes(p))
    def test_same_name_different_kind(self):
        p=plan();p['resources'][3]['package']['persona']['name']='A';self.assertNotIn('name_collision',codes(p))
    def test_unicode_casefold(self):
        p=plan();p['resources'][0]['package']['avatar']['name']='Écho';p['resources'].append({'key':'copy','package':pack('character','e\u0301CHO')});self.assertIn('name_collision',codes(p))
    def test_local_requires(self):
        p=plan();p['resources'][0]['requires']=['missing'];self.assertIn('missing_local_dependency',codes(p));self.assertEqual(audit_collection(p)['status'],'blocked')
    def test_self_requires(self):
        p=plan();p['resources'][0]['requires']=['a'];self.assertIn('self_dependency',codes(p))
    def test_cycle(self):
        p=plan();p['resources'][0]['requires']=['w'];p['resources'][1]['requires']=['a'];self.assertIn('local_dependency_cycle',codes(p))
    def test_native_cycle_allowed(self):self.assertNotIn('local_dependency_cycle',codes(plan()))
    def test_script_reuse(self):
        p=plan();e={'title':'script','content':'','contentKind':'script','scriptSource':'function run(context){return {text:"",state:null};}','activation':'constant'};p['resources'][2]['package']['entries']=[e];p['resources'].append({'key':'l2','package':pack('lorebook','Other',entries=[dict(e,priority=5)])});self.assertIn('reused_script_source',codes(p));self.assertNotIn('duplicate_package',codes(p))
    def test_write_reuse(self):
        p=plan();e={'title':'entry','content':'Same fact','activation':'auto'};p['resources'][2]['package']['entries']=[e];p['resources'].append({'key':'l2','package':pack('lorebook','Other',entries=[dict(e,keys=['x'])])});self.assertIn('reused_write_text',codes(p))
    def test_blank_not_duplicate(self):
        p=plan();e={'title':'empty','content':'','activation':'auto'};p['resources'][2]['package']['entries']=[e,e];self.assertNotIn('reused_write_text',codes(p))
    def test_foreign_blocked(self):
        p=plan();p['resources'][0]['package']={'schema':'foreign'};self.assertIn('unsupported_package',codes(p))
    def test_bad_native_blocked(self):
        p=plan();p['resources'][0]['package']['avatar']['bio']=42;self.assertIn('native_package_blocked',codes(p))
    def test_no_mutation(self):
        p=plan();q=copy.deepcopy(p);audit_collection(p);self.assertEqual(p,q)
    def test_no_private_content(self):
        p=plan();p['resources'][0]['package']['avatar']['bio']='secret literal';self.assertNotIn('secret literal',json.dumps(audit_collection(p)))
    def test_unknown_id_not_read_from_body(self):
        p=plan();del p['resources'][0]['platform_id'];p['resources'][0]['package']['avatar']['id']='char-1';self.assertIn('unresolved_native_reference',codes(p))
    def test_invalid_shape(self):
        p=plan();p['resources'][0]['requires']=[{}];self.assertEqual(audit_collection(p)['status'],'blocked')
    def test_template_cli(self):
        r=subprocess.run([sys.executable,'vfaice.py','audit-collection','templates/requests/collection.json.example'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'reviewable')
    def test_relative_file_cli(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);(path/'a.json').write_text(json.dumps(pack('character','A')));(path/'m.json').write_text(json.dumps({'schema':'vfaice.collection/v1','resources':[{'key':'a','file':'a.json'}]}));r=subprocess.run([sys.executable,'vfaice.py','audit-collection',str(path/'m.json')],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
    def test_file_escape_cli(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);(path/'m.json').write_text(json.dumps({'schema':'vfaice.collection/v1','resources':[{'key':'a','file':'../a.json'}]}));r=subprocess.run([sys.executable,'vfaice.py','audit-collection',str(path/'m.json')],capture_output=True,text=True);self.assertEqual(r.returncode,2)
