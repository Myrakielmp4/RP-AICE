import unittest
from copy import deepcopy
from SPAICE_CORE.workbench import profile, snapshot, release_check
from SPAICE_CORE.builder import build
from SPAICE_CORE.maintenance import digest
from pathlib import Path
import json

class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        req=json.loads((Path(__file__).resolve().parents[2]/'templates/builder/companion.request.json').read_text())
        req['reviewed']=True
        self.c=build(req)['payload']
        self.post={'kind':'post','title':'Release','body':'The harbor is open.'}
    def request(self,**kwargs):
        return {'resources':{'mara':self.c,'notice':self.post},'closed_set':True,**kwargs}
    def test_profile_distinguishes_public_runtime_and_openers(self):
        r=profile(self.c)
        self.assertEqual(r['kind'],'companion')
        self.assertEqual(r['fields']['card']['role'],'runtime')
        self.assertEqual(r['fields']['full_description']['role'],'public')
        self.assertEqual(r['fields']['starting_scenarios[0].message']['role'],'opening')
        self.assertFalse(r['semantic_verified'])
    def test_profile_manual_post(self):
        self.assertEqual(profile(self.post)['delivery'],'manual_editor')
    def test_profile_exact_duplicate_openers(self):
        self.c['starting_scenarios'].append(deepcopy(self.c['starting_scenarios'][0]))
        self.assertTrue(profile(self.c)['exact_duplicates'])
    def test_snapshot_initial(self):
        r=snapshot(self.request())
        self.assertEqual(r['added'],['mara','notice'])
        self.assertEqual(r['ledger']['revisions'][0]['number'],1)
    def test_snapshot_revision_change_and_source_unchanged(self):
        a=snapshot(self.request()); old=deepcopy(a['ledger']);self.post['body']='Changed.'
        b=snapshot(self.request(ledger=a['ledger'],previous_sha256=a['head_sha256']))
        self.assertEqual(b['changed'],['notice']);self.assertEqual(b['unchanged'],['mara']);self.assertEqual(a['ledger'],old)
    def test_snapshot_reject_stale(self):
        a=snapshot(self.request()); self.assertRaises(ValueError,snapshot,self.request(ledger=a['ledger'],previous_sha256='wrong'))
    def test_snapshot_reject_tampered_chain(self):
        a=snapshot(self.request());a['ledger']['revisions'][0]['resources']['notice']['kind']='prompt'
        self.assertRaises(ValueError,snapshot,self.request(ledger=a['ledger'],previous_sha256=a['head_sha256']))
    def test_snapshot_removal_requires_explicit(self):
        a=snapshot(self.request());r={'resources':{'mara':self.c},'ledger':a['ledger'],'previous_sha256':a['head_sha256'],'closed_set':True}
        self.assertRaises(ValueError,snapshot,r)
        self.assertEqual(snapshot({**r,'remove':['notice']})['removed'],['notice'])
    def test_snapshot_issue_debt_resource_bound(self):
        self.c['tags']=['invalid_tag'];a=snapshot(self.request());self.c['tags']=['mystery'];b=snapshot(self.request(ledger=a['ledger'],previous_sha256=a['head_sha256']))
        self.assertTrue(any(f['resource']=='mara' for f in b['resolved_findings']))
    def test_release_draft_no_approvals(self):
        self.assertTrue(release_check(self.request(mode='draft'))['ready'])
    def test_release_review_requires_revision_bound_approvals(self):
        r=release_check(self.request(mode='publish'));self.assertFalse(r['ready'])
        approvals={k:{'sha256':digest(d),'checks':{x:True for x in r['required_reviews'][k]}} for k,d in self.request()['resources'].items()}
        out=release_check(self.request(mode='publish',approvals=approvals,review_snapshot_sha256=r['review_snapshot_sha256']))
        self.assertTrue(out['ready']);self.assertFalse(out['native_verified'])
        self.post['body']='Updated';self.assertFalse(release_check(self.request(mode='publish',approvals=approvals,review_snapshot_sha256=r['review_snapshot_sha256']))['ready'])
    def test_release_open_set_blocked(self):
        self.assertFalse(release_check(self.request(mode='publish',closed_set=False))['ready'])
    def test_release_structural_errors_not_overridden(self):
        self.c['tags']=['invalid_tag'];r=release_check(self.request(mode='draft'));self.assertFalse(r['ready'])
    def test_no_id_change_under_stable_key(self):
        a=snapshot(self.request());self.c['id']='11111111-1111-4111-8111-111111111111'
        self.assertRaises(ValueError,snapshot,self.request(ledger=a['ledger'],previous_sha256=a['head_sha256']))
    def test_release_does_not_accept_truthy_review(self):
        r=release_check(self.request(mode='publish'));approvals={k:{'sha256':digest(d),'checks':{x:1 for x in r['required_reviews'][k]}} for k,d in self.request()['resources'].items()}
        self.assertFalse(release_check(self.request(mode='publish',approvals=approvals,review_snapshot_sha256=r['review_snapshot_sha256']))['ready'])

    def test_removed_content_does_not_count_as_fixed(self):
        self.c['tags']=['invalid_tag'];a=snapshot(self.request())
        r=snapshot({'resources':{'notice':self.post},'ledger':a['ledger'],'previous_sha256':a['head_sha256'],'closed_set':True,'remove':['mara']})
        self.assertFalse(r['resolved_findings']);self.assertTrue(r['removed_resource_findings'])
    def test_removed_key_cannot_be_reused_for_other_identity(self):
        a=snapshot(self.request());r=snapshot({'resources':{'notice':self.post},'ledger':a['ledger'],'previous_sha256':a['head_sha256'],'closed_set':True,'remove':['mara']})
        self.c['id']='22222222-2222-4222-8222-222222222222'
        self.assertRaises(ValueError,snapshot,self.request(ledger=r['ledger'],previous_sha256=r['head_sha256']))
    def test_snapshot_hash_independent_of_request_key_order(self):
        a=snapshot(self.request());b=snapshot({'closed_set':True,'resources':{'notice':self.post,'mara':self.c}})
        self.assertEqual(a['head_sha256'],b['head_sha256'])
    def test_changed_audit_scope_not_comparable(self):
        a=snapshot(self.request());b=snapshot(self.request(ledger=a['ledger'],previous_sha256=a['head_sha256'],closed_set=False))
        self.assertFalse(b['comparable_findings']);self.assertIsNone(b['resolved_findings'])

class OpeningMatrixIntegration(unittest.TestCase):
    def test_companion_openings_only(self):
        source=json.loads((Path(__file__).resolve().parents[2]/'templates/companions/single.draft.json').read_text());source['starting_scenarios']=[{'title':'One','message':'The lantern flickers while Mara watches the silent harbor.','portrait_id':None},{'title':'Two','message':'The lantern flickers while Mara watches the quiet harbor.','portrait_id':None}];source['card']=source['starting_scenarios'][0]['message'];r=profile(source)['opening_matrix'];self.assertEqual(r['opening_count'],2);self.assertEqual(r['pairs'][0]['left'],'starting_scenarios[0].message');self.assertEqual(r['pairs'][0]['right'],'starting_scenarios[1].message')
    def test_not_companion(self):
        self.assertNotIn('opening_matrix',profile({'kind':'post','title':'Release','body':'The harbor is open.'}))
