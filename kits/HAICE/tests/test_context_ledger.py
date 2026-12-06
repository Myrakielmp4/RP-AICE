import unittest
from context_ledger import evaluate

CATEGORIES=('character','persona','world','scenario','opening','examples','injections','memory','history','overhead','reserve')
def request():
    return {'model':'synthetic-model','limit':{'tokens':1000,'scope':'total_context','source':'synthetic fixture','free_evidence':'unverified'},'scenarios':{name:{'components':[{'id':k,'category':k,'tokens':(100 if k=='reserve' else 50),'basis':'estimate'} for k in CATEGORIES]} for name in ('low','typical','worst')}}
class ContextLedgerTests(unittest.TestCase):
    def test_unknown_limit(self):
        r=request();r['limit']['tokens']=None
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'UNKNOWN_LIMIT')
    def test_estimates_never_claim_exact_fit(self):
        s=evaluate(request())['scenarios']['typical'];self.assertEqual(s['status'],'ESTIMATED_FIT');self.assertEqual(s['planning_total'],600)
    def test_missing_category(self):
        r=request();r['scenarios']['low']['components'].pop(0)
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'INCOMPLETE')
    def test_unknown_is_not_zero(self):
        r=request();r['scenarios']['low']['components'][0].update(tokens=None,basis='unknown')
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'INCOMPLETE')
    def test_known_estimated_overflow_even_incomplete(self):
        r=request();r['scenarios']['low']['components'][0]['tokens']=2000;r['scenarios']['low']['components'].pop(1)
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'ESTIMATED_OVERFLOW')
    def test_assembled_replaces_input_sum(self):
        r=request();r['scenarios']['low']['assembled_input']={'tokens':900,'source':'synthetic counter'}
        s=evaluate(r)['scenarios']['low'];self.assertEqual(s['comparison_total'],1000);self.assertEqual(s['status'],'MEASURED_FIT')
    def test_measured_overflow(self):
        r=request();r['scenarios']['low']['assembled_input']={'tokens':901,'source':'synthetic counter'}
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'MEASURED_OVERFLOW')
    def test_input_only_ignores_reserve(self):
        r=request();r['limit']['scope']='input_only';r['scenarios']['low']['assembled_input']={'tokens':1000,'source':'synthetic counter'}
        self.assertEqual(evaluate(r)['scenarios']['low']['comparison_total'],1000)
    def test_duplicate_component_rejected(self):
        r=request();r['scenarios']['low']['components'].append(r['scenarios']['low']['components'][0])
        with self.assertRaises(ValueError):evaluate(r)
    def test_boolean_rejected(self):
        r=request();r['limit']['tokens']=True
        with self.assertRaises(ValueError):evaluate(r)
    def test_measured_needs_source(self):
        r=request();r['scenarios']['low']['components'][0]['basis']='measured'
        with self.assertRaises(ValueError):evaluate(r)
    def test_no_free_certification(self):
        r=request();r['limit']['free_evidence']='verified';self.assertFalse(evaluate(r)['free_release_certified'])
    def test_measured_components_not_assembled_measurement(self):
        r=request()
        for c in r['scenarios']['low']['components']:c.update(basis='measured',source='separate counter')
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'ESTIMATED_FIT')
    def test_unknown_reserve_blocks_total_context(self):
        r=request();r['scenarios']['low']['assembled_input']={'tokens':600,'source':'synthetic counter'};r['scenarios']['low']['components'][-1].update(tokens=None,basis='unknown')
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'INCOMPLETE')
    def test_assembled_overflow_with_unknown_reserve(self):
        r=request();r['scenarios']['low']['assembled_input']={'tokens':1001,'source':'synthetic counter'};r['scenarios']['low']['components'][-1].update(tokens=None,basis='unknown')
        self.assertEqual(evaluate(r)['scenarios']['low']['status'],'MEASURED_OVERFLOW')
    def test_unknown_scenario_rejected(self):
        r=request();r['scenarios']['extra']=r['scenarios']['low']
        with self.assertRaises(ValueError):evaluate(r)

def mechanics_request():
    p=request()
    for scenario in p['scenarios'].values():
        scenario['components'][6]['mechanics']=True
    return p


class MechanicsBudgetTests(unittest.TestCase):
    def test_default_no_growth(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['worst']['components'][6]['tokens']+=1
        self.assertEqual(compare_mechanics(a,b)['status'],'REVISE')
    def test_explicit_allowance(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['worst']['components'][6]['tokens']+=20
        r=compare_mechanics(a,b,allowance=20)
        self.assertEqual(r['status'],'WITHIN_PLANNING_BUDGET')
        self.assertEqual(r['scenarios']['worst']['delta'],20)
        self.assertFalse(r['free_release_certified'])
    def test_history_cannot_pay_for_mechanics(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['worst']['components'][8]['tokens']-=30
        b['scenarios']['worst']['components'][6]['tokens']+=30
        self.assertEqual(compare_mechanics(a,b,allowance=30)['status'],'REVISE')
    def test_output_reserve_protected_even_input_only(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        for p in (a,b):p['limit']['scope']='input_only'
        b['scenarios']['low']['components'][-1]['tokens']=0
        self.assertEqual(compare_mechanics(a,b)['status'],'REVISE')
    def test_unknown_counts(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['typical']['components'][6].update(tokens=None,basis='unknown')
        r=compare_mechanics(a,b)
        self.assertEqual(r['status'],'PROVISIONAL')
        self.assertIsNone(r['scenarios']['typical']['delta'])
    def test_overflow_even_with_allowance(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['worst']['components'][6]['tokens']=500
        self.assertEqual(compare_mechanics(a,b,allowance=500)['status'],'REVISE')
    def test_mixed_measurement_not_comparable(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['low']['assembled_input']={'tokens':500,'source':'synthetic'}
        self.assertEqual(compare_mechanics(a,b)['status'],'PROVISIONAL')
    def test_source_and_model_must_match(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request();b['model']='different'
        with self.assertRaises(ValueError):compare_mechanics(a,b)
    def test_invalid_allowance(self):
        from context_ledger import compare_mechanics
        with self.assertRaises(ValueError):compare_mechanics(mechanics_request(),mechanics_request(),allowance=True)
    def test_removed_protected_id(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request();b['scenarios']['low']['components'][7]['id']='different-memory'
        self.assertEqual(compare_mechanics(a,b)['status'],'REVISE')
    def test_unknown_cap(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        for p in (a,b):p['limit']['tokens']=None
        self.assertEqual(compare_mechanics(a,b)['status'],'PROVISIONAL')
    def test_assembled_measurement_and_hidden_injection_unknown(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        for p in (a,b):p['scenarios']['worst']['assembled_input']={'tokens':500,'source':'same counter'}
        b['scenarios']['worst']['components'][6].update(tokens=None,basis='unknown')
        self.assertEqual(compare_mechanics(a,b)['status'],'PROVISIONAL')

    def test_conditional_lore_protected(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        for p in (a,b):
            p['scenarios']['worst']['components'].append({'id':'conditional-lore','category':'injections','tokens':40,'basis':'estimate'})
        b['scenarios']['worst']['components'][-1]['tokens']=10
        b['scenarios']['worst']['components'][6]['tokens']+=30
        r=compare_mechanics(a,b,allowance=30)
        self.assertEqual(r['status'],'REVISE')
        self.assertIn('conditional-lore',r['scenarios']['worst']['changed_protected_components'])
    def test_unmarked_injection_protected(self):
        from context_ledger import compare_mechanics
        a,b=request(),request()
        b['scenarios']['low']['components'][6]['tokens']-=1
        self.assertEqual(compare_mechanics(a,b)['status'],'REVISE')
    def test_cannot_relabel_history(self):
        from context_ledger import compare_mechanics
        a,b=mechanics_request(),mechanics_request()
        b['scenarios']['low']['components'][8]['mechanics']=True
        with self.assertRaises(ValueError):compare_mechanics(a,b)
    def test_cannot_relabel_lore(self):
        from context_ledger import compare_mechanics
        a,b=request(),request()
        b['scenarios']['low']['components'][6]['mechanics']=True
        self.assertEqual(compare_mechanics(a,b)['status'],'REVISE')

if __name__=='__main__':unittest.main()
