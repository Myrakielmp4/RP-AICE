import copy, unittest
from VFAICE_CORE.lorebook_workflow import review_lorebook, probe_lorebook

def entry(title='Gate', content='Café', **kw):
    return dict(title=title,content=content,activation='auto',keys=['gate'],enabled=True) | kw

def script(title='Clock', **kw):
    return entry(title,'',contentKind='script',scriptSource='function run(context){return {text:"",state:null};}',activation='constant',keys=[]) | kw

def book(*entries,**kw):
    return dict(schema='vflip_lorebook_v1',schema_version=1,name='Example',entries=list(entries),**kw)

def codes(report):return {f['code'] for f in report['findings']}

class ContextReview(unittest.TestCase):
    def test_constant_write_no_key(self):
        b=book(entry(keys=[],activation='constant'),script())
        self.assertNotIn('no_primary_keys',codes(review_lorebook(b)))
    def test_mixed_volume(self):
        s=script();b=book(entry(content='é😀'),s,entry('Off','x',enabled=False),entry('Unknown','?') | {'enabled':None},token_budget=1200)
        # Missing enablement is valid source metadata, not null flag.
        del b['entries'][3]['enabled']
        v=review_lorebook(b)['context_inventory']
        self.assertEqual(v['write']['content'],{'code_points':4,'utf16_units':5,'utf8_bytes':8})
        self.assertEqual(v['write']['enablement'],{'enabled':1,'disabled':1,'unspecified':1})
        self.assertEqual(v['script']['entries'],1)
        self.assertEqual(v['script']['source_utf8_bytes'],len(s['scriptSource'].encode('utf-8')))
        self.assertIsNone(v['script']['output_utf8_bytes']);self.assertIsNone(v['script']['state_utf8_bytes'])
        self.assertEqual(v['token_budget'],{'status':'declared','value':1200})
        self.assertIsNone(v['actual_injected_tokens'])
    def test_budget_distinctions(self):
        for options,expected in [({},('absent',None)),({'token_budget':None},('null',None)),({'token_budget':0},('declared',0))]:
            with self.subTest(options=options):
                r=review_lorebook(book(entry(),**options))['context_inventory']['token_budget']
                self.assertEqual((r['status'],r['value']),expected)
    def test_unknown_kind_not_write(self):
        b=book(entry('Unknown', 'x', contentKind='future'), entry('Orphan','y',scriptSource='code'))
        r=review_lorebook(b);v=r['context_inventory']
        self.assertEqual(v['write']['entries'],0);self.assertEqual(v['unknown_kind']['entries'],2)
        self.assertEqual(v['unknown_kind']['content']['code_points'],2)
        self.assertIn('entry_kind_unverified',codes(r))
    def test_probe_separates_constants_scripts(self):
        b=book(entry('Matched'),entry('Constant','Always',activation='constant',keys=['gate']),script(),script('Off',enabled=False),entry('Regex',useRegex=True),entry('Unmatched',keys=['elsewhere']))
        r=probe_lorebook(b,'gate');v=r['context_candidates']
        self.assertEqual(r['literal_candidates'],[0,1])
        self.assertEqual(v['write_literal_indices'],[0]);self.assertEqual(v['write_constant_indices'],[1]);self.assertEqual(v['script_review_indices'],[2]);self.assertEqual(v['write_not_evaluated_indices'],[4])
        self.assertEqual(v['write_candidate_content']['code_points'],10)
        self.assertIsNone(v['actual_injected_tokens'])
    def test_probe_preserves_unknown_flags(self):
        b=book(entry('Maybe'),script('Maybe Script'),entry('Other','x',contentKind='future'))
        del b['entries'][0]['enabled'];del b['entries'][1]['enabled'];before=copy.deepcopy(b)
        r=probe_lorebook(b,'gate')['context_candidates']
        self.assertEqual(r['enablement_unspecified_indices'],[0,1]);self.assertEqual(r['unknown_kind_indices'],[2]);self.assertEqual(r['write_literal_indices'],[0]);self.assertEqual(r['script_review_indices'],[1]);self.assertEqual(b,before)
    def test_write_counter_only_write(self):
        b=book(script(content='x'*1000001))
        r=review_lorebook(b);self.assertNotIn('write_counter_candidate',codes(r));self.assertIn('script_content_unexpected',codes(r))
    def test_collection_keeps_separate_budgets_and_unknown_kind(self):
        from VFAICE_CORE.collection import audit_collection
        a=book(entry(),script(),entry('Other','x',contentKind='future'),token_budget=1200)
        b=book(entry(),token_budget=None)
        plan={'schema':'vfaice.collection/v1','resources':[{'key':'a','package':a},{'key':'b','package':b}]}
        original=copy.deepcopy(plan);r=audit_collection(plan)
        self.assertEqual(r['counts']['write_entries'],2);self.assertEqual(r['counts']['script_entries'],1)
        self.assertEqual(r['counts']['unknown_lore_entries'],1)
        self.assertEqual([v['context_inventory']['token_budget'] for v in r['resources']],[{'status':'declared','value':1200},{'status':'null','value':None}])
        self.assertEqual(r['resources'][0]['context_inventory']['script']['entries'],1)
        self.assertEqual(plan,original);self.assertFalse(r['native_validated'])
