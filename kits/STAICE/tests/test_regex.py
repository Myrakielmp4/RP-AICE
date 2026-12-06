import unittest, copy, shutil
from STAICE_CORE.regex_tools import build_regex, audit_regex, audit_pipeline, preview_regex

class RegexTests(unittest.TestCase):
    def rule(self, **kw):
        return build_regex({'scriptName':'Example','findRegex':'/a/g','replaceString':'b',**kw})
    def test_safe_defaults(self):
        r=self.rule(); self.assertTrue(r['disabled']); self.assertTrue(r['markdownOnly']); self.assertEqual(r['placement'],[2]); self.assertFalse(r['runOnEdit'])
    def test_explicit_enable(self):
        with self.assertRaises(ValueError): self.rule(disabled=False)
        self.assertFalse(build_regex({'scriptName':'X','findRegex':'a','disabled':False},allow_enable=True)['disabled'])
    def test_unknown_fields_preserved_by_audit(self):
        r=self.rule(); r['future']=1; before=copy.deepcopy(r); self.assertTrue(audit_regex(r)['valid']); self.assertEqual(r,before)
    def test_invalid_types(self):
        for k,v in [('placement',[True]),('disabled',0),('minDepth',True),('substituteRegex',9),('trimStrings',[3]),('findRegex','')]:
            r=self.rule(); r[k]=v; self.assertFalse(audit_regex(r)['valid'],k)
    def test_depth_range(self):
        r=self.rule(); r.update(minDepth=5,maxDepth=2); self.assertFalse(audit_regex(r)['valid'])
    def test_irreversible_warning(self):
        r=self.rule(markdownOnly=False,promptOnly=False); self.assertIn('persistent_write',[x['rule'] for x in audit_regex(r)['findings']])
    def test_manual_only(self):
        r=self.rule(placement=[]); self.assertTrue(audit_regex(r)['valid']); self.assertIn('manual_only',[x['rule'] for x in audit_regex(r)['findings']])
    def test_html_warning(self):
        r=self.rule(replaceString='<img src=x onerror=alert(1)>'); self.assertIn('markup_review',[x['rule'] for x in audit_regex(r)['findings']])
    def test_duplicate_scope(self):
        r=self.rule(); a=audit_pipeline({'global':[r],'character':[r]}); self.assertIn('duplicate_id',[x['rule'] for x in a['findings']])
    def test_pipeline_order(self):
        a=audit_pipeline({'character':[self.rule(scriptName='C')],'preset':[self.rule(scriptName='P')],'global':[self.rule(scriptName='G')]}); self.assertEqual([x['name'] for x in a['order']],['G','P','C'])
    @unittest.skipUnless(shutil.which('node'),'optional Node.js not present')
    def test_global_preview(self):
        r=self.rule(); self.assertEqual(preview_regex(r,'a a')['output'],'b b')
    @unittest.skipUnless(shutil.which('node'),'optional Node.js not present')
    def test_named_and_trim(self):
        r=self.rule(findRegex='/(?<word>apple)/g',replaceString='$<word> {{match}}',trimStrings=['le']); self.assertEqual(preview_regex(r,'apple')['output'],'app app')
    @unittest.skipUnless(shutil.which('node'),'optional Node.js not present')
    def test_first_match(self):
        self.assertEqual(preview_regex(self.rule(findRegex='a'),'a a')['output'],'b a')
    @unittest.skipUnless(shutil.which('node'),'optional Node.js not present')
    def test_invalid_pattern(self):
        with self.assertRaises(ValueError): preview_regex(self.rule(findRegex='/(/g'),'a')
    def test_macros_refused(self):
        with self.assertRaises(ValueError): preview_regex(self.rule(findRegex='{{char}}',substituteRegex=2),'a')
    def test_output_macro_refused(self):
        with self.assertRaises(ValueError): preview_regex(self.rule(replaceString='{{user}}'),'a')
    def test_large_input_refused(self):
        with self.assertRaises(ValueError): preview_regex(self.rule(),'a'*20001)
    @unittest.skipUnless(shutil.which('node'),'optional Node.js not present')
    def test_timeout(self):
        with self.assertRaises(ValueError): preview_regex(self.rule(findRegex='/^(a+)+$/'),'a'*5000+'!')

    def test_native_inspect(self):
        from STAICE_CORE.native import inspect
        self.assertEqual(inspect(self.rule())['kind'],'regex')
    def test_cli_build_audit(self):
        import tempfile, json, subprocess, sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); req=p/'req.json'; out=p/'out.json'; req.write_text(json.dumps({'scriptName':'Test','findRegex':'a'}))
            args=[sys.executable,'staice.py','build-regex',str(req),str(out)]
            subprocess.run(args,check=True,capture_output=True)
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
            r=subprocess.run([sys.executable,'staice.py','audit-regex',str(out)],check=True,capture_output=True,text=True)
            self.assertTrue(json.loads(r.stdout)['valid'])
