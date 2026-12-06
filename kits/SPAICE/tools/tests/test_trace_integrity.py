"""Cross-suite regression cases; all transcripts are synthetic."""
import unittest,json
from SPAICE_CORE.trace_audit import audit_trace,compare_traces

def trace():
    return {'schema':'spaice.roleplay-transcript/v1','turns':[{'role':'user','content':'What happened?'},{'role':'assistant','content':'The lighthouse keeper checks the lantern.'}]}

class TraceIntegrity(unittest.TestCase):
    def test_audit_namespace(self):
        self.assertEqual(audit_trace(trace())['schema'],'spaice.roleplay-trace-audit/v1')
    def test_compare_namespace(self):
        self.assertEqual(compare_traces({'A':trace(),'B':trace()})['schema'],'spaice.roleplay-trace-comparison/v1')
    def test_duplicate_json_key(self):
        text=json.dumps(trace()).replace('"role": "user"','"role":"assistant","role":"user"',1)
        with self.assertRaises(ValueError):audit_trace(text)
    def test_nonfinite_json(self):
        for number in ('NaN','Infinity','-Infinity','1e999'):
            with self.subTest(number=number):
                text=json.dumps(trace())[:-1]+',"metadata":'+number+'}'
                with self.assertRaises(ValueError):audit_trace(text)
    def test_nonfinite_object(self):
        d=trace();d['metadata']={'invalid':float('nan')}
        with self.assertRaises(ValueError):audit_trace(d)
    def test_mixed_label_types(self):
        with self.assertRaises(ValueError):compare_traces({'A':trace(),2:trace()})
    def test_valid_string_matches_object(self):
        t=trace();self.assertEqual(audit_trace(t),audit_trace(json.dumps(t)))
