import copy, json, pathlib, subprocess, sys, tempfile, unittest
from STAICE_CORE.batch import audit_batch
from STAICE_CORE.native import card, world
from STAICE_CORE.automation import build_qr
ROOT=pathlib.Path(__file__).resolve().parents[1]

def item(ident='c', kind='card-v2', content=None, **extra):
    return dict(id=ident,kind=kind,content=card({'name':'A','description':'Example'}) if content is None else content,**extra)

def audit(*items):return audit_batch({'items':list(items)})

class BatchTests(unittest.TestCase):
    def test_native_candidate(self):
        r=audit(item());self.assertTrue(r['valid']);self.assertEqual(r['items'][0]['status'],'candidate');self.assertEqual(r['counts']['candidate'],1)
    def test_foreign_kind_rejected(self):
        self.assertRaises(ValueError,audit,item(kind='jaice-bot'))
    def test_shape_mismatch(self):
        r=audit(item(kind='world-info',target_name='World'));self.assertFalse(r['valid']);self.assertEqual(r['items'][0]['status'],'blocked')
    def test_unknown_record_fields_rejected(self):
        self.assertRaises(ValueError,audit,item(source='foreign'))
    def test_duplicate_registry_id(self):self.assertRaises(ValueError,audit,item(),item())
    def test_empty_registry_rejected(self):self.assertRaises(ValueError,audit)
    def test_duplicate_payload_no_merge(self):
        a=item();b=item('b');r=audit(a,b);self.assertEqual(len(r['items']),2);self.assertEqual(r['items'][1]['duplicate_of'],'c');self.assertTrue(r['review_required']);self.assertEqual(r['items'][0]['status'],'review')
    def test_canonical_json_digest(self):
        a=item();b=item('b',content=dict(reversed(list(a['content'].items()))));r=audit(a,b);self.assertEqual(r['items'][0]['sha256'],r['items'][1]['sha256'])
    def test_same_name_different_content(self):
        r=audit(item(),item('b',content=card({'name':'a','description':'Other'})));self.assertEqual(r['name_collisions'],[['c','b']]);self.assertEqual(r['counts']['review'],2)
    def test_distinct_explicit_targets(self):
        r=audit(item(target_name='a.json'),item('b',content=card({'name':'A','description':'Different'}),target_name='b.json'));self.assertFalse(r['name_collisions'])
    def test_world_name_explicit(self):
        self.assertRaises(ValueError,audit,item(kind='world-info',content=world([])))
    def test_dependency_missing(self):
        r=audit(item(requires=['w']));self.assertFalse(r['valid']);self.assertIn('missing_dependency',r['items'][0]['issues'])
    def test_dependency_blocked_transitive(self):
        r=audit(item('c',requires=['w']),item('w',kind='world-info',content={'entries':None},target_name='World',requires=['q']),item('q',kind='quick-reply-v2',content=build_qr('Set',[{'label':'Run','message':'Hello'}])));self.assertEqual(r['counts']['blocked'],2);self.assertIn('blocked_dependency',r['items'][0]['issues'])
    def test_dependency_present(self):
        r=audit(item(requires=['w']),item('w',kind='world-info',content=world([]),target_name='World'));self.assertTrue(r['valid'])
    def test_self_dependency_invalid(self):self.assertRaises(ValueError,audit,item(requires=['c']))
    def test_duplicate_dependency_invalid(self):self.assertRaises(ValueError,audit,item(requires=['w','w']))
    def test_malformed_content_no_exception_leak(self):
        r=audit(item(content={'spec':'chara_card_v2','data':{'secret':'PRIVATE'}}));self.assertFalse(r['valid']);self.assertNotIn('PRIVATE',json.dumps(r))
    def test_warning_requires_review(self):
        r=audit(item('w','world-info',world([{'content':'Lore'}]),target_name='World'));self.assertTrue(r['valid']);self.assertEqual(r['items'][0]['status'],'review')
    def test_qr(self):
        r=audit(item('q','quick-reply-v2',build_qr('Set',[{'label':'Test','message':'Hello'}])));self.assertTrue(r['valid'])
    def test_input_immutable(self):
        a={'items':[item()]};b=copy.deepcopy(a);audit_batch(a);self.assertEqual(a,b)
    def test_no_payload_or_name_in_report(self):
        r=audit(item(content=card({'name':'PRIVATE_NAME','description':'PRIVATE_BODY'})));s=json.dumps(r);self.assertNotIn('PRIVATE_NAME',s);self.assertNotIn('PRIVATE_BODY',s);self.assertNotIn('content',r['items'][0])
    def test_preset_native_audit(self):
        from test_prompts import preset
        p=preset();p['proxy_password']='PRIVATE_SECRET'
        r=audit(item('p','chat-preset',p,target_name='Preset'));self.assertTrue(r['valid']);self.assertEqual(r['items'][0]['status'],'review');self.assertNotIn('PRIVATE_SECRET',json.dumps(r))
    def test_preset_invalid(self):
        r=audit(item('p','chat-preset',{},target_name='Preset'));self.assertFalse(r['valid'])
    def test_nonfinite_json_blocked(self):
        c=card({'name':'A'});c['data']['extensions']['value']=float('nan');r=audit(item(content=c));self.assertFalse(r['valid']);self.assertIsNone(r['items'][0]['sha256'])
    def test_template(self):
        r=audit_batch(json.loads((ROOT/'templates/batch/request.json.example').read_text()));self.assertTrue(r['valid']);self.assertEqual(r['counts']['candidate'],2)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'request.json';p.write_text(json.dumps({'items':[item()]}));r=subprocess.run([sys.executable,str(ROOT/'staice.py'),'audit-batch',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertTrue(json.loads(r.stdout)['valid'])
