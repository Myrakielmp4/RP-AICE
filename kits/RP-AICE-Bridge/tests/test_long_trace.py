"""Synthetic long histories; no model or native service is invoked."""
import copy, hashlib, json, unittest, tempfile
from pathlib import Path
from bridge_core.trace_audit import audit_trace, audit_long_trace, read_long_trace, MAX_LONG_BYTES


SCHEMA='accaice.roleplay-transcript/v1'

def trace(n):
    return {'schema': SCHEMA,'turns':[{'role': role,'content': text} for i in range(1,n+1) for role,text in [('user',f'Inspect marker {i}.'),('assistant',f'Marker {i} is recorded in the ledger.')] ]}


def obs(t,n,ident,value=True,op='observe',**kw):
    o={'id':ident,'turn':n,'start':0,'quote':t['turns'][n-1]['content'],'actor':'Mara','dimension':'possession','key':'key','operation':op}
    if op!='invalidate':o['value']=value
    o.update(kw);return o


def reviewed(t, observations=(), missing=(), assessments=()):
    t=copy.deepcopy(t)
    t['behavior_review']={'schema':'rp-aice.behavior-review/v1','source_sha256':hashlib.sha256(json.dumps(t,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest(),'reviewed_turns':[n for n in range(1,len(t['turns'])+1) if n not in missing],'observations':list(observations),'assessments':list(assessments)}
    return t

class LongTrace(unittest.TestCase):
    def test_sizes(self):
        for n in (100,500,2000):
            with self.subTest(n=n):
                r=audit_long_trace(trace(n));self.assertEqual(r['assistant_replies'],n);self.assertEqual(len(r['longitudinal']['windows']),(n+99)//100);self.assertEqual(r['longitudinal']['windows'][-1]['end_exchange'],n)
    def test_legacy_limit(self):self.assertRaises(ValueError,audit_trace,trace(301))
    def test_long_limit(self):self.assertRaises(ValueError,audit_long_trace,trace(2001))
    def test_no_truncation(self):
        r=audit_long_trace(trace(501));self.assertEqual(sum(w['exchange_count'] for w in r['longitudinal']['windows']),501)
    def test_exact_fingerprint(self):
        t=trace(500);r=audit_long_trace(t);self.assertEqual(r['transcript_sha256'],hashlib.sha256(json.dumps(t,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest())
    def test_conflict_across_windows(self):
        t=trace(500);r=audit_long_trace(reviewed(t,[obs(t,2,'first'),obs(t,1000,'last',False)]));f=r['behavior_review']['findings'][0];self.assertEqual(f['code'],'TRACE_STATE_CONFLICT');self.assertEqual(f['previous_turn'],2);self.assertEqual(r['longitudinal']['cross_window_state_findings'],[f]);self.assertEqual(r['longitudinal']['windows'][-1]['state_finding_count'],1)
    def test_transition_across_windows(self):
        t=trace(500);r=audit_long_trace(reviewed(t,[obs(t,2,'a'),obs(t,1000,'b',False,'change',previous=True)]));self.assertEqual(r['behavior_review']['findings'],[]);self.assertEqual(r['behavior_review']['final_observed_state'][0]['value'],False)
    def test_gap_across_windows(self):
        t=trace(500);r=audit_long_trace(reviewed(t,[obs(t,2,'a'),obs(t,1000,'b',False)],missing=[301]));self.assertEqual(r['behavior_review']['findings'][0]['code'],'TRACE_STATE_UNREVIEWED_GAP');self.assertEqual(r['longitudinal']['windows'][1]['reviewed_message_count'],199)
    def test_recurrence_across_windows(self):
        t=trace(500);s='The same long passage returns unchanged across the harbor.'
        for i in (1,250,500):t['turns'][2*i-1]['content']=s
        r=audit_long_trace(t);fs=[f for f in r['findings'] if f['code']=='TRACE_RECURRING_REPLY'];self.assertEqual(len(fs),1);self.assertEqual(fs[0]['assistant_turns'],[1,250,500]);self.assertEqual(sum(w['repetition_affected_exchanges'] for w in r['longitudinal']['windows']),3)
    def test_adjacent_repetition_crosses_boundary(self):
        t=trace(101);s='The lantern stands beside the closed wooden gate.'
        for i in (99,100,101):t['turns'][2*i-1]['content']=s
        r=audit_long_trace(t);self.assertEqual([w['repetition_affected_exchanges'] for w in r['longitudinal']['windows']],[2,1])
    def test_annotation_source_changed(self):
        t=reviewed(trace(500));t['turns'][-1]['content']='Changed.';self.assertRaises(ValueError,audit_long_trace,t)
    def test_unknown_coverage(self):
        r=audit_long_trace(trace(100));self.assertIsNone(r['longitudinal']['windows'][0]['reviewed_message_count']);self.assertIsNone(r['longitudinal']['windows'][0]['state_finding_count']);self.assertFalse(r['longitudinal']['native_memory_verified'])
    def test_reviewed_zero_is_not_unknown(self):
        t=trace(100);r=audit_long_trace(reviewed(t,missing=range(1,201)));self.assertEqual(r['longitudinal']['windows'][0]['reviewed_message_count'],0)
    def test_assessment_evidence_is_partitioned(self):
        t=trace(101);a={'id':'voice','criterion':'voice','status':'concern','reason':'Review changes in register.','evidence':[{'turn':2,'start':0,'quote':t['turns'][1]['content']},{'turn':202,'start':0,'quote':t['turns'][201]['content']}]};r=audit_long_trace(reviewed(t,assessments=[a]));self.assertEqual([w['assessment_ids'] for w in r['longitudinal']['windows']],[['voice'],['voice']])
    def test_invalid_window(self):
        for x in (0,301,True,1.5,'100'):
            with self.subTest(x=x):self.assertRaises(ValueError,audit_long_trace,trace(2),window_size=x)
    def test_custom_window(self):
        r=audit_long_trace(trace(7),window_size=3);self.assertEqual([(w['start_exchange'],w['end_exchange']) for w in r['longitudinal']['windows']],[(1,3),(4,6),(7,7)])
    def test_invalid_role_not_dropped(self):
        t=trace(500);t['turns'][601]['role']='tool';self.assertRaises(ValueError,audit_long_trace,t)
    def test_no_auto_grade(self):
        r=audit_long_trace(trace(100));self.assertFalse(r['longitudinal']['quality_trend_verified']);self.assertFalse(r['runtime_platform_verified'])
    def test_large_review(self):
        t=trace(1100);o=[obs(t,n,f'obs-{n}',key=f'key-{n}') for n in range(1,2201)];r=audit_long_trace(reviewed(t,o));self.assertEqual(r['behavior_review']['observation_count'],2200)
    def test_strict_json(self):self.assertRaises(ValueError,audit_long_trace,'{"schema":"a","schema":"b"}')
    def test_no_mutation(self):
        t=reviewed(trace(101));before=copy.deepcopy(t);audit_long_trace(t);self.assertEqual(t,before)
    def test_source_exceeds_long_character_budget(self):
        t=trace(101);t['turns']=[dict(x,content='x'*80000) for x in t['turns']];self.assertRaises(ValueError,audit_long_trace,t)
    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'trace.json';t=trace(500);t['turns'][1]['content']='La clé est à Mara.';p.write_text(json.dumps(t,ensure_ascii=False),encoding='utf-8-sig');self.assertEqual(read_long_trace(p),audit_long_trace(t))
    def test_file_byte_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'large.json'
            with p.open('wb') as f:f.truncate(MAX_LONG_BYTES+1)
            self.assertRaises(ValueError,read_long_trace,p)
    def test_non_regular_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:self.assertRaises(ValueError,read_long_trace,d)
