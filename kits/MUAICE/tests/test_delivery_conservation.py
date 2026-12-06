import copy
import unittest
from test_information_retention import bundle, ref, row, plan
from information_retention import audit
from editorial_revision import apply_revision, digest

class DeliveryConservation(unittest.TestCase):
    def test_implicit_merge(self):
        s=bundle({'bio':'Quiet.','other':'Quiet.'});t=bundle({'bio':'Quiet.'})
        x=audit(plan(s,t,[row(),row(ref(p='/other'))]))
        self.assertEqual(x['status'],'provisional');self.assertIn('target_reuse_review_pending',str(x))
    def test_partial_overlap_not_dedup(self):
        s=bundle({'bio':'ABC','other':'BCD'});t=bundle({'bio':'ABCD'})
        x=audit(plan(s,t,[row(targets=[ref(start=0,end=3)]),row(ref(p='/other'),[ref(start=1,end=4)],'deduplicated')]))
        self.assertEqual(x['status'],'provisional');self.assertIn('target_reuse_review_pending',str(x))
    def test_reordered_fragments(self):
        s=bundle({'bio':'AB'});t=bundle({'bio':'BA'})
        x=audit(plan(s,t,[row(ref(start=0,end=1),[ref(start=1,end=2)]),row(ref(start=1,end=2),[ref(start=0,end=1)])]))
        self.assertEqual(x['status'],'provisional');self.assertIn('text_order_review_pending',str(x))
    def test_exact_dedup_explicit(self):
        s=bundle({'bio':'Quiet.','other':'Quiet.'});t=bundle({'bio':'Quiet.'})
        self.assertEqual(audit(plan(s,t,[row(),row(ref(p='/other'),method='deduplicated')]))['status'],'mapped_reviewed')
    def test_exact_addition_span(self):
        s=bundle({'bio':'Quiet.'});t=bundle({'bio':'Quiet. Invented.'})
        x=audit(plan(s,t,[row(targets=[ref(start=0,end=6)])]))
        f=next(f for f in x['findings'] if f['code']=='unmapped_candidate')
        self.assertEqual(f['unmapped_spans'],[[6,16]])
    def test_exact_loss_span(self):
        s=bundle({'bio':'Quiet. Sailor.'});t=bundle({'bio':'Quiet.'})
        x=audit(plan(s,t,[row(ref(start=0,end=6))]))
        f=next(f for f in x['findings'] if f['code']=='unmapped_source')
        self.assertEqual(f['unmapped_spans'],[[6,14]])
    def test_large_book_delivered(self):
        entries={str(i):{'text':f'Fictional landmark {i}: gate opens at dawn only.','enabled':i%3!=0,'keys':[f'gate {i}'],'unknown':None} for i in range(421)}
        s=bundle({'entries':entries});t=copy.deepcopy(s)
        rows=[row(ref(p=f'/entries/{i}/{p}'),[ref(p=f'/entries/{i}/{p}')]) for i in entries for p in ('text','enabled','keys/0','unknown')]
        self.assertEqual(audit(plan(s,t,rows))['status'],'mapped_reviewed')
        del t['resources']['card']['payload']['entries']['277']
        t['resources']['card']['payload']['entries']['999']={'text':'Unsourced landmark.'}
        x=audit(plan(s,t,[r for r in rows if not r['source']['path'].startswith('/entries/277/')]))
        self.assertEqual(x['status'],'blocked');self.assertEqual(sum(f['code']=='unmapped_source' for f in x['findings']),4);self.assertEqual(sum(f['code']=='unmapped_candidate' for f in x['findings']),1)
    def test_actual_editor_output(self):
        fields={'bio':'Quiet. Sailor.'};p={'scope':'hero','baseline_sha256':digest(fields),'fields':fields,'edits':[{'field':'bio','start':7,'end':14,'before':'Sailor.','after':'Doctor.','issue':'shorten','reason':'shorter'}],'guards':[]}
        result=apply_revision(p)
        x=audit(plan(bundle(fields),bundle(result['fields']),[row(ref(start=0,end=7),[ref(start=0,end=7)])]))
        self.assertEqual(x['status'],'blocked');self.assertIn('unmapped_candidate',str(x));self.assertFalse(x['replacement_allowed'])
