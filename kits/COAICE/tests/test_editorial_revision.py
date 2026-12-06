import unittest
from editorial_revision import digest, apply_revision, repetition_candidates

class EditorialRevisionTests(unittest.TestCase):
    def setUp(self):
        self.fields={'opening':'You enter. Mara holds the key.','public':'Mara guards the dock.'}
        self.plan={'scope':'mara','baseline_sha256':digest(self.fields),'fields':self.fields,'edits':[{'field':'opening','start':0,'end':10,'before':'You enter.','after':'The door opens.','issue':'agency-1','reason':'Leave the choice to the player.'}],'guards':[{'field':'opening','quote':'Mara holds the key.'}]}
    def test_exact_correction(self):
        result=apply_revision(self.plan);self.assertEqual(result['fields']['opening'],'The door opens. Mara holds the key.');self.assertEqual(result['changed_fields'],['opening']);self.assertEqual(self.fields['opening'],'You enter. Mara holds the key.')
    def test_untouched_field(self):self.assertEqual(apply_revision(self.plan)['fields']['public'],self.fields['public'])
    def test_stale_digest(self):
        self.plan['fields']['opening']+='!';self.assertRaises(ValueError,apply_revision,self.plan)
    def test_wrong_excerpt(self):
        self.plan['edits'][0]['before']='You leave.';self.assertRaises(ValueError,apply_revision,self.plan)
    def test_out_of_bounds(self):
        self.plan['edits'][0]['end']=1000;self.assertRaises(ValueError,apply_revision,self.plan)
    def test_overlap(self):
        self.plan['edits'].append(dict(self.plan['edits'][0]));self.assertRaises(ValueError,apply_revision,self.plan)
    def test_protected_quote(self):
        self.plan['edits']=[dict(self.plan['edits'][0],start=11,end=30,before='Mara holds the key.',after='Mara has no key.')];self.assertRaises(ValueError,apply_revision,self.plan)
    def test_missing_field(self):
        self.plan['edits'][0]['field']='unknown';self.assertRaises(ValueError,apply_revision,self.plan)
    def test_noop(self):
        self.plan['edits'][0]['after']='You enter.';self.assertRaises(ValueError,apply_revision,self.plan)
    def test_multiple_offsets(self):
        self.plan['edits'].append(dict(self.plan['edits'][0],start=11,end=15,before='Mara',after='Mara, the guard,',issue='clarity-2'));self.plan['guards']=[];self.assertEqual(apply_revision(self.plan)['fields']['opening'],'The door opens. Mara, the guard, holds the key.')
    def test_empty_reason(self):
        self.plan['edits'][0]['reason']=' ';self.assertRaises(ValueError,apply_revision,self.plan)
    def test_no_auto_resolution(self):
        r=apply_revision(self.plan);self.assertFalse(r['semantic_verified']);self.assertFalse(r['native_verified']);self.assertEqual(r['issues_to_recheck'],['agency-1'])
    def test_repeat_candidate(self):
        f={'a':'Mara holds the brass key.\n\nMara holds the brass key.'};r=repetition_candidates(f);self.assertEqual(len(r),1);self.assertEqual(len(r[0]['locations']),2);self.assertEqual(r[0]['status'],'candidate')
    def test_cross_field_not_merged(self):
        f={'public':'Mara holds the brass key.','private':'Mara holds the brass key.'};self.assertEqual(repetition_candidates(f),[])
    def test_different_punctuation(self):self.assertEqual(repetition_candidates({'a':'Mara holds the brass key.\n\nMara holds the brass key!'}),[])
    def test_literal_case(self):self.assertEqual(repetition_candidates({'a':'Mara holds the brass key.\n\nMARA holds the brass key.'}),[])
    def test_repeated_code_excluded(self):self.assertEqual(repetition_candidates({'a':'```\nMara holds the brass key.\n\nMara holds the brass key.\n```'}),[])
    def test_unicode_offsets(self):
        f={'a':'Été 🐈. Mara.'};p=dict(self.plan,fields=f,baseline_sha256=digest(f),guards=[],edits=[dict(self.plan['edits'][0],field='a',start=4,end=5,before='🐈',after='🐕')]);self.assertEqual(apply_revision(p)['fields']['a'],'Été 🐕. Mara.')
    def test_guard_missing_baseline(self):
        self.plan['guards'][0]['quote']='unseen fact';self.assertRaises(ValueError,apply_revision,self.plan)
    def test_boolean_offset(self):
        self.plan['edits'][0]['start']=False;self.assertRaises(ValueError,apply_revision,self.plan)
    def test_empty_fields(self):self.assertRaises(ValueError,repetition_candidates,{})
    def test_ambiguous_repeat_explicit_offset(self):
        f={'a':'Yes. Yes.'};p=dict(self.plan,fields=f,baseline_sha256=digest(f),guards=[],edits=[dict(self.plan['edits'][0],field='a',start=5,end=9,before='Yes.',after='No.')]);self.assertEqual(apply_revision(p)['fields']['a'],'Yes. No.')
