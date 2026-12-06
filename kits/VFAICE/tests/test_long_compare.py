import copy, hashlib, json, unittest
from VFAICE_CORE.trace_audit import compare_long_traces, SCHEMA, _hash, BEHAVIOR_SCHEMA

def trace(n=5):
    return {'schema':SCHEMA,'turns':[{'role':role,'content':text} for i in range(1,n+1) for role,text in [('user',f'Check marker {i}.'),('assistant',f'Mara records marker {i}.')]]}

def annotated(t, status, ident='agency', criterion='agency', turn=2):
    t=copy.deepcopy(t)
    t['behavior_review']={'schema':BEHAVIOR_SCHEMA,'source_sha256':_hash(t),'reviewed_turns':list(range(1,len(t['turns'])+1)), 'observations':[], 'assessments':[{'id':ident,'criterion':criterion,'status':status,'reason':'Synthetic review of the observed reply.','evidence':[{'turn':turn,'start':0,'quote':t['turns'][turn-1]['content']}]}]}
    return t

def request(n=5):
    a=annotated(trace(n),'concern'); b=trace(n);b['turns'][1]['content']='Mara waits for the visitor.';b=annotated(b,'supported')
    conditions={'platform_version':'fixture','model':'fixture','settings':'fixture settings','persona':'fixture persona','scenario':'harbor','opening':'At the harbor','context':'fixture context','mode':'roleplay','sampling':'fixture sampling'}
    def side(t,text):return {'trace':t,'trace_sha256':_hash(t),'conditions':copy.deepcopy(conditions),'resources':[{'id':'mara','kind':'character','text':text}]}
    return {'schema':'rp-aice.long-comparison/v1','mode':'revision','before':side(a,'Mara directs the visitor.'),'after':side(b,'Mara waits for the visitor.'),'checkpoints':[{'id':'agency-check','before':'agency','after':'agency','reason':'Same autonomy test.'}]}

def refresh(r,side):r[side]['trace_sha256']=_hash(r[side]['trace'])

class LongComparison(unittest.TestCase):
    def test_revision(self):
        x=compare_long_traces(request());self.assertEqual(x['comparison_status'],'matched_declared_conditions');self.assertEqual(x['checkpoints'][0]['classification'],'improvement_candidate');self.assertFalse(x['causality_verified']);self.assertFalse(x['automatic_grade'])
    def test_long_2000(self):
        x=compare_long_traces(request(2000));self.assertEqual(x['prompt_alignment']['matched_exchanges'],2000);self.assertEqual(x['histories']['after']['assistant_replies'],2000)
    def test_long_500(self):self.assertEqual(compare_long_traces(request(500))['prompt_alignment']['matched_exchanges'],500)
    def test_long_100(self):self.assertEqual(compare_long_traces(request(100))['prompt_alignment']['matched_exchanges'],100)
    def test_changed_condition(self):
        r=request();r['after']['conditions']['model']='different';x=compare_long_traces(r);self.assertEqual(x['comparison_status'],'descriptive_only');self.assertEqual(x['checkpoints'][0]['classification'],'observed_difference');self.assertIn('model',x['conditions']['different'])
    def test_missing_condition(self):
        r=request();del r['after']['conditions']['settings'];x=compare_long_traces(r);self.assertIn('settings',x['conditions']['unknown']);self.assertEqual(x['comparison_status'],'descriptive_only')
    def test_different_prompt(self):
        r=request();t=trace();t['turns'][0]['content']='Different choice.';r['after']['trace']=annotated(t,'supported');refresh(r,'after');x=compare_long_traces(r);self.assertFalse(x['prompt_alignment']['all_exact']);self.assertEqual(x['checkpoints'][0]['classification'],'observed_difference')
    def test_different_lengths(self):
        r=request();r['after']['trace']=annotated(trace(6),'supported');refresh(r,'after');x=compare_long_traces(r);self.assertFalse(x['prompt_alignment']['all_exact']);self.assertEqual(x['prompt_alignment']['after_only_exchanges'],1)
    def test_fork_exact(self):
        r=request();r['mode']='branch';r['fork_after_message']=1;x=compare_long_traces(r);self.assertEqual(x['common_prefix_messages'],1);self.assertEqual(x['checkpoints'][0]['classification'],'observed_difference')
    def test_wrong_fork(self):
        r=request();r.update(mode='branch',fork_after_message=2);self.assertRaises(ValueError,compare_long_traces,r)
    def test_opening(self):
        r=request();r['mode']='opening';r['after']['conditions']['opening']='In the market';x=compare_long_traces(r);self.assertEqual(x['comparison_status'],'descriptive_only')
    def test_unchanged_opening(self):
        r=request();r['mode']='opening';self.assertRaises(ValueError,compare_long_traces,r)
    def test_digest_mismatch(self):
        r=request();r['before']['trace_sha256']='0'*64;self.assertRaises(ValueError,compare_long_traces,r)
    def test_duplicate_checkpoint(self):
        r=request();r['checkpoints']*=2;self.assertRaises(ValueError,compare_long_traces,r)
    def test_criterion_mismatch(self):
        r=request();r['after']['trace']=annotated(trace(),'supported',criterion='voice');refresh(r,'after');self.assertRaises(ValueError,compare_long_traces,r)
    def test_missing_assessment(self):
        r=request();r['after']['trace']=trace();refresh(r,'after');self.assertRaises(ValueError,compare_long_traces,r)
    def test_no_assessments(self):
        r=request();r['checkpoints']=[];x=compare_long_traces(r);self.assertEqual(x['checkpoints'],[]);self.assertFalse(x['quality_verified'])
    def test_unmatched_evidence_positions(self):
        r=request();r['after']['trace']=annotated(trace(),'supported',turn=4);refresh(r,'after');x=compare_long_traces(r);self.assertEqual(x['checkpoints'][0]['classification'],'observed_difference')
    def test_regression(self):
        r=request();r['before'],r['after']=r['after'],r['before'];x=compare_long_traces(r);self.assertEqual(x['checkpoints'][0]['classification'],'regression_candidate')
    def test_resource_change(self):
        x=compare_long_traces(request());self.assertEqual(x['resource_changes'][0]['status'],'changed');self.assertFalse(x['resource_changes'][0]['activation_verified'])
    def test_attribution(self):
        r=request();r['attributions']=[{'checkpoint':'agency-check','side':'before','resource':'mara','resource_sha256':_hash(r['before']['resources'][0]),'start':0,'quote':'Mara directs','reason':'Potential contributing instruction.'}];x=compare_long_traces(r);self.assertEqual(x['attributions'][0]['status'],'reviewer_hypothesis');self.assertFalse(x['attributions'][0]['cause_verified'])
    def test_stale_attribution(self):
        r=request();r['attributions']=[{'checkpoint':'agency-check','side':'before','resource':'mara','resource_sha256':_hash(r['before']['resources'][0]),'start':0,'quote':'Not present','reason':'Hypothesis.'}];self.assertRaises(ValueError,compare_long_traces,r)
    def test_identical_resources(self):
        r=request();r['after']['resources']=copy.deepcopy(r['before']['resources']);x=compare_long_traces(r);self.assertEqual(x['comparison_status'],'descriptive_only')
    def test_invalid_fork_type(self):
        r=request();r.update(mode='branch',fork_after_message=True);self.assertRaises(ValueError,compare_long_traces,r)
    def test_no_mutation(self):
        r=request();old=copy.deepcopy(r);compare_long_traces(r);self.assertEqual(r,old)
    def test_duplicate_resource(self):
        r=request();r['before']['resources']*=2;self.assertRaises(ValueError,compare_long_traces,r)
    def test_unknown_status(self):
        r=request();r['after']['trace']=annotated(trace(),'uncertain');refresh(r,'after');self.assertEqual(compare_long_traces(r)['checkpoints'][0]['classification'],'unresolved')
    def test_same_status(self):
        r=request();t=trace();t['turns'][1]['content']='Mara still directs the visitor.';r['after']['trace']=annotated(t,'concern');refresh(r,'after');self.assertEqual(compare_long_traces(r)['checkpoints'][0]['classification'],'concern_retained')
    def test_incomplete_coverage(self):
        r=request();r['before']['trace']['behavior_review']['reviewed_turns'].remove(1);refresh(r,'before');self.assertEqual(compare_long_traces(r)['checkpoints'][0]['classification'],'observed_difference')
    def test_strict_json(self):self.assertRaises(ValueError,compare_long_traces,'{"schema":"a","schema":"b"}')
    def test_same_transcript_different_review(self):
        r=request();r['after']['trace']=annotated(trace(),'supported');refresh(r,'after');x=compare_long_traces(r);self.assertEqual(x['comparison_status'],'descriptive_only');self.assertEqual(x['checkpoints'][0]['classification'],'observed_difference')
    def test_stale_resource_digest(self):
        r=request();row=r['before']['resources'][0];r['attributions']=[{'checkpoint':'agency-check','side':'before','resource':'mara','resource_sha256':_hash(row),'start':0,'quote':'Mara directs','reason':'Potential contributing instruction.'}];row['text']+=' New text.';self.assertRaises(ValueError,compare_long_traces,r)
    def test_file_read(self):
        import tempfile
        from pathlib import Path
        from VFAICE_CORE.trace_audit import read_long_comparison
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'request.json';p.write_text(json.dumps(request()),encoding='utf-8');self.assertEqual(read_long_comparison(p)['comparison_status'],'matched_declared_conditions');self.assertRaises(ValueError,read_long_comparison,Path(d))
    def test_input_budget(self):
        from VFAICE_CORE.trace_audit import MAX_COMPARISON_BYTES
        self.assertRaises(ValueError,compare_long_traces,' '* (MAX_COMPARISON_BYTES+1))
    def test_resource_kind_conflict(self):
        r=request();r['after']['resources'][0]['kind']='script';self.assertRaises(ValueError,compare_long_traces,r)

    def test_change_outside_checkpoint_is_not_improvement(self):
        r=request(); t=trace();t['turns'][3]['content']='A different response elsewhere.'
        r['after']['trace']=annotated(t,'supported');refresh(r,'after')
        x=compare_long_traces(r);self.assertEqual(x['comparison_status'],'matched_declared_conditions');self.assertEqual(x['checkpoints'][0]['classification'],'observed_difference')
    def test_change_outside_checkpoint_is_not_regression(self):
        r=request();t=trace();t['turns'][3]['content']='A different response elsewhere.'
        r['after']['trace']=annotated(t,'supported');refresh(r,'after');r['before'],r['after']=r['after'],r['before']
        self.assertEqual(compare_long_traces(r)['checkpoints'][0]['classification'],'observed_difference')
    def test_user_only_evidence_cannot_prove_changed_reply(self):
        r=request();r['before']['trace']=annotated(trace(),'concern',turn=1);refresh(r,'before');t=trace();t['turns'][1]['content']='Mara waits.';r['after']['trace']=annotated(t,'supported',turn=1);refresh(r,'after')
        self.assertEqual(compare_long_traces(r)['checkpoints'][0]['classification'],'observed_difference')
