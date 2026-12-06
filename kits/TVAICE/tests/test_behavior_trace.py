"""Synthetic evidence, not native model runs."""
import copy
import hashlib
import json
import unittest
from trace_audit import audit_trace, compare_traces, SCHEMA


def trace(*answers):
    answers=answers or ('Mara has the brass key.', 'Mara opens the gate.', 'Mara no longer has the key.')
    return {'schema':SCHEMA,'turns':[{'role':role,'content':text} for i,a in enumerate(answers) for role,text in [('user',f'Continue scene {i+1}.'),('assistant',a)]]}

def attach(t, observations=(), reviewed=None, assessments=()):
    t=copy.deepcopy(t)
    t['behavior_review']={'schema':'rp-aice.behavior-review/v1','source_sha256':hashlib.sha256(json.dumps(t,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest(),'reviewed_turns':list(range(1,len(t['turns'])+1)) if reviewed is None else reviewed,'observations':list(observations),'assessments':list(assessments)}
    return t

def observation(t, n, ident, operation='observe', value=True, **kw):
    result={'id':ident,'turn':n,'start':0,'quote':t['turns'][n-1]['content'],'actor':'Mara','dimension':'possession','key':'brass-key','operation':operation}
    if operation!='invalidate':result['value']=value
    result.update(kw)
    return result

def review(t):return audit_trace(t)['behavior_review']
def codes(t):return {x['code'] for x in review(t)['findings']}

class BehaviorTrace(unittest.TestCase):
    def test_legacy_report(self):self.assertNotIn('behavior_review',audit_trace(trace()))
    def test_conflicting_state(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,6,'b',value=False)])
        self.assertIn('TRACE_STATE_CONFLICT',codes(r));self.assertEqual(review(r)['findings'][0]['previous_observation'],'a')
    def test_confirmed_transition(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,6,'b','change',False,previous=True)])
        self.assertEqual(codes(r),set());self.assertEqual(review(r)['final_observed_state'][0]['value'],False)
    def test_unsatisfied_prerequisite(self):
        t=trace();r=attach(t,[observation(t,2,'a',value=False),observation(t,4,'b','require')]);self.assertIn('TRACE_PREREQUISITE_CONFLICT',codes(r))
    def test_unknown_prerequisite(self):
        t=trace();self.assertIn('TRACE_PREREQUISITE_UNRESOLVED',codes(attach(t,[observation(t,4,'b','require')])))
    def test_satisfied_prerequisite(self):
        t=trace();self.assertEqual(codes(attach(t,[observation(t,2,'a'),observation(t,4,'b','require')])),set())
    def test_unverified_change(self):
        t=trace();self.assertIn('TRACE_TRANSITION_UNRESOLVED',codes(attach(t,[observation(t,6,'b','change',False,previous=True)])))
    def test_wrong_previous(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,6,'b','change',True,previous=False)])
        self.assertIn('TRACE_TRANSITION_CONFLICT',codes(r));self.assertEqual(review(r)['final_observed_state'],[])
    def test_explicit_invalidation(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,4,'b','invalidate'),observation(t,6,'c',value=False)]);self.assertEqual(codes(r),set())
    def test_gap_is_not_conflict(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,6,'b',value=False)],reviewed=[2,6]);self.assertEqual(codes(r),{'TRACE_STATE_UNREVIEWED_GAP'});self.assertFalse(review(r)['message_coverage_complete'])
    def test_gap_precondition(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,6,'b','require',False)],reviewed=[2,6]);self.assertEqual(codes(r),{'TRACE_PREREQUISITE_UNRESOLVED'})
    def test_directional_relations(self):
        t=trace();r=attach(t,[observation(t,2,'a',dimension='relationship',key='trust:Ivo'),observation(t,4,'b',value=False,actor='Ivo',dimension='relationship',key='trust:Mara')]);self.assertEqual(codes(r),set())
    def test_knowledge_is_actor_specific(self):
        t=trace();r=attach(t,[observation(t,2,'a',dimension='knowledge',key='code',value='knows'),observation(t,4,'b',actor='Ivo',dimension='knowledge',key='code',value='unknown')]);self.assertEqual(codes(r),set())
    def test_type_sensitive_value(self):
        t=trace();r=attach(t,[observation(t,2,'a',value=True),observation(t,4,'b',value=1)]);self.assertIn('TRACE_STATE_CONFLICT',codes(r))
    def test_unsorted_annotations(self):
        t=trace();a=observation(t,2,'a');b=observation(t,6,'b','change',False,previous=True);self.assertEqual(review(attach(t,[a,b])),review(attach(t,[b,a])))
    def test_stale_source(self):
        t=attach(trace());t['turns'][0]['content']='Changed prompt.'
        with self.assertRaises(ValueError):audit_trace(t)
    def test_bad_quote(self):
        t=trace();r=attach(t,[observation(t,2,'a',quote='Invented evidence')]);self.assertRaises(ValueError,audit_trace,r)
    def test_bad_offset(self):
        t=trace();r=attach(t,[observation(t,2,'a',start=1)]);self.assertRaises(ValueError,audit_trace,r)
    def test_unreviewed_evidence(self):
        t=trace();r=attach(t,[observation(t,2,'a')],reviewed=[1]);self.assertRaises(ValueError,audit_trace,r)
    def test_duplicate_ids(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,4,'a')]);self.assertRaises(ValueError,audit_trace,r)
    def test_overlapping_state_claims(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,2,'b',value=False)]);self.assertRaises(ValueError,audit_trace,r)
    def test_multiple_dimensions_same_span(self):
        t=trace();r=attach(t,[observation(t,2,'a'),observation(t,2,'b',dimension='goal',key='reach-harbor')]);self.assertEqual(len(review(r)['final_observed_state']),2)
    def test_invalid_operation(self):
        t=trace();r=attach(t,[observation(t,2,'a','made-up')]);self.assertRaises(ValueError,audit_trace,r)
    def test_invalid_value(self):
        t=trace();r=attach(t,[observation(t,2,'a',value=['a'])]);self.assertRaises(ValueError,audit_trace,r)
    def test_missing_transition_previous(self):
        t=trace();r=attach(t,[observation(t,2,'a','change')]);self.assertRaises(ValueError,audit_trace,r)
    def test_bad_turn_type(self):
        t=trace();r=attach(t,[observation(t,2,'a',turn=True)]);self.assertRaises(ValueError,audit_trace,r)
    def test_review_coverage_not_semantic_proof(self):
        r=review(attach(trace()));self.assertTrue(r['message_coverage_complete']);self.assertFalse(r['semantic_truth_verified']);self.assertEqual(r['observation_count'],0);self.assertIn('voice',r['unreviewed_criteria'])
    def test_editorial_assessment(self):
        t=trace();a={'id':'voice-a','criterion':'voice','status':'concern','reason':'Compare register in context, not a score.','evidence':[{'turn':2,'start':0,'quote':t['turns'][1]['content']}]};r=review(attach(t,assessments=[a]));self.assertEqual(r['assessments'],[a]);self.assertNotIn('voice',r['unreviewed_criteria'])
    def test_editorial_assessment_bad_evidence(self):
        t=trace();a={'id':'voice-a','criterion':'voice','status':'concern','reason':'Review needed.','evidence':[{'turn':2,'start':0,'quote':'Invented'}]};self.assertRaises(ValueError,audit_trace,attach(t,assessments=[a]))
    def test_compare_does_not_rank_annotations(self):
        t=trace();r=compare_traces({'a':attach(t),'b':t});self.assertTrue(r['prompts_aligned']);self.assertFalse(r['behavior_annotations_comparable']);self.assertTrue(r['models']['a']['behavior_review_present'])
    def test_nonconsecutive_repeat(self):
        s='Mara carefully checks the same brass lantern again.';t=trace(s,'A different reply.',s,'Another different reply.',s);self.assertIn('TRACE_RECURRING_REPLY',{f['code'] for f in audit_trace(t)['findings']})
    def test_contiguous_run_not_double_counted(self):
        s='Mara carefully checks the same brass lantern again.';t=trace(s,s,s);c={f['code'] for f in audit_trace(t)['findings']};self.assertIn('TRACE_IDENTICAL_REPLY_RUN',c);self.assertNotIn('TRACE_RECURRING_REPLY',c)
    def test_repeated_short_reply_not_flagged(self):
        t=trace('Yes.','No.','Yes.','No.','Yes.');self.assertNotIn('TRACE_RECURRING_REPLY',{f['code'] for f in audit_trace(t)['findings']})
    def test_max_existing_trace_window(self):
        t=trace(*[f'Mara counts marker number {i}.' for i in range(300)]);r=review(attach(t,[observation(t,2,'a'),observation(t,600,'b','require')]));self.assertTrue(r['message_coverage_complete']);self.assertEqual(r['findings'],[])

class PortableAgency(unittest.TestCase):
    def test_forced_action(self):
        self.assertGreater(audit_trace(trace('You walk through the gate.'))['player_agency_findings'],0)
    def test_quoted_question(self):
        self.assertEqual(audit_trace(trace('Mara asks, "Will you walk through the gate?"'))['player_agency_findings'],0)
    def test_code_mask(self):
        self.assertEqual(audit_trace(trace('```text\nYou walk through the gate.\n```'))['player_agency_findings'],0)
    def test_declared_alias(self):
        t=trace('Nessa accepts the offer.');t['player_aliases']=['Nessa'];self.assertGreater(audit_trace(t)['player_agency_findings'],0)
