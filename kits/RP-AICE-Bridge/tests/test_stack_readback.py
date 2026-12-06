"""Synthetic readbacks of locally generated candidates, not native import tests."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_lore_stacks import fixture,review,ledger
from bridge_core.reverse import digest
from bridge_core.shared_resources import build_lore_stack,plan_lore_stack,audit_stack_readback


def sample(target='sillytavern', *, split=False):
    source=fixture(target)
    if split:
        for row in source['inventory']['resources'][:3]:
            book=row['source']['data']['character_book'] if row['kind']=='character' else row['source']
            book['entries'].append(dict(book['entries'][0],id=8,content='Second location.'))
    build=review(source)
    if target in ('janitor','saucepan'):
        for group in plan_lore_stack(source)['groups']:
            inner=group['plan']['conversion']['plan'];a=build['group_reviews'][group['id']]['review']
            if target=='janitor':a.update(entries=inner['draft']['entries'],max_bytes=600 if split else 400000)
            else:a.update(draft=inner['draft'],metadata={'short_description':'Coast','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]})
    result=build_lore_stack(build)
    observed={'coverage':'complete','target':target,'st_strategy':result['st_strategy'],
              'copies':[{'id':'observed-'+a['id'],'artifact_id':a['id'],'payload':copy.deepcopy(a['payload'])} for a in result['artifacts']],
              'associations':[{'consumer':a['consumer'],'book_id':a['book_id'],'copies':['observed-'+i for i in a['artifacts']],'binding':a['binding']} for a in result['associations']]}
    return {'build':build,'baseline_sha256':digest(result),'observation':observed,'context_reviews':{},**({'baseline':result} if target=='saucepan' else {})}


def first_card(q):
    return next(c for c in q['observation']['copies'] if 'character_book' in c['payload'].get('data',{}))

def card_changes(q,r):
    return next(c['changes'] for c in r['copies'] if c['id']==first_card(q)['id'])


class StackReadback(unittest.TestCase):
    def test_exact_complete_still_provisional(self):
        q=sample();before=copy.deepcopy(q);r=audit_stack_readback(q)
        self.assertEqual(q,before);self.assertEqual(r['structural_status'],'exact_supplied_readback');self.assertEqual(r['free_release_status'],'PROVISIONAL');self.assertFalse(r['native_verified']);self.assertFalse(r['semantic_verified']);self.assertTrue(all(x['status']=='exact' for x in r['copies']));self.assertTrue(all(x['status']=='recount_required' for x in r['context'].values()))
    def test_modified_control_and_content(self):
        q=sample();p=first_card(q)['payload'];p['data']['character_book']['entries'][0]['enabled']=False;p['data']['character_book']['entries'][0]['content']='Changed'
        r=audit_stack_readback(q);self.assertEqual(r['structural_status'],'reconciliation_required');paths={x['path'] for x in card_changes(q,r)};self.assertTrue({'/data/character_book/entries/0/enabled','/data/character_book/entries/0/content'}<=paths);self.assertEqual(len(r['embedded_divergences']),1)
    def test_mapped_extra_and_missing_fields(self):
        q=sample();p=first_card(q)['payload'];del p['data']['description'];p['data']['new_field']=True;r=audit_stack_readback(q);changes=card_changes(q,r);self.assertIn({'path':'/data/description','kind':'removed'},changes);self.assertIn({'path':'/data/new_field','kind':'added'},changes)
    def test_partial_coverage_not_missing_claim(self):
        q=sample();q['observation']['coverage']='partial';c=q['observation']['copies'].pop();q['observation']['associations']=[a for a in q['observation']['associations'] if c['id'] not in a['copies']];r=audit_stack_readback(q);self.assertEqual(r['structural_status'],'incomplete_readback');self.assertEqual(r['missing_artifacts'][0]['status'],'not_supplied');self.assertTrue(any(x['status']=='not_supplied' for x in r['associations']))
    def test_complete_missing(self):
        q=sample();c=q['observation']['copies'].pop();q['observation']['associations']=[a for a in q['observation']['associations'] if c['id'] not in a['copies']];r=audit_stack_readback(q);self.assertEqual(r['structural_status'],'reconciliation_required');self.assertEqual(r['missing_artifacts'][0]['status'],'missing_from_declared_complete_readback')
    def test_private_association_leak(self):
        q=sample();a=copy.deepcopy(next(a for a in q['observation']['associations'] if a['book_id']=='private'));a['consumer']='b';q['observation']['associations'].append(a);r=audit_stack_readback(q);self.assertTrue(any(x['status']=='unexpected_association' and x['consumer']=='b' and x['book_id']=='private' for x in r['associations']));self.assertIn('b',r['affected_consumers'])
    def test_wrong_binding_and_artifact(self):
        q=sample();a=q['observation']['associations'][0];a['binding']='character_additional' if a['binding']=='character_primary' else 'character_primary';a['copies']=[next(c['id'] for c in q['observation']['copies'] if c['id'] not in a['copies'])];r=audit_stack_readback(q);x=next(x for x in r['associations'] if (x['consumer'],x['book_id'])==(a['consumer'],a['book_id']));self.assertEqual(x['status'],'changed');self.assertFalse(x['binding_matches']);self.assertFalse(x['artifacts_match'])
    def test_two_physical_copies_diverge(self):
        q=sample('vflip');c=copy.deepcopy(q['observation']['copies'][0]);c['id']='second';c['payload']['name']='Different';q['observation']['copies'].append(c);r=audit_stack_readback(q);self.assertTrue(r['divergent_copies']);self.assertEqual(r['structural_status'],'reconciliation_required')
    def test_identical_multiple_copies_review_not_merge(self):
        q=sample('vflip');c=copy.deepcopy(q['observation']['copies'][0]);c['id']='second';q['observation']['copies'].append(c);r=audit_stack_readback(q);self.assertTrue(r['duplicate_copies']);self.assertFalse(r['divergent_copies']);self.assertEqual(r['structural_status'],'reconciliation_required')
    def test_unmapped_observation_and_unknown_consumer(self):
        q=sample();q['observation']['copies'].append({'id':'extra','artifact_id':None,'payload':{'x':1}});q['observation']['associations'].append({'consumer':'unlisted','book_id':'external','copies':['extra'],'binding':'unknown'});r=audit_stack_readback(q);self.assertIn('unlisted',r['affected_consumers']);self.assertEqual(r['copies'][-1]['status'],'unmapped');self.assertEqual(r['context']['unlisted']['status'],'recount_required')
    def test_no_inferred_identity_and_stale_baseline(self):
        q=sample();q['baseline_sha256']='0'*64;self.assertRaises(ValueError,audit_stack_readback,q)
        q=sample();q['build']['stack_reviews']['a']='Different review';q['build']['request']['inventory']['coverage']='complete';self.assertRaises(ValueError,audit_stack_readback,q)
    def test_invalid_observed_identifiers(self):
        q=sample();q['observation']['copies'].append(copy.deepcopy(q['observation']['copies'][0]));self.assertRaises(ValueError,audit_stack_readback,q)
        q=sample();q['observation']['associations'][0]['copies']=['absent'];self.assertRaises(ValueError,audit_stack_readback,q)
        q=sample();q['observation']['associations'].append(copy.deepcopy(q['observation']['associations'][0]));self.assertRaises(ValueError,audit_stack_readback,q)
    def test_strategy_unknown_and_different(self):
        q=sample();q['observation']['st_strategy']='unknown';self.assertEqual(audit_stack_readback(q)['structural_status'],'incomplete_readback')
        q=sample();q['observation']['st_strategy']='character_first';self.assertEqual(audit_stack_readback(q)['structural_status'],'reconciliation_required')
    def test_fresh_budget_bound_to_observation(self):
        q=sample();q['context_reviews']['a']={'observation_sha256':digest(q['observation']),'ledger':ledger(['harbor','customs','private'],limit=100)};r=audit_stack_readback(q);self.assertEqual(r['context']['a']['status'],'overflow');self.assertEqual(r['context']['b']['status'],'recount_required')
        first_card(q)['payload']['data']['name']='New';self.assertRaises(ValueError,audit_stack_readback,q)
    def test_fresh_budget_all_expected_and_observed_books(self):
        q=sample();q['context_reviews']['a']={'observation_sha256':digest(q['observation']),'ledger':ledger(['harbor','customs'])};self.assertRaises(ValueError,audit_stack_readback,q)
        q=sample();q['context_reviews']['a']={'observation_sha256':digest(q['observation']),'ledger':ledger(['harbor','customs','private'])};r=audit_stack_readback(q);self.assertEqual(r['context']['a']['status'],'supplied_counts_fit');self.assertFalse(r['context']['a']['ledger']['free_release_certified'])
    def test_paid_budget_blocked_unknown_not_fit(self):
        q=sample();l=ledger(['harbor','customs','private'],limit=None);q['context_reviews']['a']={'observation_sha256':digest(q['observation']),'ledger':l};self.assertEqual(audit_stack_readback(q)['context']['a']['status'],'incomplete_or_unknown');l['limit']['free_evidence']='paid';self.assertEqual(audit_stack_readback(q)['context']['a']['status'],'paid_only')
    def test_cli_no_native_files(self):
        q=sample()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'request.json';p.write_text(json.dumps(q));r=subprocess.run([sys.executable,'bridge.py','audit-stack-readback',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['structural_status'],'exact_supplied_readback');self.assertEqual(len(list(Path(d).iterdir())),1)

    def test_character_only_edit_does_not_reopen_other_consumer(self):
        q=sample();c=first_card(q);c['payload']['data']['scenario']='Revised opening circumstances.';r=audit_stack_readback(q)
        consumer=next(a['consumer'] for a in q['observation']['associations'] if c['id'] in a['copies'])
        self.assertEqual(r['affected_consumers'],[consumer]);self.assertNotIn('harbor',r['dependent_review']);self.assertFalse(r['embedded_divergences'])
    def test_known_overflow_blocks_release_even_with_exact_json(self):
        q=sample();q['context_reviews']['a']={'observation_sha256':digest(q['observation']),'ledger':ledger(['harbor','customs','private'],limit=100)};r=audit_stack_readback(q)
        self.assertEqual(r['structural_status'],'exact_supplied_readback');self.assertEqual(r['free_release_status'],'BLOCKED');self.assertIn('context:a:overflow',r['release_blockers'])
    def test_unknown_binding_is_not_verified(self):
        q=sample();q['observation']['associations'][0]['binding']='unknown';r=audit_stack_readback(q);self.assertEqual(r['structural_status'],'incomplete_readback');self.assertEqual(r['associations'][0]['status'],'binding_unknown')
    def test_wrong_type_and_object_key_order(self):
        q=sample();c=first_card(q);c['payload']={k:c['payload'][k] for k in reversed(list(c['payload']))};r=audit_stack_readback(q);self.assertEqual(r['structural_status'],'exact_supplied_readback')
        c['payload']['data']['character_book']['entries'][0]['enabled']=1;r=audit_stack_readback(q);self.assertIn({'path':'/data/character_book/entries/0/enabled','kind':'type_changed'},card_changes(q,r))

    def test_all_six_native_candidate_profiles(self):
        for target in ('sillytavern','vflip','janitor','saucepan','risu','agnai'):
            with self.subTest(target=target):
                q=sample(target);r=audit_stack_readback(q)
                self.assertEqual(r['structural_status'],'exact_supplied_readback');self.assertEqual(r['free_release_status'],'PROVISIONAL');self.assertFalse(r['native_verified'])
    def test_missing_partition_is_not_divergent_book(self):
        q=sample('janitor',split=True);r=audit_stack_readback(q)
        self.assertEqual(r['structural_status'],'exact_supplied_readback');self.assertFalse(r['divergent_copies']);self.assertFalse(r['embedded_divergences'])
        harbor=next(a for a in q['observation']['associations'] if a['book_id']=='harbor');self.assertEqual(len(harbor['copies']),2);lost=harbor['copies'][1]
        q['observation']['copies']=[c for c in q['observation']['copies'] if c['id']!=lost]
        for a in q['observation']['associations']:
            if lost in a['copies']:a['copies'].remove(lost)
        r=audit_stack_readback(q);self.assertEqual(r['structural_status'],'reconciliation_required');self.assertEqual(len(r['missing_artifacts']),1);self.assertEqual(r['affected_consumers'],['a','b'])
    def test_extra_observed_book_must_be_accounted_for(self):
        q=sample();a=copy.deepcopy(next(a for a in q['observation']['associations'] if a['book_id']=='private'));a['consumer']='b';q['observation']['associations'].append(a)
        q['context_reviews']['b']={'observation_sha256':digest(q['observation']),'ledger':ledger(['harbor','customs'])};self.assertRaises(ValueError,audit_stack_readback,q)
        q['context_reviews']['b']['ledger']=ledger(['harbor','customs','private']);r=audit_stack_readback(q);self.assertEqual(r['context']['b']['status'],'supplied_counts_fit');self.assertEqual(r['free_release_status'],'BLOCKED')

    def test_saucepan_generated_ids_require_frozen_original(self):
        q=sample('saucepan');self.assertEqual(audit_stack_readback(q)['structural_status'],'exact_supplied_readback')
        q.pop('baseline');self.assertRaises(ValueError,audit_stack_readback,q)
    def test_saucepan_frozen_report_cannot_override_content(self):
        q=sample('saucepan');p=q['baseline']['artifacts'][0];p['payload']['content'][0]['text']='Unreviewed replacement.';p['sha256']=digest(p['payload']);q['baseline_sha256']=digest(q['baseline']);self.assertRaises(ValueError,audit_stack_readback,q)
    def test_saucepan_explicit_ids_not_overridden(self):
        q=sample('saucepan');a=q['baseline']['artifacts'][0];meta=q['build']['group_reviews'][a['group_id']]['review']['metadata'];meta['object_id']='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';self.assertRaises(ValueError,audit_stack_readback,q)
    def test_saucepan_pinned_ids_replay_without_snapshot(self):
        q=sample('saucepan');baseline=q.pop('baseline')
        for a in baseline['artifacts']:
            p=a['payload'];q['build']['group_reviews'][a['group_id']]['review']['metadata'].update(object_id=p['id'],image_id=p['image_id'],chapter_ids=[x['id'] for x in p['content']])
        self.assertEqual(audit_stack_readback(q)['structural_status'],'exact_supplied_readback')
