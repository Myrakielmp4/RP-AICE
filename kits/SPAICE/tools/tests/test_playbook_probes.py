import unittest, copy
from uuid import UUID
from SPAICE_CORE.native import audit
from SPAICE_CORE.builder import build
from SPAICE_CORE.playbook_probes import make_probes

class ProbeTests(unittest.TestCase):
 def test_catalog(self):
  r=make_probes({}); self.assertFalse(r['native_verified']);self.assertTrue(r['probes']);self.assertEqual(len({p['id'] for p in r['probes']}),len(r['probes']))
 def test_default_separation(self):
  r=make_probes({}); p=next(p for p in r['probes'] if p['id']=='generated_message'); self.assertEqual(p['evidence'],'inferred'); self.assertFalse(build({'draft':p['payload'],'metadata':{},'reviewed':True})['ready'])
 def test_no_gate_without_real_references(self):
  r=make_probes({});self.assertTrue(all(p['payload'] is None for p in r['probes'] if p['id'].startswith('gate_')))
 def test_gate_reference_coherence(self):
  ref={'id':'00000000-0000-4000-8000-000000000001','name':'Test','access_level':'private','chapters':[{'id':'00000000-0000-4000-8000-000000000002','title':'Test chapter'}]};before=copy.deepcopy(ref)
  r=make_probes({'lorebook':ref});p=next(p for p in r['probes'] if p['id']=='gate_enable_if');d=p['payload'];self.assertEqual(d['lorebook_ids'],[ref['id']]);self.assertEqual(d['definition']['starting_context']['lorebooks'][0]['chapters'][0]['chapter_id'],ref['chapters'][0]['id']);self.assertEqual(ref,before);self.assertFalse(build({'draft':d,'metadata':{},'reviewed':True})['ready'])
 def test_uuid(self):
  p=[p['payload'] for p in make_probes({})['probes'] if p['payload'] is not None]; self.assertEqual(len({d['id'] for d in p}),len(p));self.assertTrue(all(d['id']==d['image_id'] and UUID(d['id']).version==4 for d in p))
 def test_invalid_reference(self):
  with self.assertRaises(ValueError):make_probes({'lorebook':{'id':'bogus'}})
 def test_control_passes(self):
  p=next(p for p in make_probes({})['probes'] if p['id']=='control');self.assertTrue(build({'draft':p['payload'],'metadata':{},'reviewed':True})['ready'])
 def test_nonempty_prompt_not_silently_accepted(self):
  p=next(p for p in make_probes({})['probes'] if p['id']=='prompt_template');self.assertFalse(build({'draft':p['payload'],'metadata':{},'reviewed':True})['ready'])
 def test_all_speculative_rejected_by_normal_builder(self):
  for p in make_probes({})['probes']:
   if p['evidence']=='inferred' and p['payload'] is not None:
    self.assertFalse(build({'draft':p['payload'],'metadata':{},'reviewed':True})['ready'],p['id'])
 def test_explicit_uuid_control(self):
  u='00000000-0000-4000-8000-000000000003';p=next(p for p in make_probes({'object_ids':{'control':u}})['probes'] if p['id']=='control');self.assertEqual(p['payload']['id'],u);self.assertEqual(p['payload']['image_id'],u)
 def test_no_uuid_reuse(self):
  u='00000000-0000-4000-8000-000000000003'
  with self.assertRaises(ValueError):make_probes({'object_ids':{'control':u,'text_set':u}})
 def test_disable_gate_also_rejected(self):
  ref={'id':'00000000-0000-4000-8000-000000000001','name':'Test','access_level':'private','chapters':[{'id':'00000000-0000-4000-8000-000000000002','title':'Test chapter'}]}
  for p in make_probes({'lorebook':ref})['probes']:
   if p['id'].startswith('gate_'):
    self.assertIn('GATING_UNOBSERVED',{f['rule'] for f in p['local_findings']});self.assertFalse(build({'draft':p['payload'],'metadata':{},'reviewed':True})['ready'])
 def test_unknown_book_field_warns(self):
  from test_playbook_native import sample
  d=sample();d['definition']['starting_context']['lorebooks'][0]['enable_if']={'type':'always'};self.assertIn('GATING_UNOBSERVED',{f['rule'] for f in audit(d)['findings']})
