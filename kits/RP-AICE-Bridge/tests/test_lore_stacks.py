"""Synthetic multi-book export, no native activation assertions."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_shared_resources import roster,row
from test_shared_exports import adapter_review
from bridge_core.reverse import digest
from bridge_core.shared_resources import plan_lore_stack,build_lore_stack
from context_ledger import CATEGORIES,SCENARIOS


def fixture(target='sillytavern'):
    inv=roster(); common=copy.deepcopy(inv['resources'][2]['source'])
    common['name']='Customs'; common['entries'][0]['content']='Customs checks the pier.'
    private=copy.deepcopy(common);private['name']='Private';private['entries'][0]['content']='Ada knows the code.'
    inv['resources'] += [row('customs','lorebook',common,'ccv3-book'),row('private','lorebook',private,'ccv3-book','character:a')]
    inv['resources'][0]['depends_on']=['customs','private'];inv['resources'][1]['depends_on']=['customs']
    def stack(ident,books):
        return {'consumer':ident,'primary':'harbor' if target=='sillytavern' else None,'books':[{'book_id':b,'carrier_id':b,'mode':'embedded' if b=='harbor' and target=='sillytavern' else 'independent'} for b in books]}
    return {'inventory':inv,'target':target,'st_strategy':'sorted_evenly' if target=='sillytavern' else 'unknown','stacks':[stack('a',['harbor','customs','private']),stack('b',['harbor','customs'])]}


def ledger(books,limit=4000):
    return {'model':'synthetic','limit':{'scope':'total_context','tokens':limit,'source':'Synthetic limit, not real entitlement'},'scenarios':{s:{'components':[{'id':k,'category':k,'tokens':100,'basis':'estimate'} for k in CATEGORIES if k!='injections']+[{'id':'book:'+b,'category':'injections','tokens':n*50,'basis':'estimate'} for n,b in enumerate(books,1)]} for s in SCENARIOS}}


def review(r):
    p=plan_lore_stack(r);groups={}
    for g in p['groups']:
        q=g['plan'];a={}
        if q['conversion'] and q['conversion'].get('plan'):
            inner=q['conversion']['plan'];a=adapter_review(inner)
            if r['target']=='vflip':a['lorebook']=inner['draft']
        groups[g['id']]={'review':a,'association_reviews':{c:'Synthetic placement review' for c in q['consumers']}}
    return {'request':r,'plan_sha256':p['plan_sha256'],'reviewed':True,'classification_reviewed':True,'group_reviews':groups,'stack_reviews':{s['consumer']:'Synthetic overlap and scope review' for s in r['stacks']},'context_ledgers':{s['consumer']:ledger([b['book_id'] for b in s['books']]) for s in r['stacks']}}

class LoreStacks(unittest.TestCase):
    def test_grouping_and_primary(self):
        r=fixture();p=plan_lore_stack(r);self.assertEqual(len(p['groups']),3);self.assertEqual(p['plan_sha256'],digest({k:v for k,v in p.items() if k!='plan_sha256'}));self.assertEqual(p['stacks'][0]['primary'],'harbor');self.assertEqual(p['stacks'][0]['books'],['harbor','customs','private']);self.assertFalse(p['native_verified']);self.assertEqual(p['st_strategy'],'sorted_evenly')
    def test_build_reuses_common_and_keeps_private(self):
        r=fixture();before=copy.deepcopy(r);p=build_lore_stack(review(r));self.assertEqual(r,before);self.assertEqual(len(p['artifacts']),4);self.assertEqual(len({x['id'] for x in p['artifacts']}),4);self.assertEqual(len({x['filename'] for x in p['artifacts']}),4);self.assertEqual(len(p['associations']),5);a=[x for x in p['associations'] if x['book_id']=='customs'];self.assertEqual(a[0]['artifacts'],a[1]['artifacts']);self.assertEqual([x['consumer'] for x in p['associations'] if x['book_id']=='private'],['a']);self.assertFalse(p['native_verified']);self.assertEqual(p['free_release_status'],'PROVISIONAL')
    def test_other_destination_no_embedded(self):
        r=fixture('vflip');p=build_lore_stack(review(r));self.assertEqual(len(p['artifacts']),3);self.assertTrue(all(x['kind']=='vflip_lorebook' for x in p['artifacts']))
    def test_requires_all_known_books(self):
        r=fixture();r['stacks'][0]['books'].pop();self.assertRaises(ValueError,plan_lore_stack,r)
    def test_reject_duplicate_and_unbound(self):
        r=fixture();r['stacks'][0]['books'].append(copy.deepcopy(r['stacks'][0]['books'][0]));self.assertRaises(ValueError,plan_lore_stack,r)
        r=fixture();r['stacks'][1]['books'].append({'book_id':'private','carrier_id':'private','mode':'independent'});self.assertRaises(ValueError,plan_lore_stack,r)
    def test_reject_cross_scope_even_if_declared(self):
        r=fixture();r['inventory']['resources'][1]['depends_on'].append('private');r['stacks'][1]['books'].append({'book_id':'private','carrier_id':'private','mode':'independent'});self.assertRaises(ValueError,plan_lore_stack,r)
    def test_only_one_primary_and_no_implicit_overwrite(self):
        r=fixture();r['stacks'][0]['books'][1]['mode']='embedded';self.assertRaises(ValueError,plan_lore_stack,r)
        r=fixture();r['stacks'][0]['primary']='customs';r['stacks'][0]['books'][0]['mode']='independent';r['stacks'][0]['books'][1]['mode']='embedded';self.assertRaises(ValueError,plan_lore_stack,r)
    def test_no_primary_for_non_st(self):
        r=fixture('vflip');r['stacks'][0]['primary']='harbor';self.assertRaises(ValueError,plan_lore_stack,r)
    def test_differing_carrier_selection(self):
        r=fixture();r['stacks'][1]['books'][0]['carrier_id']='b';self.assertRaises(ValueError,plan_lore_stack,r)
    def test_overlap_candidates_and_disabled_entries(self):
        r=fixture();r['inventory']['resources'][-1]['source']['entries'][0]['enabled']=False;p=plan_lore_stack(r);overlap=p['stacks'][0]['overlaps'];self.assertTrue(any(x['kind']=='shared_literal_key' and len(x['entries'])==2 for x in overlap));self.assertNotIn('private',str(overlap));self.assertFalse(p['stacks'][0]['activation_verified'])
    def test_duplicate_body_and_existing_embedded_warning(self):
        r=fixture();r['inventory']['resources'][-2]['source']['entries'][0]['content']='The pier opens at dawn.';r['stacks'][0]['books'][0]['mode']='independent';p=plan_lore_stack(r);self.assertTrue(any(x['kind']=='identical_body' for x in p['stacks'][0]['overlaps']));self.assertEqual(p['stacks'][0]['existing_embedded_independent'],'harbor')
    def test_dynamic_keys_not_literal(self):
        r=fixture('vflip');r['inventory']['resources'][-2]['source']['entries'][0]['keys']=['{{user}}'];p=plan_lore_stack(r);self.assertTrue(any(x['book_id']=='customs' for x in p['stacks'][0]['unmodeled_entries']));self.assertFalse(any('customs' in str(x) for x in p['stacks'][0]['overlaps'] if x['kind']=='shared_literal_key'))
    def test_stale_plan_and_missing_reviews(self):
        r=fixture();a=review(r);r['stacks'][0]['books'].reverse();self.assertRaises(ValueError,build_lore_stack,a)
        r=fixture();a=review(r);a['stack_reviews'].pop('a');self.assertRaises(ValueError,build_lore_stack,a)
    def test_budget_requires_each_book_in_every_scenario(self):
        r=fixture();a=review(r);a['context_ledgers']['a']['scenarios']['worst']['components'].pop();self.assertRaises(ValueError,build_lore_stack,a)
        a=review(r);p=build_lore_stack(a);self.assertEqual(p['context']['a']['scenarios']['worst']['planning_total'],1300);self.assertFalse(p['context']['a']['free_release_certified'])
    def test_overflow_refuses_and_unknown_remains_provisional(self):
        r=fixture();a=review(r);a['context_ledgers']['a']['limit']['tokens']=100;self.assertRaises(ValueError,build_lore_stack,a)
        a=review(r);a['context_ledgers']['a']['limit']['tokens']=None;p=build_lore_stack(a);self.assertEqual(p['context']['a']['scenarios']['worst']['status'],'UNKNOWN_LIMIT');self.assertEqual(p['free_release_status'],'PROVISIONAL')
    def test_cli_separate_payloads(self):
        r=fixture();a=review(r)
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'request.json';out=Path(d)/'exports';src.write_text(json.dumps(a));cmd=[sys.executable,'bridge.py','build-lore-stack',str(src),'--artifacts-dir',str(out)];p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr);result=json.loads(p.stdout);self.assertEqual(len(list(out.iterdir())),4);self.assertEqual([json.loads((out/x['filename']).read_text()) for x in result['artifacts']],[x['payload'] for x in result['artifacts']]);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

    def test_strict_st_macro_refused(self):
        r=fixture();r['inventory']['resources'][-2]['source']['entries'][0]['keys']=['{{user}}'];self.assertRaises(ValueError,plan_lore_stack,r)
    def test_mixed_placement_same_book(self):
        r=fixture();r['stacks'][1]['books'][0]['mode']='independent';p=build_lore_stack(review(r));self.assertEqual(len(p['artifacts']),4);a=[x for x in p['associations'] if x['book_id']=='harbor'];self.assertEqual(len(a),2);self.assertNotEqual(a[0]['artifacts'],a[1]['artifacts']);self.assertTrue(all(x['binding']=='character_primary' for x in a))
    def test_paid_budget_and_wrong_category_rejected(self):
        r=fixture();a=review(r);a['context_ledgers']['a']['limit']['free_evidence']='paid';self.assertRaises(ValueError,build_lore_stack,a)
        a=review(r);a['context_ledgers']['a']['scenarios']['low']['components'][-1]['category']='world';self.assertRaises(ValueError,build_lore_stack,a)
    def test_partial_coverage_and_external_book(self):
        r=fixture();r['inventory']['resources'][0]['depends_on'].append('external');p=plan_lore_stack(r);self.assertFalse(p['coverage_complete']);self.assertTrue(any(x['to']=='external' for x in p['unresolved_links']))
    def test_constant_candidates(self):
        r=fixture('vflip');r['inventory']['resources'][-2]['source']['entries'][0]['constant']=True;r['inventory']['resources'][-1]['source']['entries'][0]['constant']=True;p=plan_lore_stack(r);self.assertTrue(any(x['kind']=='constant_candidate' for x in p['stacks'][0]['overlaps']));self.assertFalse(any(x['kind']=='constant_candidate' for x in p['stacks'][1]['overlaps']))
