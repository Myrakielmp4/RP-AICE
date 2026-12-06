import copy, json, subprocess, sys, unittest
from VFAICE_CORE.editor import audit
from VFAICE_CORE.native import audit_native, PERSONA_CAPS
from VFAICE_CORE.review_metrics import scorecard, WEIGHTS
from VFAICE_CORE.persona_workflow import review_persona, compare_persona, persona_fields

def plan(**kw):
    return {'schema':'vfaice.editor-plan/v1','kind':'persona','fields':{'name':'Example',**kw}}
def native(**kw):
    return {'schema':'vflip_persona_v1','schema_version':1,'persona':{'name':'Example',**kw}}
def codes(r):return {f['code'] for f in r['findings']}
class PersonaTests(unittest.TestCase):
    def test_internal_fields(self):
        r=audit(plan(pronouns='they/them',appearance='A',personality='B',background='C',likes='D',dislikes='E',details='F',image_url=''))
        self.assertNotIn('unknown_field',codes(r))
    def test_caps(self):
        self.assertEqual(PERSONA_CAPS,dict(name=120,appearance=6000,personality=6000,background=6000,likes=6000,dislikes=6000,details=10000))
        self.assertNotIn('source_limit',codes(audit_native(native(likes='x'*6000,details='x'*10000))))
    def test_native_cap_utf16(self):self.assertIn('source_limit',codes(audit_native(native(appearance='😀'*3001))))
    def test_editor_caps(self):self.assertIn('historical_limit',codes(audit(plan(details='x'*10001))))
    def test_pronouns_observed(self):
        for p in ('','she/her','he/him','they/them','she/they','he/they','any pronouns'):
            self.assertNotIn('persona_pronouns',codes(audit_native(native(pronouns=p))))
    def test_pronouns_unknown_not_rejected(self):
        r=review_persona(native(pronouns='ze/zir'));self.assertIn('persona_pronouns',codes(r));self.assertEqual(r['status'],'reviewable')
    def test_optional_blank(self):
        r=review_persona(plan());self.assertEqual(r['status'],'reviewable');self.assertEqual(r['findings'],[]);self.assertEqual(r['inventory']['appearance']['presence'],'missing')
    def test_native_image_null(self):self.assertEqual(review_persona(native(image_url=None))['inventory']['image_url']['presence'],'empty')
    def test_placeholder(self):self.assertEqual(review_persona(plan(name='[Name]'))['status'],'blocked')
    def test_repeated(self):self.assertIn('repeated_field',codes(review_persona(plan(appearance='A '*100,details=' a '*100))))
    def test_overlap(self):self.assertIn('preference_overlap',codes(review_persona(native(likes='Tea',dislikes=' tea '))))
    def test_alias(self):
        r=review_persona(native(anythingElse='Legacy information',details=''));self.assertIn('legacy_unmapped',codes(r));self.assertEqual(r['inventory']['details']['presence'],'empty')
    def test_description_legacy(self):
        r=review_persona(plan(description='Legacy information'));self.assertIn('legacy_unmapped',codes(r));self.assertNotIn('unknown_field',codes(r))
    def test_unknown_preserved(self):
        d=native(future={'x':[1,2]},anythingElse='test');old=copy.deepcopy(d);r=review_persona(d);self.assertEqual(d,old);self.assertIn('future',r['unmapped_fields'])
    def test_no_content_in_report(self):self.assertNotIn('SECRET_PAYLOAD_123',json.dumps(review_persona(native(details='SECRET_PAYLOAD_123'))))
    def test_compare_identity(self):
        r=compare_persona(native(pronouns='he/him'),native(pronouns='they/them'));self.assertEqual(r['identity_changes'],['pronouns']);self.assertFalse(r['semantic_equivalence_verified'])
    def test_compare_unknown(self):
        a=native(future={'a':True});b=native(future={'a':1});r=compare_persona(a,b);self.assertEqual(r['unknown_changes'],['future'])
    def test_compare_envelope(self):self.assertEqual(compare_persona(native(),{**native(),'meta':1})['envelope_changes'],['meta'])
    def test_compare_removed(self):self.assertEqual(compare_persona(plan(details='x'),plan())['changes']['removed'],['details'])
    def test_compare_invalid(self):self.assertEqual(compare_persona(native(),native(appearance=[]))['status'],'blocked')
    def test_compare_cross_shape(self):self.assertEqual(compare_persona(native(),plan())['status'],'blocked')
    def test_handoff(self):
        r=persona_fields(plan(pronouns='',details='Text',description='Legacy'));self.assertIn({'label':'Anything else','value':'Text'},r['fields']);self.assertEqual(r['unmapped_fields'],['description'])
    def test_handoff_native(self):self.assertEqual(persona_fields(native())['status'],'blocked')
    def test_assignment_plan(self):
        r=review_persona(plan(use_in_chats=False,character_refs=['character-a'],lorebook_refs=['book-a']));self.assertNotIn('unknown_field',codes(r));self.assertEqual(r['status'],'reviewable')
    def test_assignment_type(self):self.assertEqual(review_persona(plan(use_in_chats='yes'))['status'],'blocked')
    def test_persona_score(self):
        self.assertEqual(WEIGHTS['persona'],(20,30,10,20,10,10));r=scorecard('persona',{'intent':'partial'},[]);self.assertTrue(r['provisional']);self.assertEqual(r['reviewed_coverage'],30)
    def test_cli(self):
        p=subprocess.run([sys.executable,'vfaice.py','review-persona','templates/native/persona.json.example'],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr);self.assertFalse(json.loads(p.stdout)['native_validated'])
