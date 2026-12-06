import unittest, copy
from VFAICE_CORE.character_workflow import review_character, compare_character, editor_fields
from VFAICE_CORE.editor import SCHEMA


def plan(**fields):
    return {'schema': SCHEMA, 'kind':'character','fields':fields}

def codes(r): return {x['code'] for x in r['findings']}

class CharacterWorkflow(unittest.TestCase):
    def test_incomplete_is_not_a_native_failure(self):
        r=review_character(plan(name='A'))
        self.assertIn('review_gap',codes(r)); self.assertFalse(r['native_validated'])
        self.assertEqual(r['status'],'reviewable')
    def test_optional_intimacy_not_required(self):
        r=review_character(plan(name='A'))
        self.assertNotIn('sexuality',r['review_gaps']); self.assertNotIn('intimacy',r['review_gaps'])
    def test_openings_individually_audited(self):
        r=review_character(plan(name='A',first_messages=['*The bell rings.*','You walk into the room.']))
        self.assertEqual(len(r['openings']),2); self.assertEqual(r['openings'][0]['agency_candidates'],0)
        self.assertGreater(r['openings'][1]['agency_candidates'],0)
    def test_duplicate_opening(self):
        r=review_character(plan(name='A',first_messages=['*Bell rings.*','  *Bell  rings.* ']))
        self.assertIn('duplicate_opening',codes(r))
    def test_duplicate_long_fields(self):
        text='A long original sentence about the background and the behavior of this character. '*2
        r=review_character(plan(name='A',background=text,behavior=text))
        self.assertIn('repeated_field',codes(r))
    def test_short_fields_not_duplicates(self):
        self.assertNotIn('repeated_field',codes(review_character(plan(name='A',chat_name='A'))))
    def test_unknown_field_not_counted_as_editor(self):
        r=review_character(plan(name='A',other='secret'))
        self.assertIn('unknown_field',codes(r));self.assertNotIn('other',r['inventory'])
    def test_private_values_absent_from_review(self):
        r=review_character(plan(name='A',background='secret-value-xyz'))
        self.assertNotIn('secret-value-xyz',str(r))
    def test_invalid_kind(self):
        self.assertEqual(review_character({'schema':SCHEMA,'kind':'world','fields':{'name':'A'}})['status'],'blocked')
    def test_invalid_opening_list_safe(self):
        r=review_character(plan(name='A',first_messages='x'))
        self.assertEqual(r['status'],'blocked');self.assertEqual(r['openings'],[])
    def test_placeholder(self):
        self.assertIn('template_placeholder',codes(review_character(plan(name='[Name]'))))
    def test_compare_removed_field(self):
        r=compare_character(plan(name='A',background='old'),plan(name='A'))
        self.assertEqual(r['changes']['removed'],['background'])
    def test_compare_identity_change(self):
        r=compare_character(plan(name='A',age=20),plan(name='B',age=21))
        self.assertEqual(r['identity_changes'],['age','name'])
    def test_compare_unknown_metadata(self):
        r=compare_character(plan(name='A',future={'x':1}),plan(name='A',future={'x':2}))
        self.assertEqual(r['unknown_changes'],['future'])
    def test_compare_type_distinct(self):
        r=compare_character(plan(name='A',future=True),plan(name='A',future=1))
        self.assertEqual(r['unknown_changes'],['future'])
    def test_compare_does_not_mutate(self):
        a=plan(name='A',first_messages=['*The bell rings.*']); b=copy.deepcopy(a);compare_character(a,b);self.assertEqual(a,b)
    def test_editor_fields_copy_verbatim(self):
        r=editor_fields(plan(name='A',first_messages=['  *Bell rings.*  '],background='Line 1\nLine 2'))
        self.assertIn({'label':'Background','value':'Line 1\nLine 2'},r['fields'])
        self.assertIn({'label':'First message 1','value':'  *Bell rings.*  '},r['fields'])
        self.assertFalse(r['native_validated'])
    def test_editor_fields_unknown_explicit(self):
        r=editor_fields(plan(name='A',future={'unknown':1}))
        self.assertEqual(r['unmapped_fields'],['future'])
    def test_alternate_opening_metadata_reported_without_echoing_values(self):
        p=plan(name='A',first_messages=['*The bell rings.*',{'text':'*The harbor fog rolls in.*','setup':'Private staging.','future':{'key':'unmapped-private-value'}}])
        r=review_character(p)
        self.assertIn(('unknown_field','fields.first_messages.1.future'),{(x['code'],x['path']) for x in r['findings']})
        self.assertNotIn('unmapped-private-value',str(r))
    def test_editor_fields_retains_unmapped_values_separately(self):
        p=plan(name='A',future={'x':1},control={'initiative':'balanced','future':False},first_messages=['*The bell rings.*',{'text':'  *The harbor fog rolls in.*  ','setup':'Private staging.','future':{'id':7}}])
        before=copy.deepcopy(p);r=editor_fields(p)
        self.assertEqual(r['unmapped_fields'],['future','control.future','first_messages.1.future'])
        self.assertEqual(r['unmapped_values'],[{'path':'fields.future','value':{'x':1}},{'path':'fields.control.future','value':False},{'path':'fields.first_messages.1.future','value':{'id':7}}])
        self.assertTrue(r['manual_mapping_required'])
        self.assertIn({'label':'First message 2','value':'  *The harbor fog rolls in.*  '},r['fields'])
        self.assertIn({'label':'First message setup 2','value':'Private staging.'},r['fields'])
        self.assertEqual(p,before)
        r['unmapped_values'][-1]['value']['id']=8
        self.assertEqual(p,before)
    def test_editor_fields_known_openings_need_no_manual_mapping(self):
        r=editor_fields(plan(name='A',first_messages=[{'text':'The bell rings.','setup':'Private staging.'}]))
        self.assertFalse(r['manual_mapping_required'])
        self.assertEqual(r['unmapped_values'],[])
    def test_editor_fields_invalid_blocked(self):
        self.assertEqual(editor_fields(plan(name='A',age=True))['fields'],[])
    def test_editor_fields_placeholder_blocked(self):
        self.assertEqual(editor_fields(plan(name='[Name]'))['fields'],[])

    def test_compare_envelope_metadata(self):
        a=plan(name='A'); b=copy.deepcopy(a); b['extra']={'future':True}
        self.assertEqual(compare_character(a,b)['envelope_changes'],['extra'])
    def test_candidate_invalid(self):
        self.assertEqual(compare_character(plan(name='A'),plan(name='A',age=True))['status'],'blocked')
    def test_unknown_control_not_silently_mapped(self):
        r=editor_fields(plan(name='A',control={'future':'test','initiative':'balanced'}))
        self.assertEqual(r['unmapped_fields'],['control.future'])
        self.assertIn({'label':'Initiative','value':'balanced'},r['fields'])
    def test_cli_routes(self):
        import json, tempfile, subprocess, sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'p.json'; data=plan(name='A')
            for command,payload,key in [('review-character',data,'inventory'),('editor-fields',data,'fields'),('compare-character',{'before':data,'after':data},'changes')]:
                path.write_text(json.dumps(payload))
                run=subprocess.run([sys.executable,'vfaice.py',command,str(path)],capture_output=True,text=True)
                self.assertEqual(run.returncode,0,run.stderr); self.assertIn(key,json.loads(run.stdout))

class OpeningMatrixIntegration(unittest.TestCase):
    def test_setup_not_compared_as_greeting(self):
        a={'text':'The lantern flickers while Mara watches the silent harbor.','setup':'Private setup one'};b={'text':'The lantern flickers while Mara watches the quiet harbor.','setup':'Private setup two'};r=review_character(plan(name='A',first_messages=[a,b]))['opening_matrix'];self.assertEqual(r['opening_count'],2);self.assertEqual(r['pairs'][0]['left'],'fields.first_messages.0');self.assertNotIn('Private setup',str(r))
    def test_malformed_not_complete(self):
        r=review_character(plan(name='A',first_messages='x'))['opening_matrix'];self.assertFalse(r['complete'])
