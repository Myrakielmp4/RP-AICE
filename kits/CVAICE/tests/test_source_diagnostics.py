import unittest
from copy import deepcopy
from pathlib import Path
import importlib
from editorial_revision import digest

root=Path(__file__).resolve().parents[2] if Path(__file__).resolve().parent.parent.name=='tools' else Path(__file__).resolve().parents[1]
module=importlib.import_module(root.name+'_CORE.evidence_review' if (root/(root.name+'_CORE')/'evidence_review.py').exists() else 'evidence_review')

class SourceDiagnostics(unittest.TestCase):
    def plan(self):
        kind=next(iter(module.WEIGHTS))
        catalog=module.checklist(kind)['checks']
        check=next(c for c in catalog if c['dimension']=='function')
        p={'kind':kind,'scope':'case','revision':'r1','features':['opening'], 'checks':{c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic fixture'} for c in catalog},'issues':[{'id':'agency-1','dimension':check['dimension'],'check':check['id'],'severity':'major','status':'open','evidence':'The greeting assigns a choice','location':'opening','correction':'Leave the choice open','witnesses':[{'field':'opening','start':0,'end':19,'quote':'You agree to leave.'}]}]}
        return self.bind(p,{'opening':'You agree to leave.','bio':'A harbor keeper.'})
    def bind(self,p,fields):
        p['source_snapshot']={'fields':fields,'sha256':digest(fields)};return p
    def fixed(self,a,fields):
        b=deepcopy(a);b['revision']='r2';self.bind(b,fields)
        q=fields['opening'];i=b['issues'][0];i.update(status='fixed',resolution_evidence='Rechecked final greeting',resolution_witnesses=[{'field':'opening','start':0,'end':len(q),'quote':q}]);i.pop('witnesses');return b
    def test_exact_source(self):
        r=module.evidence_review(self.plan());self.assertEqual(r['source_binding']['matched_issue_ids'],['agency-1']);self.assertFalse(r['source_binding']['semantic_verified'])
    def test_fabricated_quote(self):
        p=self.plan();p['issues'][0]['witnesses'][0]['quote']='Invented evidence!!';self.assertRaises(ValueError,module.evidence_review,p)
    def test_stale_digest(self):
        p=self.plan();p['source_snapshot']['fields']['bio']='Changed';self.assertRaises(ValueError,module.evidence_review,p)
    def test_stale_offset(self):
        p=self.plan();p['issues'][0]['witnesses'][0]['end']=18;self.assertRaises(ValueError,module.evidence_review,p)
    def test_real_edit(self):
        a=self.plan();b=self.fixed(a,{'opening':'Will you leave?','bio':'A harbor keeper.'});r=module.evidence_review(b,a);self.assertEqual(r['source_binding']['matched_issue_ids'],['agency-1']);self.assertTrue(r['scorecard']['progress']['comparable'])
    def test_unchanged_source(self):
        a=self.plan();b=self.fixed(a,a['source_snapshot']['fields']);r=module.evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable']);self.assertIsNone(r['scorecard']['global_review_score'])
    def test_unrelated_edit(self):
        a=self.plan();b=self.fixed(a,{'opening':'You agree to leave.','bio':'An old harbor keeper.'});r=module.evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable']);self.assertEqual(r['source_binding']['unchanged_fix_ids'],['agency-1'])
    def test_same_field_unrelated_edit(self):
        a=self.plan();b=self.fixed(a,{'opening':'The rain falls. You agree to leave.','bio':'A harbor keeper.'});r=module.evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable']);self.assertEqual(r['source_binding']['unchanged_fix_ids'],['agency-1'])
    def test_missing_resolution_witness(self):
        a=self.plan();b=self.fixed(a,{'opening':'Will you leave?','bio':'A harbor keeper.'});b['issues'][0].pop('resolution_witnesses');r=module.evidence_review(b,a);self.assertIsNone(r['scorecard']['global_review_score']);self.assertFalse(r['scorecard']['progress']['comparable'])
    def test_mixed_legacy_comparison(self):
        a=self.plan();b=self.fixed(a,{'opening':'Will you leave?','bio':'A harbor keeper.'});a.pop('source_snapshot');a['issues'][0].pop('witnesses');r=module.evidence_review(b,a);self.assertFalse(r['scorecard']['progress']['comparable'])
    def test_witness_without_snapshot(self):
        p=self.plan();p.pop('source_snapshot');self.assertRaises(ValueError,module.evidence_review,p)
    def test_nonmutating(self):
        p=self.plan();a=deepcopy(p);module.evidence_review(p);self.assertEqual(a,p)
    def test_fixed_without_baseline(self):
        a=self.plan();b=self.fixed(a,{'opening':'Will you leave?','bio':'A harbor keeper.'});r=module.evidence_review(b);self.assertIsNone(r['scorecard']['global_review_score']);self.assertEqual(r['source_binding']['unpaired_fixed_ids'],['agency-1'])
