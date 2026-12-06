import copy
import unittest
from information_retention import audit, digest, inventory


def bundle(payload, cases=('normal','recall'), audience='private', scope='world/main/hero'):
    return {'complete': True, 'resources': {'card': {'scope':scope,'audience':audience,'cases':list(cases),'payload':payload}}}


def ref(r='card', p='/bio', start=None, end=None):
    return {'resource':r,'path':p,'start':start,'end':end}


def row(src=None, targets=None, method='exact', reviewed=True):
    return {'source':src or ref(), 'targets':targets if targets is not None else [ref()], 'method':method,'reviewed':reviewed,'reason':'Compare meaning, scope and availability.'}


def plan(s=None,t=None,rows=None):
    s=s if s is not None else bundle({'bio':'Quiet.'});t=t if t is not None else copy.deepcopy(s)
    return {'schema':'rp-aice.information-retention/v1','source':s,'candidate':t,'source_sha256':digest(s),'candidate_sha256':digest(t),'mappings':rows if rows is not None else [row()]}


class Retention(unittest.TestCase):
    def test_exact(self):
        x=audit(plan());self.assertEqual(x['status'],'mapped_reviewed');self.assertFalse(x['semantic_verified'])
    def test_missing_field(self):
        x=audit(plan(bundle({'bio':'Quiet.','age':31})));self.assertEqual(x['status'],'blocked');self.assertIn('unmapped_source',str(x))
    def test_truncation(self):
        x=audit(plan(bundle({'bio':'Quiet. Former sailor.'}),bundle({'bio':'Quiet.'}),[row(ref(start=0,end=6))]));self.assertEqual(x['status'],'blocked')
    def test_split_reformulate(self):
        s=bundle({'bio':'Quiet. Former sailor.'});t=bundle({'bio':'Reserved.','history':'Previously sailed.'})
        x=audit(plan(s,t,[row(ref(start=0,end=6),[ref()], 'reformulated'),row(ref(start=6,end=21),[ref(p='/history')],'reformulated')]));self.assertEqual(x['status'],'provisional')
    def test_exact_changed(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Loud.'})))['status'],'blocked')
    def test_archive_not_live(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Quiet.'},cases=())))['status'],'blocked')
    def test_narrowed_trigger(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Quiet.'},cases=('recall',))))['status'],'blocked')
    def test_broadened_trigger(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Quiet.'},cases=('normal','recall','other'))))['status'],'blocked')
    def test_split_case_coverage(self):
        t=bundle({'bio':'Quiet.'},cases=('normal',));t['resources']['lore']={'scope':'world/main/hero','audience':'private','cases':['recall'],'payload':{'entry':'Quiet.'}}
        self.assertEqual(audit(plan(t=t,rows=[row(targets=[ref(),ref('lore','/entry')])]))['status'],'mapped_reviewed')
    def test_privacy(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Quiet.'},audience='public')))['status'],'blocked')
    def test_branch(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Quiet.'},scope='world/alt/hero')))['status'],'blocked')
    def test_unreviewed(self):
        self.assertEqual(audit(plan(rows=[row(reviewed=False)]))['status'],'provisional')
    def test_unresolved(self):
        self.assertEqual(audit(plan(rows=[row(targets=[],method='unresolved')]))['status'],'blocked')
    def test_no_removal_method(self):
        with self.assertRaises(ValueError):audit(plan(rows=[row(targets=[],method='deleted')]))
    def test_stale(self):
        p=plan();p['candidate']['resources']['card']['payload']['bio']='Other';self.assertRaises(ValueError,audit,p)
    def test_wrong_path(self):
        with self.assertRaises(ValueError):audit(plan(rows=[row(targets=[ref(p='/nothing')])]))
    def test_duplicate_source(self):
        self.assertRaises(ValueError,audit,plan(rows=[row(),row()]))
    def test_overlap(self):
        self.assertRaises(ValueError,audit,plan(rows=[row(ref(start=0,end=4),[ref(start=0,end=4)]),row(ref(start=3,end=6),[ref(start=3,end=6)])]))
    def test_incomplete(self):
        s=bundle({'bio':'Quiet.'});s['complete']=False;self.assertEqual(audit(plan(s))['status'],'provisional')
    def test_type(self):
        s=bundle({'bio':True});t=bundle({'bio':1});self.assertEqual(audit(plan(s,t))['status'],'blocked')
    def test_empty_metadata(self):
        s=bundle({'bio':'Quiet.','empty':{},'nil':None,'list':[],'blank':''});self.assertEqual(len(inventory(s)),5);self.assertEqual(audit(plan(s))['status'],'blocked')
    def test_escaped_pointer(self):
        self.assertIn(('card','/a~1b~0c/0'),inventory(bundle({'a/b~c':[1]})))
    def test_exact_dedup(self):
        s=bundle({'bio':'Quiet.','other':'Quiet.'});t=bundle({'bio':'Quiet.'});self.assertEqual(audit(plan(s,t,[row(),row(ref(p='/other'),method='deduplicated')]))['status'],'mapped_reviewed')
    def test_false_dedup(self):
        s=bundle({'bio':'Quiet.','other':'Sailor.'});t=bundle({'bio':'Quiet.'});self.assertEqual(audit(plan(s,t,[row(),row(ref(p='/other'),method='deduplicated')]))['status'],'blocked')
    def test_rewrite_requires_review(self):
        self.assertEqual(audit(plan(t=bundle({'bio':'Reserved.'}),rows=[row(method='reformulated',reviewed=False)]))['status'],'provisional')
    def test_script_transfer(self):
        t=bundle({'bio':'const trait = "quiet";'});x=audit(plan(t=t,rows=[row(method='mechanic')]));self.assertEqual(x['status'],'provisional');self.assertFalse(x['native_verified'])
    def test_empty_destination(self):
        self.assertEqual(audit(plan(t=bundle({'bio':''}),rows=[row(method='reformulated')]))['status'],'blocked')
    def test_target_addition_reported(self):
        t=bundle({'bio':'Quiet.','new':'New canon'});x=audit(plan(t=t));self.assertEqual(x['status'],'provisional');self.assertIn('unmapped_candidate',str(x))
    def test_missing_source_resource(self):
        s=bundle({'bio':'Quiet.'});s['resources']['book']={'scope':'world/main/hero','audience':'private','cases':['normal'],'payload':{'a':'secret'}};self.assertEqual(audit(plan(s,bundle({'bio':'Quiet.'})))['status'],'blocked')
    def test_blank_reason(self):
        r=row();r['reason']=' ';self.assertRaises(ValueError,audit,plan(rows=[r]))
    def test_empty_source_rewrite(self):
        self.assertEqual(audit(plan(bundle({'bio':''}),bundle({'bio':'invented'}),[row(method='reformulated')]))['status'],'blocked')

if __name__=='__main__':unittest.main()
