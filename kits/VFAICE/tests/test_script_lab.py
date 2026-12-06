import copy, json, shutil, subprocess, unittest
from pathlib import Path
from VFAICE_CORE.script_lab import audit_script_trace, make_script_lab

SCHEMA='vfaice.script-observations/v1'
def trace(*rows, **kw): return dict(schema=SCHEMA, observations=list(rows), **kw)
def row(**kw):
    return dict(chat='chat-A', entry='A', branch='main', event='normal', status='executed', **{}) | kw

def run(n=1, **kw):
    return row(input_state=None if n==1 else {'count':n-1}, output={'text':'test','state':{'count':n}}, messageCount=n, **{}) | kw

def codes(report):return {x['code'] for x in report['findings']}
class ScriptLab(unittest.TestCase):
    def test_chain(self):
        r=audit_script_trace(trace(run(),run(2)))
        self.assertEqual(r['matched_transitions'],1);self.assertEqual(r['findings'],[])
        self.assertFalse(r['runtime_verified'])
    def test_state_mismatch(self): self.assertIn('state_mismatch',codes(audit_script_trace(trace(run(),run(3)))))
    def test_null_first(self): self.assertIn('first_state_nonnull',codes(audit_script_trace(trace(run(2,event='first')))))
    def test_unknown_first(self): self.assertNotIn('first_state_nonnull',codes(audit_script_trace(trace(run(2)))))
    def test_null_state(self):
        a=run(output={'text':'','state':None});b=run(input_state=None)
        self.assertEqual(audit_script_trace(trace(a,b))['matched_transitions'],1)
    def test_isolation(self):
        r=audit_script_trace(trace(run(),run(entry='B'),run(chat='chat-B'),run(2)))
        self.assertEqual(r['matched_transitions'],1);self.assertEqual(r['streams'],3)
    def test_branch(self): self.assertEqual(audit_script_trace(trace(run(),run(2,branch='alt')))['matched_transitions'],0)
    def test_skip(self): self.assertEqual(audit_script_trace(trace(run(),row(status='skipped'),run(2)))['matched_transitions'],1)
    def test_gap(self): self.assertEqual(audit_script_trace(trace(run(),row(status='unavailable'),run(3)))['matched_transitions'],0)
    def test_regenerate(self):
        r=audit_script_trace(trace(run(),run(1,event='regenerate'),run(2)))
        self.assertEqual(r['matched_transitions'],1);self.assertNotIn('state_mismatch',codes(r))
    def test_skip_regenerate_breaks(self): self.assertEqual(audit_script_trace(trace(run(),row(status='skipped',event='regenerate'),run(4)))['matched_transitions'],0)
    def test_missing_state(self): self.assertIn('output_state_missing',codes(audit_script_trace(trace(run(output={'text':''})))))
    def test_bad_text(self): self.assertIn('output_text_type',codes(audit_script_trace(trace(run(output={'text':1,'state':None})))))
    def test_missing_input(self):
        a=run();del a['input_state'];r=audit_script_trace(trace(a,run(2)))
        self.assertIn('input_state_unavailable',codes(r));self.assertEqual(r['matched_transitions'],1)
    def test_bad_output_breaks(self): self.assertEqual(audit_script_trace(trace(run(),run(output={'text':''}),run(2)))['matched_transitions'],0)
    def test_bool_distinct(self): self.assertIn('state_mismatch',codes(audit_script_trace(trace(run(output={'text':'','state':True}),run(input_state=1)))))
    def test_numeric_equal(self): self.assertEqual(audit_script_trace(trace(run(output={'text':'','state':1}),run(input_state=1.0)))['matched_transitions'],1)
    def test_budget(self):
        r=audit_script_trace(trace(run(output={'text':'é','state':{'x':'é'}}),budgets={'text_bytes':1,'state_bytes':2}))
        self.assertIn('local_text_budget',codes(r));self.assertIn('local_state_budget',codes(r));self.assertFalse(r['platform_limits_verified'])
    def test_repeated_count_not_error(self): self.assertNotIn('state_mismatch',codes(audit_script_trace(trace(run(),run(2,messageCount=1)))))
    def test_invalid_identity(self):
        with self.assertRaises(ValueError):audit_script_trace(trace(run(entry='')))
    def test_invalid_event(self):
        with self.assertRaises(ValueError):audit_script_trace(trace(run(event='guess')))
    def test_invalid_budget(self):
        with self.assertRaises(ValueError):audit_script_trace(trace(run(),budgets={'text_bytes':True}))
    def test_no_mutation(self):
        d=trace(run(),run(2));old=copy.deepcopy(d);audit_script_trace(d);self.assertEqual(d,old)
    def test_lab_native(self):
        d=make_script_lab();self.assertEqual(d['schema'],'vflip_lorebook_v1');self.assertEqual(len(d['entries']),2)
        self.assertTrue(all(e['contentKind']=='script' and e['activation']=='constant' and e['probability']==100 for e in d['entries']))
        self.assertNotEqual(d['entries'][0]['scriptSource'],d['entries'][1]['scriptSource'])
    @unittest.skipUnless(shutil.which('node'),'optional local Node test of toolkit-owned probe')
    def test_owned_probes(self):
        a,b=[e['scriptSource'] for e in make_script_lab()['entries']]
        # Only the toolkit's own static source is executed, never an uploaded script.
        for source,label in [(a,'A'),(b,'B')]:
            js=source+'\nconst first=run({state:null,messageCount:3});const next=run({state:first.state,messageCount:3});const reset=run({state:{owner:"other",count:99},messageCount:4});console.log(JSON.stringify([first,next,reset]));'
            p=subprocess.run(['node','-e',js],capture_output=True,text=True,check=True,timeout=5)
            result=json.loads(p.stdout);self.assertEqual([x['state']['count'] for x in result],[1,2,1]);self.assertTrue(all(x['state']['owner']==label for x in result))
            self.assertIn('input=null',result[0]['text']); self.assertIn('input=own',result[1]['text']); self.assertIn('input=foreign',result[2]['text'])
