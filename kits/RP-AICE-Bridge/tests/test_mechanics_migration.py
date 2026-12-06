import copy, hashlib, unittest, json, subprocess, sys, tempfile
from pathlib import Path
from test_mechanics_lifecycle import fixture, observed
from mechanics_lifecycle import digest
from bridge_core.mechanics_migration import review_migration


def request():
    a=fixture()
    for s in a['states']: s['unit']='items'
    b=copy.deepcopy(a)
    art=b['artifacts'][0]; art['id']='playbook'; art['text']='Reviewed destination rules: only the inventory owner writes stock.'; art['sha256']=hashlib.sha256(art['text'].encode()).hexdigest()
    for s in b['states']:
        if s['owner']: s['owner']='playbook'
        s['id']='dest_'+s['id']
    for c in b['cases']:
        for step in c['steps']:
            step['actor']='playbook'; step['expected']={'dest_'+k:v for k,v in step['expected'].items()}
    return {'schema':'rp-aice.mechanics-migration/v1', 'source':{'tool':'JAICE','plan':a,'observations':observed(a)},'destination':{'tool':'SPAICE','plan':b,'observations':observed(b)}, 'state_map':{'stock':'dest_stock','capacity':'dest_capacity'},'artifact_rows':[{'source':['/inventory'],'target':['/playbook'],'mode':'adapted','reason':'Reviewed source and target'}], 'destination_features':{'playbook':{'placement':'code','free':'unverified','evidence':'Synthetic candidate; verify target host'}}}

def refresh(r,side):
    r[side]['observations']=observed(r[side]['plan'])

class MigrationTests(unittest.TestCase):
    def test_candidate(self):
        x=review_migration(request()); self.assertEqual(x['review_status'],'PROVISIONAL');self.assertEqual(x['comparable_steps'],6);self.assertEqual(x['matching_expected_steps'],6);self.assertEqual(x['matching_observed_transitions'],6); self.assertFalse(x['native_verified']);self.assertFalse(x['semantic_equivalence_certified'])
    def test_unmapped_state_blocks(self):
        r=request();del r['state_map']['stock'];self.assertEqual(review_migration(r)['review_status'],'BLOCKED')
    def test_collision_rejected(self):
        r=request();r['state_map']['capacity']='dest_stock';self.assertRaises(ValueError,review_migration,r)
    def test_unknown_state_rejected(self):
        r=request();r['state_map']['stock']='missing';self.assertRaises(ValueError,review_migration,r)
    def test_stale_observation(self):
        r=request();r['destination']['plan']['states'][0]['unit']='coins';self.assertRaises(ValueError,review_migration,r)
    def test_changed_unit(self):
        r=request();r['destination']['plan']['states'][0]['unit']='coins';refresh(r,'destination');x=review_migration(r);self.assertEqual(x['review_status'],'BLOCKED');self.assertIn('state_contract_difference',x['blockers'])
    def test_missing_unit(self):
        r=request();del r['destination']['plan']['states'][0]['unit'];refresh(r,'destination');x=review_migration(r);self.assertEqual(x['comparable_steps'],0);self.assertIn('state_unit_unknown',[f['code'] for f in x['findings']])
    def test_bound_change(self):
        r=request();r['destination']['plan']['states'][0]['max']=9;refresh(r,'destination');self.assertIn('state_contract_difference',review_migration(r)['blockers'])
    def test_input_change(self):
        r=request();r['destination']['plan']['cases'][0]['steps'][0]['input']='different input';refresh(r,'destination');x=review_migration(r);self.assertEqual(x['comparable_steps'],0)
    def test_event_change(self):
        r=request();s=r['destination']['plan']['cases'][0]['steps'];s[0]['event']=s[1]['event']='new';refresh(r,'destination');self.assertEqual(review_migration(r)['comparable_steps'],0)
    def test_expected_regression(self):
        r=request();s=r['destination']['plan']['cases'][0]['steps'];
        for i in (0,1,2,3,5):s[i]['expected']['dest_stock']=2
        refresh(r,'destination');x=review_migration(r);self.assertIn('expected_state_difference',x['blockers']);self.assertEqual(x['matching_expected_steps'],1)
    def test_missing_capture(self):
        r=request();del r['destination']['observations'];x=review_migration(r);self.assertEqual(x['matching_observed_transitions'],0);self.assertEqual(x['destination_audit']['status'],'INCOMPLETE')
    def test_capture_mismatch(self):
        r=request();r['destination']['observations']['cases'][0]['steps'][0]['state']['dest_stock']=1;x=review_migration(r);self.assertIn('destination_observation_mismatch',x['blockers']);self.assertEqual(x['matching_observed_transitions'],0)
    def test_source_mismatch(self):
        r=request();r['source']['observations']['cases'][0]['steps'][0]['state']['stock']=1;self.assertIn('source_observation_mismatch',review_migration(r)['blockers'])
    def test_paid(self):
        r=request();r['destination_features']['playbook']['free']='paid';self.assertIn('paid_destination_feature',review_migration(r)['blockers'])
    def test_narrative_is_not_deterministic(self):
        r=request();r['destination_features']['playbook']['placement']='narrative';x=review_migration(r);self.assertIn('narrative_adaptation',[f['code'] for f in x['findings']]);self.assertFalse(x['semantic_equivalence_certified'])
    def test_archive_not_active(self):
        r=request();r['destination_features']['playbook']['placement']='archive';self.assertIn('inactive_destination_artifact',review_migration(r)['blockers'])
    def test_exact_mismatch(self):
        r=request();r['artifact_rows'][0]['mode']='exact';self.assertIn('artifact_exact_mismatch',review_migration(r)['blockers'])
    def test_unmapped_artifact(self):
        r=request();r['artifact_rows']=[];self.assertIn('artifact_coverage_incomplete',review_migration(r)['blockers'])
    def test_scope_mismatch(self):
        r=request();r['destination']['plan']['scope']['branch']='other';refresh(r,'destination');self.assertRaises(ValueError,review_migration,r)
    def test_same_tool(self):
        r=request();r['destination']['tool']='JAICE';self.assertRaises(ValueError,review_migration,r)
    def test_unknown_tool(self):
        r=request();r['destination']['tool']='UNKNOWN';self.assertRaises(ValueError,review_migration,r)
    def test_extra_case(self):
        r=request();c=copy.deepcopy(r['destination']['plan']['cases'][0]);c['id']='extra';r['destination']['plan']['cases'].append(c);refresh(r,'destination');self.assertIn('case_coverage_difference',[f['code'] for f in review_migration(r)['findings']])
    def test_cli_no_overwrite(self):
        r=request();r['destination_features']['playbook']['free']='paid'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'request.json';o=Path(d)/'report.json';p.write_text(json.dumps(r));cmd=[sys.executable,'bridge.py','review-mechanics-migration',str(p),'--output',str(o)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,1,a.stderr);self.assertEqual(json.loads(o.read_text())['review_status'],'BLOCKED');old=o.read_bytes();self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(o.read_bytes(),old)
    def test_owner_change(self):
        r=request(); p=r['destination']['plan']; p['states'][1]['owner']='playbook';refresh(r,'destination');self.assertIn('state_contract_difference',review_migration(r)['blockers'])
    def test_mixed_basis_withholds_observation_comparison(self):
        r=request();r['destination']['observations']['basis']='native_capture';x=review_migration(r);self.assertEqual(x['matching_observed_transitions'],0);self.assertIn('observation_basis_difference',[f['code'] for f in x['findings']])
    def test_retained_active_source_blocks(self):
        r=request();r['artifact_rows']=[{'source':['/inventory'],'target':[],'mode':'retained','reason':'Archive only'},{'source':[],'target':['/playbook'],'mode':'added','reason':'Independent target'}];self.assertIn('active_source_artifact_unmapped',review_migration(r)['blockers'])
    def test_checkpoint_change(self):
        r=request();s=r['destination']['plan']['cases'][0]['steps'];s[3]['checkpoint']=s[5]['checkpoint']='new';refresh(r,'destination');self.assertEqual(review_migration(r)['comparable_steps'],0)
    def test_archive_only_paid_evidence_not_requirement(self):
        r=request(); p=r['destination']['plan'];p['artifacts'].append({'id':'old','text':'archived old source','sha256':hashlib.sha256(b'archived old source').hexdigest()});r['artifact_rows'].append({'source':[],'target':['/old'],'mode':'added','reason':'Archive metadata only'});r['destination_features']['old']={'placement':'archive','free':'paid','evidence':'Historical feature unavailable free, not used'};refresh(r,'destination');self.assertNotIn('paid_destination_feature',review_migration(r)['blockers'])

    def test_active_render_mapped_only_to_archive_blocks(self):
        r=request()
        for side, ident, body in [('source','old_render','Original render logic'),('destination','new_render','New render logic'),('destination','archived_render','Original render logic')]:
            plan=r[side]['plan'];plan['artifacts'].append({'id':ident,'text':body,'sha256':hashlib.sha256(body.encode()).hexdigest()})
            if ident!='archived_render':
                step={'id':'render','operation':'render','actor':ident,'input':'render current stock','expected':copy.deepcopy(plan['cases'][0]['steps'][-1]['expected'])}
                plan['cases'][0]['steps'].append(step)
            refresh(r,side)
        r['artifact_rows'] += [{'source':['/old_render'],'target':['/archived_render'],'mode':'exact'}, {'source':[],'target':['/new_render'],'mode':'added','reason':'New renderer without established mapping'}]
        for ident,placement in [('new_render','code'),('archived_render','archive')]:
            r['destination_features'][ident]={'placement':placement,'free':'unverified','evidence':'Fixture placement'}
        x=review_migration(r)
        self.assertIn('active_source_artifact_archive_only',x['blockers'])
        self.assertEqual(x['review_status'],'BLOCKED')
        # A reviewed mapping to both a live renderer and archived copy is not archive-only.
        r['artifact_rows'][-2:] = [{'source':['/old_render'],'target':['/archived_render','/new_render'],'mode':'adapted','reason':'Reviewed active replacement and retained original'}]
        x=review_migration(r)
        self.assertNotIn('active_source_artifact_archive_only',x['blockers'])
        self.assertEqual(x['review_status'],'PROVISIONAL')
