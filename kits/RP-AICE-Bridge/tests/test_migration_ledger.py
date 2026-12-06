import copy
import unittest
from bridge_core.migration_ledger import audit


def fixture():
    return {
        'source': {'bot': {'name':'Iris','secret':'Gate','openings':['A','B'],'script':'state+=1'}},
        'target': {'card': {'name':'Iris','greetings':['A','B']}, 'lore': {'private':'Gate'}},
        'rows': [
            {'source':['/bot/name'],'target':['/card/name'],'mode':'exact'},
            {'source':['/bot/openings'],'target':['/card/greetings'],'mode':'exact'},
            {'source':['/bot/secret'],'target':['/lore/private'],'mode':'adapted','reason':'Private lore, verify visibility'},
            {'source':['/bot/script'],'target':[],'mode':'retained','reason':'No equivalent runtime'},
        ]}

class MigrationLedger(unittest.TestCase):
    def test_complete_but_semantics_pending(self):
        r=audit(fixture());self.assertTrue(r['coverage_complete']);self.assertFalse(r['review_complete']);self.assertFalse(r['native_verified']);self.assertEqual(r['review_rows'],[2,3])
    def test_unmapped_source(self):
        d=fixture();d['rows'].pop();r=audit(d);self.assertEqual(r['unmapped_source'],['/bot/script']);self.assertFalse(r['coverage_complete'])
    def test_unmapped_target(self):
        d=fixture();d['target']['card']['new']='new';self.assertEqual(audit(d)['unmapped_target'],['/card/new'])
    def test_exact_mismatch(self):
        d=fixture();d['target']['card']['greetings'].reverse();self.assertFalse(audit(d)['exact_checks_ok'])
    def test_bool_not_number(self):
        d={'source':{'a':True},'target':{'b':1},'rows':[{'source':['/a'],'target':['/b'],'mode':'exact'}]};self.assertFalse(audit(d)['exact_checks_ok'])
    def test_overlap_rejected(self):
        d=fixture();d['rows'].append({'source':['/bot/openings/0'],'target':[],'mode':'retained','reason':'overlap'});self.assertRaises(ValueError,audit,d)
    def test_target_overlap_rejected(self):
        d=fixture();d['rows'].append({'source':[],'target':['/card/greetings/0'],'mode':'added','reason':'overlap'});self.assertRaises(ValueError,audit,d)
    def test_bad_pointer_rejected(self):
        for p in ['/bot/openings/01','/bot/missing','/bot/~2','bot/name']:
            d=fixture();d['rows'][0]['source']=[p];self.assertRaises(ValueError,audit,d)
    def test_escaped_keys_and_empty_containers(self):
        d={'source':{'a/b':{'~':[]}},'target':{'x':[]},'rows':[{'source':['/a~1b/~0'],'target':['/x'],'mode':'exact'}]};r=audit(d);self.assertTrue(r['coverage_complete']);self.assertTrue(r['review_complete'])
    def test_split_merge(self):
        d={'source':{'a':'A','b':'B'},'target':{'x':'AB','y':'A'},'rows':[{'source':['/a','/b'],'target':['/x','/y'],'mode':'adapted','reason':'Split and merge'}]};self.assertTrue(audit(d)['coverage_complete'])
    def test_review_bound_to_revision(self):
        d=fixture();p=audit(d);d['review']={'ledger_sha256':p['ledger_sha256'],'accepted_rows':[2,3],'reference':'Creator decision 42'};r=audit(d);self.assertFalse(r['review_complete']);self.assertTrue(r['review_attestation_matched']);self.assertEqual(r['retained_only_rows'],[3]);self.assertEqual(r['conservation_status'],'blocked');self.assertFalse(r['replacement_allowed']);d['target']['lore']['private']='Changed';self.assertFalse(audit(d)['review_attestation_matched'])
    def test_review_requires_complete_rows(self):
        d=fixture();p=audit(d);d['review']={'ledger_sha256':p['ledger_sha256'],'accepted_rows':[2],'reference':'Partial'};self.assertFalse(audit(d)['review_complete'])
    def test_added_requires_reason(self):
        d=fixture();d['target']['card']['new']='new';d['rows'].append({'source':[],'target':['/card/new'],'mode':'added'});self.assertRaises(ValueError,audit,d)
    def test_no_mutation(self):
        d=fixture();original=copy.deepcopy(d);audit(d);self.assertEqual(d,original)
    def test_report_no_secret_values(self):
        self.assertNotIn('Gate',str(audit(fixture())))
    def test_unknown_fields_rejected(self):
        d=fixture();d['rows'][0]['typo']=True;self.assertRaises(ValueError,audit,d)
