import unittest, copy
from STAICE_CORE.automation import build_qr, audit_qr, inspect_script, audit_links

class Automation(unittest.TestCase):
    def test_native_shape(self):
        q=build_qr('Example',[{'label':'Read','message':'/getvar staice_demo | /echo {{pipe}}'}]); self.assertEqual(q['version'],2); self.assertEqual(q['idIndex'],1); self.assertFalse(q['injectInput']); self.assertTrue(q['qrList'][0]['preventAutoExecute']); self.assertFalse(q['qrList'][0]['executeBeforeGeneration']); self.assertTrue(audit_qr(q)['valid'])
    def test_no_automatic_by_default(self):
        with self.assertRaises(ValueError): build_qr('Example',[{'label':'Write','message':'/setvar key=x 1','executeOnAi':True}])
    def test_explicit_automatic(self):
        q=build_qr('Example',[{'label':'Write','message':'/setvar key=x 1','executeOnAi':True}],allow_auto=True); self.assertIn('auto_mutation', {f['rule'] for f in audit_qr(q)['findings']})
    def test_bad_ids(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a'},{'label':'B','message':'/echo b'}]); q['qrList'][1]['id']=1; self.assertFalse(audit_qr(q)['valid'])
    def test_invalid_boolean(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a'}]); q['qrList'][0]['executeOnAi']='false'; self.assertFalse(audit_qr(q)['valid'])
    def test_duplicate_label(self):
        with self.assertRaises(ValueError): build_qr('Example',[{'label':'A','message':'/echo a'},{'label':'A','message':'/echo b'}])
    def test_unknown_builder_field(self):
        with self.assertRaises(ValueError): build_qr('Example',[{'label':'A','message':'/echo a','mystery':42}])
    def test_read_only(self):
        r=inspect_script('/getvar staice_demo | /echo {{pipe}}'); self.assertEqual(r['commands'],['getvar','echo']); self.assertEqual(r['effect'],'read_only')
    def test_escape_pipe(self):
        r=inspect_script(r'/echo A \| B | /echo C'); self.assertEqual(r['commands'],['echo','echo'])
    def test_closure_not_certified(self):
        r=inspect_script('/if left=1 right=1 rule=eq {: /echo yes | /echo again :}'); self.assertEqual(r['effect'],'unknown')
    def test_global(self):
        self.assertEqual(inspect_script('/setglobalvar key=x 1')['effect'],'global_write')
    def test_unknown(self):
        self.assertEqual(inspect_script('/someextension foo')['effect'],'unknown')
    def test_macro_write_not_read_only(self):
        self.assertEqual(inspect_script('/echo {{.x = 1}}')['effect'],'unknown')
    def test_plain_auto_sends(self):
        q=build_qr('Example',[{'label':'A','message':'Hello','executeOnAi':True}],allow_auto=True); self.assertIn('auto_send', {f['rule'] for f in audit_qr(q)['findings']})
    def test_disabled_send(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a'}]); q['disableSend']=True; self.assertIn('script_inserted', {f['rule'] for f in audit_qr(q)['findings']})
    def test_input_injection(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a'}]); q['injectInput']=True; self.assertIn('input_injection', {f['rule'] for f in audit_qr(q)['findings']})
    def test_links(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a','automationId':'demo'}],allow_auto=True); w={'entries':{'0':{'automationId':'missing'},'1':{'automationId':'demo'}}}; r=audit_links([q], [w]); self.assertIn('missing_qr',{f['rule'] for f in r['findings']}); self.assertEqual(r['matched'],['demo'])
    def test_duplicate_automation(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a','automationId':'demo'}],allow_auto=True); r=audit_links([q,q],[]); self.assertIn('duplicate_automation',{f['rule'] for f in r['findings']})
    def test_context_dependency(self):
        q=build_qr('Example',[{'label':'A','message':'/echo a','contextList':[{'set':'Missing','isChained':True}]}]); r=audit_links([q],[]); self.assertIn('missing_context_set',{f['rule'] for f in r['findings']})
    def test_immutable(self):
        rows=[{'label':'A','message':'/echo a'}]; old=copy.deepcopy(rows); q=build_qr('Example',rows); audit_qr(q); self.assertEqual(rows,old)
    def test_cli_build_and_inspect(self):
        import tempfile, pathlib, subprocess, sys, json
        with tempfile.TemporaryDirectory() as d:
            src=pathlib.Path(d)/'source.json'; out=pathlib.Path(d)/'qr.json'
            src.write_text(json.dumps({'name':'Test','rows':[{'label':'Test','message':'/echo hello'}]}))
            args=[sys.executable,'staice.py']; subprocess.run(args+['build-qr',str(src),str(out)],check=True,capture_output=True)
            for command in ('inspect','audit-qr'):
                r=subprocess.run(args+[command,str(out)],check=True,capture_output=True,text=True);self.assertTrue(json.loads(r.stdout)['valid'])
            r=subprocess.run(args+['build-qr',str(src),str(out)],capture_output=True);self.assertEqual(r.returncode,2)
    def test_template(self):
        import json,pathlib
        q=json.loads(pathlib.Path('templates/stscript/quick-reply-v2.json').read_text()); self.assertTrue(audit_qr(q)['valid']); self.assertFalse(any(row[k] for row in q['qrList'] for k in ('executeOnStartup','executeOnAi','executeOnUser','executeBeforeGeneration')))
    def test_leading_whitespace_unknown(self):
        self.assertEqual(inspect_script(' /echo a')['effect'],'unknown')
