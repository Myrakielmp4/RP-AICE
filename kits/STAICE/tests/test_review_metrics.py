import unittest
import tempfile
from STAICE_CORE.review_metrics import scorecard, context_budget

class ReviewMetrics(unittest.TestCase):
    def call(self, name, **kwargs):
        if name == "context_budget": kwargs.setdefault("budget", 9000)  # regression fixture, not runtime default
        return {"scorecard":scorecard,"context_budget":context_budget}[name](**kwargs)

    def test_scoring_blocker_and_accepted_debt(self):
        issues=[dict(id='a',dimension='function',severity='blocker',status='open'),dict(id='b',dimension='context',severity='major',status='accepted')]
        r=self.call('scorecard',kind='script',coverage={k:'full' for k in ('compliance','intent','function','context','maintenance','presentation')},issues=issues)
        self.assertEqual(r['raw_score'],88.3)
        self.assertEqual(r['strict_score'],59)
        self.assertEqual(r['status'],'blocked')
        self.assertEqual(r['lenient_score'],59)

    def test_partial_unverified_and_fixed(self):
        r=self.call('scorecard',kind='bot',coverage={'intent':'partial','function':'full'},issues=[dict(id='a',dimension='intent',severity='major',status='unverified'),dict(id='b',dimension='function',severity='blocker',status='fixed')])
        self.assertEqual(r['raw_score'],100)
        self.assertEqual(r['reviewed_coverage'],40)
        self.assertEqual(r['full_coverage'],20)
        self.assertIsNone(r['dimensions']['context']['score'])
        self.assertTrue(r['provisional'])

    def test_duplicate_and_unreviewed_confirmed_rejected(self):
        a=dict(id='a',dimension='function',severity='major',status='open')
        for coverage,issues in [({'function':'full'},[a,a]),({},[a])]:
            with self.assertRaises(ValueError):self.call('scorecard',kind='script',coverage=coverage,issues=issues)

    def test_progress_same_scope_only(self):
        a=dict(id='a',dimension='function',severity='major',status='open')
        base=self.call('scorecard',kind='script',coverage={'function':'full','context':'full'},issues=[a],scope='engine')
        new=self.call('scorecard',kind='script',coverage={'function':'full','intent':'full'},issues=[dict(a,status='fixed',resolution_evidence='Regression check confirms the correction.')],scope='engine',previous=base)
        self.assertEqual(new['progress']['comparable_dimensions'],['function'])
        self.assertEqual(new['progress']['raw_delta'],15)
        self.assertIsNone(new['progress']['strict_delta'])
        changed=self.call('scorecard',kind='script',coverage={'function':'full'},issues=[],scope='different',previous=base)
        self.assertFalse(changed['progress']['comparable'])

    def test_context_sums_resources_and_signed_headroom(self):
        r=self.call('context_budget',fixed={'bot':1500,'persona':500,'overhead':200,'history':5000,'reserve':500},resources=[{'id':'world','low':0,'typical':500,'worst':1000},{'id':'universal','low':0,'typical':300,'worst':800}])
        self.assertEqual(r['scenarios']['worst']['injection_tokens'],1800)
        self.assertEqual(r['scenarios']['worst']['headroom'],-500)
        self.assertTrue(r['scenarios']['worst']['overflow'])
        self.assertEqual(r['scenarios']['typical']['headroom'],500)

    def test_context_unknown_not_zero(self):
        r=self.call('context_budget',fixed={'bot':1000,'persona':None,'history':4000,'overhead':0,'reserve':0},resources=[{'id':'world','low':0,'typical':100,'worst':None}])
        self.assertIsNone(r['scenarios']['worst']['headroom'])
        self.assertEqual(r['scenarios']['typical']['known_total'],5100)
        self.assertFalse(r['complete'])
        self.assertIsNone(r['scenarios']['typical']['overflow'])

    def test_context_invalid_ranges_and_duplicates(self):
        for resources in [[{'id':'x','low':10,'typical':5,'worst':20}],[{'id':'x'},{'id':'x'}]]:
            with self.assertRaises(ValueError):self.call('context_budget',fixed={},resources=resources)

    def test_missing_old_finding_is_not_resolution(self):
        a=dict(id='a',dimension='intent',severity='major',status='deferred')
        base=self.call('scorecard',kind='bot',coverage={'intent':'full'},issues=[a],scope='character')
        with self.assertRaises(ValueError):
            self.call('scorecard',kind='bot',coverage={'intent':'full'},issues=[],scope='character',previous=base)

    def test_known_overflow_even_with_missing_counts(self):
        r=self.call('context_budget',fixed={'bot':1000,'history':8500},resources=[])
        self.assertTrue(r['scenarios']['worst']['overflow'])
        self.assertIsNone(r['scenarios']['worst']['headroom'])
        self.assertEqual(r['scenarios']['worst']['maximum_possible_headroom'],-500)

    def test_unscored_and_nonapplicable_dimensions(self):
        r=self.call('scorecard',kind='avatar',coverage={},issues=[])
        self.assertIsNone(r['strict_score'])
        self.assertEqual(r['status'],'unscored')
        self.assertEqual(r['dimensions']['context']['coverage'],'not_applicable')
        with self.assertRaises(ValueError):self.call('scorecard',kind='avatar',coverage={'context':'full'},issues=[])

    def test_nonstandard_json_constants_rejected_but_strings_valid(self):
        from STAICE_CORE.native import load_json
        for bad in ('NaN','Infinity','-Infinity'):
            with self.assertRaises(ValueError): load_json('{"value":'+bad+'}')
        self.assertEqual(load_json('{"value":"NaN"}'), {'value':'NaN'})

    def test_confirmed_finding_cannot_be_silently_demoted(self):
        a=dict(id='a',dimension='intent',severity='major',status='open')
        base=self.call('scorecard',kind='bot',coverage={'intent':'full'},issues=[a],scope='character')
        with self.assertRaises(ValueError):
            self.call('scorecard',kind='bot',coverage={'intent':'full'},issues=[dict(a,status='unverified')],scope='character',previous=base)
