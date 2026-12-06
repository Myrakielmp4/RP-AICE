import copy, hashlib, json, unittest
from context_placement import audit, compare, digest
from context_ledger import CATEGORIES


def fixture():
    r={'schema':'rp-aice.context-placement/v1','scope':{'world':'harbor','branch':'main','consumer':'watch','model':'synthetic'},'resources':[
        {'id':'core','text':'Always preserve player choice.','layer':'permanent'},
        {'id':'lore','text':'The tide gate closes at dusk.','layer':'conditional'},
        {'id':'memory','text':'The gate is open.','layer':'memory'},
        {'id':'script','text':'Write gate state.','layer':'script'},
        {'id':'bio','text':'A harbor adventure.','layer':'public'}],
        'requirements':[{'id':'agency','resource':'core','start':0,'quote':'Always preserve player choice.','cases':['low','typical','worst']},
                        {'id':'gate','resource':'lore','start':0,'quote':'The tide gate closes at dusk.','cases':['worst']}],
        'cases':{},'writers':[{'resource':'script','store':'chat/main','key':'gate','cases':['worst']}], 'ledger':{'model':'synthetic','limit':{'tokens':1000,'scope':'total_context','source':'fixture','free_evidence':'unverified'},'scenarios':{}}}
    for name in ['low','typical','worst']:
        r['cases'][name]={'condition':'fixture '+name,'complete':True,'active':['core','memory']+(['lore'] if name=='worst' else []),'unknown':[]}
        r['ledger']['scenarios'][name]={'components':[{'id':c,'category':c,'tokens':20,'basis':'estimate','source':'fixture estimate method'} for c in CATEGORIES]}
    return bind(r)

def bind(r):
    for x in r['resources']:x['sha256']=hashlib.sha256(x['text'].encode()).hexdigest()
    r['ledger_sha256']=digest({'scope':r['scope'],'resources':r['resources'],'cases':r['cases'],'ledger':r['ledger']})
    return r

class PlacementTests(unittest.TestCase):
    def test_baseline(self):
        a=audit(fixture());self.assertEqual(a['findings'],[]);self.assertFalse(a['native_verified']);self.assertFalse(a['free_release_certified'])
    def test_missing_required(self):
        r=fixture();r['cases']['low']['active'].remove('core');self.assertIn('required_absent',[x['code'] for x in audit(bind(r))['findings']])
    def test_incomplete_is_unknown(self):
        r=fixture();r['cases']['low'].update(active=['memory'],complete=False);self.assertIn('required_unknown',[x['code'] for x in audit(bind(r))['findings']])
    def test_explicit_unknown(self):
        r=fixture();r['cases']['low'].update(active=['memory'],unknown=['core']);self.assertIn('required_unknown',[x['code'] for x in audit(bind(r))['findings']])
    def test_stale_resource(self):
        r=fixture();r['resources'][0]['text']='Changed';self.assertRaises(ValueError,audit,r)
    def test_stale_budget(self):
        r=fixture();r['ledger']['scenarios']['low']['components'][0]['tokens']=10;self.assertRaises(ValueError,audit,r)
    def test_wrong_span(self):
        r=fixture();r['requirements'][0]['start']=1;self.assertRaises(ValueError,audit,r)
    def test_public_injection(self):
        r=fixture();r['cases']['low']['active'].append('bio');self.assertIn('public_in_context',[x['code'] for x in audit(bind(r))['findings']])
    def test_script_source_not_injected(self):
        r=fixture();r['cases']['low']['active'].append('script');self.assertIn('script_source_in_context',[x['code'] for x in audit(bind(r))['findings']])
    def test_colliding_writers(self):
        r=fixture();r['writers'].append({'resource':'memory','store':'chat/main','key':'gate','cases':['worst']});self.assertIn('multiple_writers',[x['code'] for x in audit(r)['findings']])
    def test_isolated_writers(self):
        r=fixture();r['writers'].append({'resource':'memory','store':'other','key':'gate','cases':['worst']});self.assertEqual(audit(r)['findings'],[])
    def test_exclusive_writers(self):
        r=fixture();r['writers'].append({'resource':'memory','store':'chat/main','key':'gate','cases':['low']});self.assertEqual(audit(r)['findings'],[])
    def test_unknown_resource(self):
        r=fixture();r['cases']['low']['active'].append('ghost');self.assertRaises(ValueError,audit,bind(r))
    def test_duplicate_active(self):
        r=fixture();r['cases']['low']['active'].append('core');self.assertRaises(ValueError,audit,bind(r))
    def test_active_unknown_overlap(self):
        r=fixture();r['cases']['low']['unknown'].append('core');self.assertRaises(ValueError,audit,bind(r))
    def test_overflow(self):
        r=fixture();r['ledger']['limit']['tokens']=100;self.assertIn('context_overflow',[x['code'] for x in audit(bind(r))['findings']])
    def test_paid(self):
        r=fixture();r['ledger']['limit']['free_evidence']='paid';self.assertIn('paid_limit',[x['code'] for x in audit(bind(r))['findings']])
    def test_compare_lower_budget(self):
        a=fixture();b=copy.deepcopy(a);b['ledger']['scenarios']['low']['components'][0]['tokens']=10
        out=compare(a,bind(b));self.assertEqual(out['deltas']['low'],-10);self.assertFalse(out['semantic_equivalence_verified'])
    def test_compare_different_scope(self):
        a=fixture();b=copy.deepcopy(a);b['scope']['branch']='other';self.assertRaises(ValueError,compare,a,bind(b))
    def test_compare_different_condition(self):
        a=fixture();b=copy.deepcopy(a);b['cases']['low']['condition']='different';self.assertRaises(ValueError,compare,a,bind(b))
    def test_compare_lost_requirement(self):
        a=fixture();b=copy.deepcopy(a);b['requirements'].pop();self.assertRaises(ValueError,compare,a,b)
    def test_compare_basis(self):
        a=fixture();b=copy.deepcopy(a);b['ledger']['scenarios']['low']['components'][0].update(basis='measured',source='counter');self.assertIsNone(compare(a,bind(b))['deltas']['low'])
    def test_compare_missing_count(self):
        a=fixture();b=copy.deepcopy(a);b['ledger']['scenarios']['low']['components'][0].update(basis='unknown',tokens=None);self.assertIsNone(compare(a,bind(b))['deltas']['low'])
    def test_compare_changed_required_text(self):
        a=fixture();b=copy.deepcopy(a);b['resources'][0]['text']='Preserve choice.';b['requirements'][0]['quote']='Preserve choice.';self.assertRaises(ValueError,compare,a,bind(b))
    def test_compare_relocation(self):
        a=fixture();b=copy.deepcopy(a);b['resources'].append({'id':'new','layer':'conditional','text':'Always preserve player choice.'});b['requirements'][0]['resource']='new';b['cases']['low']['active'].remove('core');self.assertIn('required_absent',[x['code'] for x in compare(a,bind(b))['after']['findings']])
    def test_unknown_limit(self):
        r=fixture();r['ledger']['limit']['tokens']=None;self.assertIn('context_unknown',[x['code'] for x in audit(bind(r))['findings']])
    def test_same_id_repeated_writer(self):
        r=fixture();r['writers'].append(copy.deepcopy(r['writers'][0]));self.assertRaises(ValueError,audit,r)
    def test_ledger_model_mismatch(self):
        r=fixture();r['ledger']['model']='other';self.assertRaises(ValueError,audit,bind(r))
    def test_no_mutation(self):
        r=fixture();before=copy.deepcopy(r);audit(r);compare(r,r);self.assertEqual(r,before)
    def test_unknown_layer(self):
        r=fixture();r['resources'][0]['layer']='invented';self.assertRaises(ValueError,audit,bind(r))
    def test_exact_duplicate_candidate(self):
        r=fixture();r['resources'].append({'id':'copy','layer':'injection','text':r['resources'][0]['text']});r['cases']['low']['active'].append('copy');self.assertIn('duplicate_active_text',[x['code'] for x in audit(bind(r))['findings']])
    def test_separate_branches_not_duplicates(self):
        r=fixture();r['resources'].append({'id':'copy','layer':'opening','text':r['resources'][0]['text']});self.assertEqual(audit(bind(r))['findings'],[])
    def test_counting_method_unknown(self):
        r=fixture();del r['ledger']['scenarios']['low']['components'][0]['source'];self.assertIsNone(compare(bind(r),r)['deltas']['low'])
    def test_changed_reserve_not_comparable(self):
        a=fixture();b=copy.deepcopy(a);b['ledger']['scenarios']['low']['components'][-1]['tokens']=50;self.assertIsNone(compare(a,bind(b))['deltas']['low'])
    def test_same_assembled_counter(self):
        a=fixture();b=copy.deepcopy(a);a['ledger']['scenarios']['low']['assembled_input']={'tokens':100,'source':'synthetic counter'};b['ledger']['scenarios']['low']['assembled_input']={'tokens':80,'source':'synthetic counter'};self.assertEqual(compare(bind(a),bind(b))['deltas']['low'],-20)
    def test_different_assembled_counter(self):
        a=fixture();b=copy.deepcopy(a);a['ledger']['scenarios']['low']['assembled_input']={'tokens':100,'source':'one'};b['ledger']['scenarios']['low']['assembled_input']={'tokens':80,'source':'two'};self.assertIsNone(compare(bind(a),bind(b))['deltas']['low'])
