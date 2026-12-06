import unittest
from test_information_retention import bundle,ref,row,plan
from information_retention import audit
from editorial_revision import apply_revision,digest

class RegressionRetention(unittest.TestCase):
    def test_self_attested_rewrite_not_verified(self):
        x=audit(plan(t=bundle({'bio':'Loud.'}),rows=[row(method='reformulated')]))
        self.assertEqual(x['status'],'provisional')
        self.assertFalse(x['replacement_allowed'])
    def test_type_change_not_reformulation(self):
        x=audit(plan(bundle({'bio':42}),bundle({'bio':1}),[row(method='reformulated')]))
        self.assertEqual(x['status'],'blocked')
    def test_distributed_fragments_not_jointly_available(self):
        s=bundle({'bio':'Quiet sailor.'});t=bundle({'bio':'Quiet.'},cases=('normal',));t['resources']['lore']={'scope':'world/main/hero','audience':'private','cases':['recall'],'payload':{'entry':'Sailor.'}}
        x=audit(plan(s,t,[row(targets=[ref(),ref('lore','/entry')],method='reformulated')]))
        self.assertEqual(x['status'],'blocked')
    def test_array_to_object_not_exact_structure(self):
        x=audit(plan(bundle({'bio':['A']}),bundle({'bio':{'0':'A'}}),[row(ref(p='/bio/0'),[ref(p='/bio/0')])]))
        self.assertEqual(x['status'],'provisional')
    def test_array_order_not_exact_structure(self):
        x=audit(plan(bundle({'bio':['A','B']}),bundle({'bio':['B','A']}),[row(ref(p='/bio/0'),[ref(p='/bio/1')]),row(ref(p='/bio/1'),[ref(p='/bio/0')])]))
        self.assertEqual(x['status'],'provisional')
    def test_exact_mapping_not_publication(self):
        self.assertFalse(audit(plan())['replacement_allowed'])
    def test_raw_deletion_flagged(self):
        fields={'bio':'Quiet. Sailor.'};p={'scope':'hero','baseline_sha256':digest(fields),'fields':fields,'edits':[{'field':'bio','start':7,'end':14,'before':'Sailor.','after':'','issue':'shorten','reason':'shorter'}],'guards':[]}
        r=apply_revision(p);self.assertEqual(r['conservation_status'],'blocked');self.assertFalse(r['replacement_allowed'])
    def test_rewrite_requires_reconciliation(self):
        fields={'bio':'Quiet.'};p={'scope':'hero','baseline_sha256':digest(fields),'fields':fields,'edits':[{'field':'bio','start':0,'end':6,'before':'Quiet.','after':'Loud.','issue':'shorten','reason':'shorter'}],'guards':[]}
        r=apply_revision(p);self.assertEqual(r['conservation_status'],'provisional');self.assertFalse(r['replacement_allowed'])
