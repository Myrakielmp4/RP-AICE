"""Synthetic regression for the creator's native v1 Persona export shape.
No original names, prose, image or account identifiers are bundled.
"""
import copy
import json
from pathlib import Path
import unittest
from VFAICE_CORE.native import audit_native
from VFAICE_CORE.persona_fields import PERSONA_LABELS
from VFAICE_CORE.persona_workflow import review_persona
from VFAICE_CORE.revision import fingerprint, prepare_revision, verify_revision


def sample():
    return {'schema':'vflip_persona_v1','schema_version':1,'persona':{
        'name':'Example player','pronouns':'he/him','appearance':'A fictional traveler.\nA blue coat.',
        'personality':'Curious and thoughtful.', 'background':'Studies maps.',
        'likes':'Tea and maps.', 'dislikes':'Loud bells.', 'details':'Speaks two languages.',
        'image_url':'https://example.invalid/portrait.webp'}}


class NativePersonaExportTests(unittest.TestCase):
    def test_exact_observed_shape(self):
        d=sample(); self.assertEqual(set(d['persona']),set(PERSONA_LABELS))
        self.assertEqual(audit_native(d)['findings'],[])
        r=review_persona(d);self.assertEqual(r['findings'],[]);self.assertFalse(r['native_validated'])
        self.assertTrue(all(v['presence']=='populated' for v in r['inventory'].values()))
    def test_template_matches_observed_keys(self):
        p=Path(__file__).resolve().parents[1]/'templates/native/persona.json.example'
        self.assertEqual(set(json.loads(p.read_text())['persona']),set(sample()['persona']))
    def test_null_descriptive_fields_are_not_text(self):
        for k in ('appearance','personality','background','likes','dislikes','details'):
            with self.subTest(field=k):
                d=sample();d['persona'][k]=None
                self.assertEqual(audit_native(d)['status'],'blocked')
    def test_empty_descriptive_fields_remain_valid(self):
        d=sample()
        for k in ('appearance','personality','background','likes','dislikes','details'):d['persona'][k]=''
        self.assertEqual(audit_native(d)['findings'],[])
    def test_revision_preserves_portrait_and_identity(self):
        d=sample();old=copy.deepcopy(d)
        plan={'schema':'vfaice.native-revision/v1','source_sha256':fingerprint(d),'edits':[{'path':['persona','details'],'value':'A revised detail.'}]}
        r,c=prepare_revision(d,plan);self.assertEqual(r['status'],'reviewable')
        self.assertTrue(verify_revision(d,plan,c)['matches_plan']);self.assertEqual(d,old)
        self.assertEqual({k:v for k,v in c['persona'].items() if k!='details'},{k:v for k,v in d['persona'].items() if k!='details'})
