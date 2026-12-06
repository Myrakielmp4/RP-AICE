import copy, hashlib, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from test_context_placement import fixture, bind
from context_placement import digest
from bridge_core.context_migration import review_migration, read_review
from bridge_core.trace_audit import ROUTES


def sample():
    a=fixture(); b=copy.deepcopy(a)
    b['scope']['model']='destination-model';b['ledger']['model']='destination-model';bind(b)
    rows=[{'source':['/'+r['id']],'target':['/'+r['id']],'mode':'exact'} for r in a['resources']]
    return {'schema':'rp-aice.context-migration/v1','source':{'tool':'JAICE','placement':a},'destination':{'tool':'SPAICE','placement':b},'mapping_rows':rows}


def side(r, name='destination'):
    return r[name]['placement']


def codes(r):
    return [x['code'] for x in review_migration(r)['findings']]


class MigrationContextTests(unittest.TestCase):
    def test_exact_source_target(self):
        q=review_migration(sample());self.assertEqual(q['review_status'],'PROVISIONAL');self.assertTrue(q['mapping']['review_complete']);self.assertFalse(q['native_verified']);self.assertFalse(q['free_release_certified']);self.assertEqual(q['requirements'][0]['status'],'exact_passage');self.assertIsNone(q['budget_comparison'])
    def test_all_supported_tools(self):
        for tool in ROUTES-{'JAICE'}:
            with self.subTest(tool=tool):
                r=sample();r['destination']['tool']=tool;self.assertEqual(review_migration(r)['destination_tool'],tool)
    def test_same_tool_refused(self):
        r=sample();r['destination']['tool']='JAICE';self.assertRaises(ValueError,review_migration,r)
    def test_wrong_tool(self):
        r=sample();r['destination']['tool']='invented';self.assertRaises(ValueError,review_migration,r)
    def test_different_branch_refused(self):
        r=sample();side(r)['scope']['branch']='other';bind(side(r));self.assertRaises(ValueError,review_migration,r)
    def test_mapping_exact_mismatch_blocks(self):
        r=sample();p=side(r);p['resources'][1]['text']+=' New text.';bind(p);q=review_migration(r);self.assertEqual(q['review_status'],'BLOCKED');self.assertIn('mapping_exact_mismatch',q['block_reasons'])
    def test_missing_mapping_provisional(self):
        r=sample();r['mapping_rows'].pop(0);q=review_migration(r);self.assertIn('mapping_incomplete',codes(r));self.assertEqual(q['review_status'],'PROVISIONAL')
    def test_missing_requirement(self):
        r=sample();side(r)['requirements'].pop(0);self.assertIn('missing_destination_requirement',codes(r))
    def test_changed_required_text_is_not_equivalence(self):
        r=sample();p=side(r);p['resources'][0]['text']='Preserve player choice.';p['requirements'][0]['quote']='Preserve player choice.';r['mapping_rows'][0].update(mode='adapted',reason='Reworded');bind(p);q=review_migration(r);self.assertEqual(q['requirements'][0]['status'],'adaptation_review');self.assertFalse(q['semantic_equivalence_verified'])
    def test_changed_cases_flagged(self):
        r=sample();side(r)['requirements'][0]['cases']=['worst'];self.assertIn('requirement_case_coverage_changed',codes(r))
    def test_requirement_relocated_without_mapping(self):
        r=sample();p=side(r);p['resources'][2]['text']=p['resources'][0]['text'];p['requirements'][0]['resource']='memory';r['mapping_rows'][2].update(mode='adapted',reason='Changed memory');bind(p);self.assertIn('requirement_mapping_unlinked',codes(r))
    def test_destination_required_absent_blocks(self):
        r=sample();p=side(r);p['cases']['low']['active'].remove('core');bind(p);q=review_migration(r);self.assertIn('destination_required_absent',q['block_reasons']);self.assertEqual(q['review_status'],'BLOCKED')
    def test_unknown_not_absent(self):
        r=sample();p=side(r);p['cases']['low']['active'].remove('core');p['cases']['low']['unknown'].append('core');bind(p);q=review_migration(r);self.assertEqual(q['review_status'],'PROVISIONAL');self.assertIn('activation_unknown',codes(r))
    def test_activation_promotion_candidate(self):
        r=sample();p=side(r);p['resources'][1]['layer']='permanent';p['cases']['low']['active'].append('lore');bind(p);self.assertIn('activation_expanded',codes(r));self.assertIn('layer_changed',codes(r))
    def test_activation_loss_candidate(self):
        r=sample();p=side(r);p['cases']['typical']['active'].remove('memory');bind(p);self.assertIn('activation_reduced',codes(r))
    def test_different_condition_no_comparison(self):
        r=sample();p=side(r);p['cases']['low']['condition']='other';p['cases']['low']['active'].append('lore');bind(p);self.assertIn('case_conditions_differ',codes(r));self.assertNotIn('activation_expanded',codes(r))
    def test_public_promotion_candidate(self):
        r=sample();p=side(r);p['resources'][2]['layer']='public';bind(p);self.assertIn('public_exposure_review',codes(r))
    def test_writer_changes_not_equivalence(self):
        r=sample();side(r)['writers'][0]['store']='different';self.assertIn('writer_mapping_review',codes(r))
    def test_paid_destination_blocks(self):
        r=sample();p=side(r);p['ledger']['limit']['free_evidence']='paid';bind(p);self.assertIn('destination_paid_limit',review_migration(r)['block_reasons'])
    def test_source_paid_is_historical(self):
        r=sample();p=side(r,'source');p['ledger']['limit']['free_evidence']='paid';bind(p);self.assertEqual(review_migration(r)['review_status'],'PROVISIONAL')
    def test_destination_overflow_blocks(self):
        r=sample();p=side(r);p['ledger']['limit']['tokens']=1;bind(p);self.assertIn('destination_context_overflow',review_migration(r)['block_reasons'])
    def test_stale_ledger_rejected(self):
        r=sample();side(r)['cases']['low']['active'].append('lore');self.assertRaises(ValueError,review_migration,r)
    def test_same_model_comparison(self):
        r=sample();p=side(r);p['scope']['model']='synthetic';p['ledger']['model']='synthetic';bind(p);self.assertEqual(review_migration(r)['budget_comparison']['deltas'],{'low':0,'typical':0,'worst':0})
    def test_changed_requirements_not_token_comparable(self):
        r=sample();p=side(r);p['scope']['model']='synthetic';p['ledger']['model']='synthetic';p['requirements'].pop(0);bind(p);self.assertIsNone(review_migration(r)['budget_comparison'])
    def test_split_mapping_review(self):
        r=sample();r['mapping_rows'][0]={'source':['/core','/lore'],'target':['/core','/lore'],'mode':'adapted','reason':'Combined review'};r['mapping_rows'].pop(1);self.assertIn('multi_slice_mapping_review',codes(r))
    def test_evidence_snapshot(self):
        r=sample();p=side(r);art={'fields':{x['id']:x['text'] for x in p['resources']}};r['destination']['evidence']={'artifact':art,'artifact_sha256':digest(art),'bindings':[{'resource':x['id'],'pointer':'/fields/'+x['id'],'start':0} for x in p['resources']]};q=review_migration(r);self.assertEqual(q['evidence']['destination']['bound_resources'],5);self.assertFalse(q['native_verified'])
    def test_evidence_wrong_span(self):
        r=sample();p=side(r);art={'text':'not source'};r['destination']['evidence']={'artifact':art,'artifact_sha256':digest(art),'bindings':[{'resource':p['resources'][0]['id'],'pointer':'/text','start':0}]};self.assertRaises(ValueError,review_migration,r)
    def test_evidence_stale_hash(self):
        r=sample();r['destination']['evidence']={'artifact':{},'artifact_sha256':'stale','bindings':[]};self.assertRaises(ValueError,review_migration,r)
    def test_cli_blocked_and_exclusive_output(self):
        r=sample();p=side(r);p['ledger']['limit']['tokens']=1;bind(p)
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/'request.json';out=Path(d)/'report.json';inp.write_text(json.dumps(r));cmd=[sys.executable,'bridge.py','review-context-migration',str(inp),'--output',str(out)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,1,a.stderr);self.assertEqual(json.loads(out.read_text())['review_status'],'BLOCKED');original=out.read_bytes();b=subprocess.run(cmd,capture_output=True,text=True);self.assertNotEqual(b.returncode,0);self.assertEqual(out.read_bytes(),original)
    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';p.write_text('{"schema":"a","schema":"b"}');self.assertRaises(ValueError,read_review,p)
    def test_removed_required_case_cannot_hide_absence(self):
        r=sample();p=side(r);p['requirements'][0]['cases']=['worst'];p['cases']['low']['active'].remove('core');bind(p);q=review_migration(r);self.assertIn('destination_source_requirement_absent',q['block_reasons'])
    def test_changed_condition_does_not_infer_old_requirement_absence(self):
        r=sample();p=side(r);p['requirements'][0]['cases']=['worst'];p['cases']['low']['active'].remove('core');p['cases']['low']['condition']='other';bind(p);self.assertNotIn('destination_source_requirement_absent',review_migration(r)['block_reasons'])
    def test_multi_slice_public_exposure_candidate(self):
        r=sample();p=side(r);p['resources'][2]['layer']='public';bind(p);r['mapping_rows'][0]={'source':['/core','/memory'],'target':['/core','/memory'],'mode':'adapted','reason':'Redistribution'};r['mapping_rows'].pop(2);self.assertIn('public_exposure_review',codes(r))
    def test_partial_artifact_binding(self):
        r=sample();p=side(r);art={'field':p['resources'][0]['text']};r['source']['evidence']={'artifact':art,'artifact_sha256':digest(art),'bindings':[{'resource':'core','pointer':'/field','start':0}]};q=review_migration(r);self.assertEqual(q['evidence']['source']['unbound_resources'],['bio','lore','memory','script']);self.assertIn('artifact_binding_incomplete',codes(r))
    def test_removed_annotation_cannot_hide_exact_mapped_passage_absence(self):
        r=sample();p=side(r);p['requirements'].pop(0);p['cases']['low']['active'].remove('core');bind(p);q=review_migration(r);self.assertIn('destination_source_requirement_absent',q['block_reasons']);self.assertEqual(q['requirements'][0]['source_required_case_availability']['low'],'absent')
    def test_removed_annotation_still_requires_review_when_passage_available(self):
        r=sample();side(r)['requirements'].pop(0);q=review_migration(r);self.assertEqual(q['review_status'],'PROVISIONAL');self.assertEqual(q['requirements'][0]['source_required_case_availability']['low'],'active');self.assertEqual(q['requirements'][0]['status'],'missing_destination_requirement')
    def test_mapping_id_with_pointer_escapes(self):
        r=sample();old='core';new='core/~';
        for name in ('source','destination'):
            p=side(r,name);p['resources'][0]['id']=new;p['requirements'][0]['resource']=new
            for c in p['cases'].values():c['active']=[new if x==old else x for x in c['active']]
            bind(p)
        r['mapping_rows'][0].update(source=['/core~1~0'],target=['/core~1~0']);self.assertTrue(review_migration(r)['mapping']['review_complete'])
