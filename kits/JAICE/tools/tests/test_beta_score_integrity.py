import unittest
from JAICE_CORE.review_metrics import scorecard


class ScoreIntegrity(unittest.TestCase):
    def setUp(self):
        self.issue = dict(id='memory-loss', dimension='function', severity='major', status='open')
        self.coverage = {'function':'partial', 'maintenance':'full'}
        self.base = scorecard('script', self.coverage, [self.issue], scope='memory')

    def review(self, issue, coverage=None):
        return scorecard('script', coverage or self.coverage, [issue], scope='memory', previous=self.base)

    def test_unjustified_severity_reduction(self):
        with self.assertRaises(ValueError):
            self.review(dict(self.issue, severity='minor'))

    def test_unjustified_dimension_change(self):
        with self.assertRaises(ValueError):
            self.review(dict(self.issue, dimension='maintenance'))

    def test_empty_reassessment_is_not_evidence(self):
        with self.assertRaises(ValueError):
            self.review(dict(self.issue, severity='minor', reassessment_evidence='  '))

    def test_justified_reassessment_retains_issue(self):
        result = self.review(dict(self.issue, severity='moderate', reassessment_evidence='Repeated test shows loss restricted to optional ephemeral guidance.'))
        self.assertEqual(result['dimensions']['function']['score'], 93)
        self.assertEqual(result['issues'][0]['status'], 'open')

    def test_accepted_debt_still_penalized(self):
        result = self.review(dict(self.issue, status='accepted'))
        self.assertEqual(result['strict_score'], self.base['strict_score'])
        self.assertEqual(result['lenient_score'], 100)

    def test_partial_function_cannot_generate_comparable_delta(self):
        result = self.review(dict(self.issue, status='fixed', resolution_evidence='Targeted replay preserves capsule.'))
        self.assertEqual(result['progress']['comparable_dimensions'], ['maintenance'])
        self.assertEqual(result['progress']['raw_delta'], 0)
        self.assertIsNone(result['progress']['strict_delta'])
        self.assertTrue(result['provisional'])

    def test_unjustified_severity_escalation(self):
        with self.assertRaises(ValueError):
            self.review(dict(self.issue, severity='blocker'))

    def test_fixed_issue_keeps_original_classification(self):
        with self.assertRaises(ValueError):
            self.review(dict(self.issue, status='fixed', severity='minor', resolution_evidence='Targeted replay succeeds.'))

    def test_reclassification_is_not_a_repair_delta(self):
        before = scorecard('script', {'function':'full','maintenance':'full'}, [self.issue], scope='complete-checks')
        after = scorecard('script', {'function':'full','maintenance':'full'}, [dict(self.issue, dimension='maintenance', reassessment_evidence='The failure concerns packaging only.')], scope='complete-checks', previous=before)
        self.assertFalse(after['progress']['comparable'])
        self.assertEqual(after['progress']['reassessed_issue_ids'], ['memory-loss'])
