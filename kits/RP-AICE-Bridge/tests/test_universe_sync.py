import copy, unittest, tempfile, subprocess, sys, json
from pathlib import Path
from resource_coherence import fingerprint
from test_universe_maintenance import fixture, request, change_rank
from bridge_core.universe_sync import review, SCHEMA
from bridge_core.trace_audit import ROUTES


def export(before, ident, tool, source):
    fields=before['resources'][source]['fields']
    payload={'text':fields['text']}
    return {'id':ident,'tool':tool,'edition':'synthetic','source_bindings':{source:fingerprint(before['resources'][source])},'baseline':payload,'baseline_sha256':fingerprint(payload),'observed':copy.deepcopy(payload),'observed_sha256':fingerprint(payload),'mapping_rows':[{'source':['/'+source+'/text'],'target':['/text'],'mode':'exact'}]}


def sample():
    b=fixture(); a=copy.deepcopy(b); change_rank(a)
    return {'schema':SCHEMA,'maintenance':request(b,a),'exports_complete':True,'exports':[export(b,'j','JAICE','card'),export(b,'s','SPAICE','persona'),export(b,'v','VFAICE','other')]}


class SyncTests(unittest.TestCase):
    def test_dependency_and_independent_fact_projection(self):
        r=review(sample()); self.assertEqual([x['status'] for x in r['exports']],['canon_review_required','canon_review_required','unchanged_in_supplied_inventory'])
        self.assertEqual(r['batches']['JAICE'],['j']); self.assertNotIn('VFAICE',r['batches'])
    def test_local_changes_preserved_before_regeneration(self):
        q=sample(); e=q['exports'][0]; e['observed']['text']='Local edit'; e['observed_sha256']=fingerprint(e['observed']); r=review(q)
        self.assertEqual(r['exports'][0]['status'],'reconcile_local_changes'); self.assertTrue(r['exports'][0]['source_affected'])
    def test_missing_readback_not_deletion(self):
        q=sample(); q['exports'][2].update(observed=None,observed_sha256=None)
        self.assertEqual(review(q)['exports'][2]['status'],'evidence_incomplete')
    def test_incomplete_inventory_never_unchanged(self):
        q=sample(); q['maintenance']['inventory_complete']['after']=False
        self.assertEqual(review(q)['exports'][2]['status'],'evidence_incomplete')
    def test_missing_source_distinguished(self):
        for complete in (True,False):
            q=sample(); a=q['maintenance']['after']; del a['resources']['other']; a['claims']=[c for c in a['claims'] if c['resource']!='other']; a['profiles']=[p for p in a['profiles'] if p['id']!='alt']; q['maintenance']['after_sha256']=fingerprint(a); q['maintenance']['inventory_complete']['after']=complete
            self.assertEqual(review(q)['exports'][2]['status'],'source_removed_review' if complete else 'source_not_supplied')
    def test_stale_source_binding_rejected(self):
        q=sample(); q['exports'][0]['source_bindings']['card']='0'*64
        with self.assertRaises(ValueError):review(q)
    def test_stale_baseline_rejected(self):
        q=sample(); q['exports'][0]['baseline']['text']='Changed'
        with self.assertRaises(ValueError):review(q)
    def test_stale_observation_rejected(self):
        q=sample(); q['exports'][0]['observed']['text']='Changed'
        with self.assertRaises(ValueError):review(q)
    def test_duplicate_export_rejected(self):
        q=sample(); q['exports'].append(q['exports'][0])
        with self.assertRaises(ValueError):review(q)
    def test_unknown_tool_rejected(self):
        q=sample(); q['exports'][0]['tool']='UNKNOWN'
        with self.assertRaises(ValueError):review(q)
    def test_all_specialist_routes(self):
        for tool in ROUTES:
            with self.subTest(tool=tool):
                q=sample(); q['exports'][0]['tool']=tool; self.assertEqual(review(q)['exports'][0]['tool'],tool)
    def test_exact_mapping_mismatch_blocks(self):
        q=sample(); e=q['exports'][2]; e['baseline']['text']='Wrong'; e['baseline_sha256']=fingerprint(e['baseline']); e['observed']=copy.deepcopy(e['baseline']); e['observed_sha256']=fingerprint(e['observed'])
        self.assertEqual(review(q)['exports'][2]['status'],'mapping_review_required')
    def test_unmapped_fields_not_certified(self):
        q=sample(); q['exports'][2]['mapping_rows']=[]
        self.assertEqual(review(q)['exports'][2]['status'],'mapping_review_required')
    def test_scope_change_requires_review(self):
        q=sample(); a=q['maintenance']['after']; a['resources']['other']['branch']='new'; q['maintenance']['after_sha256']=fingerprint(a)
        self.assertEqual(review(q)['exports'][2]['status'],'scope_review')
    def test_missing_transitive_source(self):
        q=sample(); a=q['maintenance']['after']; del a['resources']['book']; a['profiles'][0]['active'].remove('book'); q['maintenance']['after_sha256']=fingerprint(a)
        self.assertEqual(review(q)['exports'][0]['status'],'source_removed_review')
    def test_does_not_mutate_or_certify(self):
        q=sample(); old=copy.deepcopy(q); r=review(q); self.assertEqual(q,old); self.assertFalse(r['native_verified']); self.assertFalse(r['free_release_certified']); self.assertFalse(r['automatic_regeneration'])
    def test_cli_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'q.json'; p.write_text(json.dumps(sample())); out=Path(d)/'out.json'; args=[sys.executable,'bridge.py','review-universe-sync',str(p),'--output',str(out)]
            r=subprocess.run(args,capture_output=True,text=True); self.assertEqual(r.returncode,0,r.stdout+r.stderr); self.assertEqual(json.loads(out.read_text()),review(sample())); self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
    def test_partial_export_inventory_reported(self):
        q=sample(); q['exports_complete']=False; self.assertFalse(review(q)['exports_complete_declared'])

    def test_corrected_projection_yields_regeneration_candidate(self):
        q=sample(); a=q['maintenance']['after']; a['resources']['persona']['fields']['text']='Mara is admiral.'; a['resources']['persona']['sha256']=fingerprint(a['resources']['persona']['fields']); a['claims'][1].update(value='admiral',quote='Mara is admiral.'); q['maintenance']['after_sha256']=fingerprint(a)
        self.assertEqual([x['status'] for x in review(q)['exports']][:2],['review_for_regeneration','review_for_regeneration'])
    def test_context_only_change_requires_review(self):
        q=sample(); a=q['maintenance']['after']; a['profiles'][2]['limit']=90; q['maintenance']['after_sha256']=fingerprint(a)
        self.assertEqual(review(q)['exports'][2]['status'],'context_review_required')
    def test_adapted_mapping_review_bound_to_historical_payload(self):
        from bridge_core.migration_ledger import audit
        q=sample(); e=q['exports'][2]; e['baseline']={'text':'Mara guards the harbor.','native_style':'short'}; e['baseline_sha256']=fingerprint(e['baseline']); e['observed']=copy.deepcopy(e['baseline']); e['observed_sha256']=fingerprint(e['observed']); e['mapping_rows']=[{'source':['/other/text'],'target':['/text'],'mode':'adapted','reason':'Native phrasing'},{'source':[],'target':['/native_style'],'mode':'added','reason':'Native style'}]
        self.assertEqual(review(q)['exports'][2]['status'],'mapping_review_required')
        ledger=audit({'source':{'other':q['maintenance']['before']['resources']['other']['fields']},'target':e['baseline'],'rows':e['mapping_rows']})
        e['mapping_review']={'ledger_sha256':ledger['ledger_sha256'],'accepted_rows':[0,1],'reference':'Synthetic review'}
        self.assertEqual(review(q)['exports'][2]['status'],'unchanged_in_supplied_inventory')
        e['mapping_rows'][1]['reason']='Different review reason'
        self.assertEqual(review(q)['exports'][2]['status'],'mapping_review_required')
    def test_batch_groups_separate_editions(self):
        q=sample(); e=copy.deepcopy(q['exports'][0]); e.update(id='j2',edition='other edition'); q['exports'].append(e)
        groups=review(q)['batch_groups']; self.assertEqual(len([g for g in groups if g['tool']=='JAICE']),2)
    def test_cli_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'q.json'; p.write_text('{"schema":"x","schema":"y"}')
            r=subprocess.run([sys.executable,'bridge.py','review-universe-sync',str(p)],capture_output=True,text=True); self.assertNotEqual(r.returncode,0); self.assertIn('Duplicate JSON key',r.stdout)
