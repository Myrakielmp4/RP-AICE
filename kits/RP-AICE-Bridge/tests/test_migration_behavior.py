import copy, json, unittest, tempfile, subprocess, sys
from pathlib import Path
from bridge_core.migration_behavior import review_migration, ROUTES, fingerprint
from context_ledger import CATEGORIES

ROOT=Path(__file__).resolve().parents[1]
def side(tool,status='supported',n=3,text='Mara waits.'):
    t={'schema':tool.lower()+'.roleplay-transcript/v1','turns':[{'role':role,'content':s} for i in range(n) for role,s in [('user',f'Check {i}.'),('assistant',text+f' {i}')]]}
    t['behavior_review']={'schema':'rp-aice.behavior-review/v1','source_sha256':fingerprint(t),'reviewed_turns':list(range(1,2*n+1)),'observations':[],'assessments':[{'id':'agency','criterion':'agency','status':status,'reason':'Synthetic review.','evidence':[{'turn':2,'start':0,'quote':t['turns'][1]['content']}]}]}
    return {'trace':t,'trace_sha256':fingerprint(t),'conditions':{'model':'fixture'},'resources':[{'id':'character','kind':'character','text':text}]}
def req(n=3):
    return {'schema':'rp-aice.migration-behavior/v1','comparison':{'schema':'rp-aice.long-comparison/v1','mode':'migration','before':side('JAICE',n=n),'after':side('SPAICE','concern',n,'Mara directs the visitor.'),'checkpoints':[{'id':'agency-check','before':'agency','after':'agency','reason':'Same situation.'}]}}
def context(s,cap=100,free='unverified'):
    return {'trace_sha256':s['trace_sha256'],'side_sha256':fingerprint(s),'ledger':{'model':'fixture','limit':{'scope':'total_context','tokens':cap,'source':'synthetic','free_evidence':free},'scenarios':{k:{'components':[{'id':c,'category':c,'basis':'estimate','tokens':10} for c in CATEGORIES]} for k in ('low','typical','worst')}}}
def mappings(r):
    r['mapping_rows']=[{'source':['/character'],'target':['/character'],'mode':'adapted','reason':'Different text.'}]
    r['loss_links']=[{'checkpoint':'agency-check','row':0,'kind':'narrative','reason':'Possible change in autonomy.'}]
    return r
class MigrationBehavior(unittest.TestCase):
    def test_cross_platform_descriptive(self):
        x=review_migration(req());self.assertEqual(x['comparison']['comparison_status'],'descriptive_only');self.assertEqual(x['comparison']['checkpoints'][0]['classification'],'observed_difference');self.assertFalse(x['causality_verified']);self.assertEqual(x['handoffs'][0]['tool'],'SPAICE')
    def test_all_routes(self):
        self.assertEqual(len(ROUTES),36)
        for tool in ROUTES:
            with self.subTest(tool=tool):
                r=req();r['comparison']['after']=side(tool,'concern') if tool!='JAICE' else side('STAICE','concern');r['comparison']['before']=side('SPAICE' if tool=='JAICE' else 'JAICE');
                if tool=='JAICE':r['comparison']['after']=side('JAICE','concern')
                self.assertEqual(review_migration(r)['handoffs'][0]['tool'],tool)
    def test_same_platform_rejected(self):
        r=req();r['comparison']['after']=side('JAICE','concern');self.assertRaises(ValueError,review_migration,r)
    def test_unknown_platform_rejected(self):
        r=req();r['comparison']['after']=side('unknown','concern');self.assertRaises(ValueError,review_migration,r)
    def test_stale_trace(self):
        r=req();r['comparison']['after']['trace_sha256']='0'*64;self.assertRaises(ValueError,review_migration,r)
    def test_source_untouched(self):
        r=req();original=copy.deepcopy(r);x=review_migration(r);self.assertEqual(r,original);self.assertEqual(x['comparison']['histories']['before']['transcript_sha256'],r['comparison']['before']['trace_sha256'])
    def test_long_2000(self):self.assertEqual(review_migration(req(2000))['comparison']['histories']['after']['assistant_replies'],2000)
    def test_long_2001_reject(self):self.assertRaises(ValueError,review_migration,req(2001))
    def test_existing_concern(self):
        r=req();r['comparison']['before']=side('JAICE','concern');x=review_migration(r);self.assertEqual(x['handoffs'][0]['classification'],'concern_also_observed_in_source');self.assertEqual(x['handoffs'][0]['review_tools'],['JAICE','SPAICE'])
    def test_uncertain(self):
        r=req();r['comparison']['before']=side('JAICE','uncertain');self.assertEqual(review_migration(r)['handoffs'][0]['classification'],'unresolved')
    def test_no_checkpoint(self):
        r=req();r['comparison']['checkpoints']=[];x=review_migration(r);self.assertEqual(x['handoffs'],[]);self.assertFalse(x['behavior_equivalence_verified'])
    def test_mapping_hypothesis(self):
        x=review_migration(mappings(req()));self.assertTrue(x['mapping']['coverage_complete']);self.assertFalse(x['mapping']['review_complete']);self.assertEqual(x['loss_links'][0]['status'],'reviewer_hypothesis');self.assertFalse(x['loss_links'][0]['cause_verified'])
    def test_invalid_mapping_reference(self):
        r=mappings(req());r['loss_links'][0]['row']=1;self.assertRaises(ValueError,review_migration,r)
    def test_exact_mapping_not_loss(self):
        r=mappings(req());r['comparison']['after']['resources']=copy.deepcopy(r['comparison']['before']['resources']);r['mapping_rows'][0]['mode']='exact';self.assertRaises(ValueError,review_migration,r)
    def test_mapping_missing(self):
        r=mappings(req());del r['mapping_rows'];self.assertRaises(ValueError,review_migration,r)
    def test_context_overflow(self):
        r=req();r['context']={'after':context(r['comparison']['after'])};x=review_migration(r);self.assertEqual(x['context']['after']['scenarios']['worst']['status'],'ESTIMATED_OVERFLOW');self.assertEqual(x['review_status'],'BLOCKED');self.assertIsNone(x['context']['before'])
    def test_context_paid(self):
        r=req();r['context']={'after':context(r['comparison']['after'],1000,'paid')};self.assertEqual(review_migration(r)['review_status'],'BLOCKED')
    def test_context_stale(self):
        r=req();r['context']={'after':context(r['comparison']['before'])};self.assertRaises(ValueError,review_migration,r)
    def test_context_model_mismatch(self):
        r=req();r['context']={'after':context(r['comparison']['after'])};r['context']['after']['ledger']['model']='other';self.assertRaises(ValueError,review_migration,r)
    def test_free_fit_not_certified(self):
        r=req();r['context']={'after':context(r['comparison']['after'],1000,'verified')};self.assertEqual(review_migration(r)['review_status'],'PROVISIONAL')
    def test_revision_exact_baseline(self):
        r=req();r['revision']={'schema':'rp-aice.long-comparison/v1','mode':'revision','before':copy.deepcopy(r['comparison']['after']),'after':side('SPAICE','supported'),'checkpoints':[{'id':'repair','before':'agency','after':'agency','reason':'Recheck the same issue.'}]};x=review_migration(r);self.assertEqual(x['revision']['linked_checkpoints'],[{'migration':'agency-check','revision':'repair'}]);self.assertFalse(x['revision']['resolution_verified'])
    def test_revision_stale_baseline(self):
        r=req();r['revision']={'schema':'rp-aice.long-comparison/v1','mode':'revision','before':side('SPAICE','concern'),'after':side('SPAICE','supported'),'checkpoints':[]};self.assertRaises(ValueError,review_migration,r)
    def test_revision_other_platform(self):
        r=req();r['revision']={'schema':'rp-aice.long-comparison/v1','mode':'revision','before':copy.deepcopy(r['comparison']['after']),'after':side('STAICE'),'checkpoints':[]};self.assertRaises(ValueError,review_migration,r)
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'request.json';o=Path(d)/'report.json';p.write_text(json.dumps(req()));cmd=[sys.executable,str(ROOT/'bridge.py'),'review-migration-behavior',str(p),'--output',str(o)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stdout+a.stderr);old=o.read_bytes();self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(o.read_bytes(),old)
    def test_context_resource_snapshot_stale(self):
        r=req();r['context']={'after':context(r['comparison']['after'])};r['comparison']['after']['resources'][0]['text']='Changed after context review.';self.assertRaises(ValueError,review_migration,r)
    def test_changed_reply_elsewhere_not_repair(self):
        r=req();a=r['comparison']['after'];b=copy.deepcopy(a);t=b['trace'];t.pop('behavior_review');t['turns'][3]['content']='Unrelated changed reply.';t['behavior_review']={'schema':'rp-aice.behavior-review/v1','source_sha256':fingerprint(t),'reviewed_turns':list(range(1,7)),'observations':[],'assessments':[{'id':'agency','criterion':'agency','status':'supported','reason':'Reinterpreted unchanged evidence.','evidence':[{'turn':2,'start':0,'quote':t['turns'][1]['content']}]}]};b['trace_sha256']=fingerprint(t);b['resources'][0]['text']='Other edit.'
        conditions={k:'fixture' for k in ('platform_version','model','settings','persona','scenario','opening','context','mode','sampling')};a['conditions']=conditions;b['conditions']=copy.deepcopy(conditions)
        r['revision']={'schema':'rp-aice.long-comparison/v1','mode':'revision','before':copy.deepcopy(a),'after':b,'checkpoints':[{'id':'repair','before':'agency','after':'agency','reason':'Same evidence.'}]};self.assertEqual(review_migration(r)['revision']['comparison']['checkpoints'][0]['classification'],'observed_difference')
    def test_source_overflow_not_destination_blocker(self):
        r=req();r['context']={'before':context(r['comparison']['before'])};self.assertEqual(review_migration(r)['review_status'],'PROVISIONAL')
    def test_exact_mapping_mismatch_blocks(self):
        r=req();r['mapping_rows']=[{'source':['/character'],'target':['/character'],'mode':'exact'}];x=review_migration(r);self.assertEqual(x['review_status'],'BLOCKED');self.assertIn('mapping_exact_mismatch',x['block_reasons'])
    def test_gap_cannot_label_migration_difference(self):
        r=req();a=r['comparison']['after'];a['trace']['behavior_review']['reviewed_turns'].remove(3);a['trace_sha256']=fingerprint(a['trace']);self.assertEqual(review_migration(r)['handoffs'][0]['classification'],'unresolved')
    def test_blocked_cli_exit_with_report(self):
        with tempfile.TemporaryDirectory() as d:
            r=req();r['context']={'after':context(r['comparison']['after'])};p=Path(d)/'request.json';o=Path(d)/'report.json';p.write_text(json.dumps(r));a=subprocess.run([sys.executable,str(ROOT/'bridge.py'),'review-migration-behavior',str(p),'--output',str(o)],capture_output=True,text=True);self.assertEqual(a.returncode,1);self.assertEqual(json.loads(o.read_text())['review_status'],'BLOCKED')
