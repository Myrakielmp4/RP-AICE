import unittest
from SPAICE_CORE.native import audit,kind
from SPAICE_CORE.diagnostics import companion_diagnostics
from SPAICE_CORE.tag_inventory import COMPANION_TAGS
from test_native import companion
class Imports(unittest.TestCase):
 def test_enum_default(self):
  d=companion();d['tags']=['invalid_slug'];r=audit(d);self.assertFalse(r['structure_ok']);self.assertTrue(any(x['location']=='tags[0]' for x in r['findings']))
 def test_exact_case(self):
  d=companion();d['tags']=['Female'];self.assertFalse(audit(d)['structure_ok'])
 def test_valid_tags(self):
  d=companion();d['tags']=['female','any_pov','face_sitting'];self.assertTrue(audit(d)['structure_ok'])
 def test_long_valid_inventory_no_cap(self):
  d=companion();d['tags']=list(COMPANION_TAGS)[:35];self.assertTrue(audit(d)['structure_ok'])
 def test_high_context_boundary(self):
  self.assertNotIn('HIGH_CONTEXT',[x['rule'] for x in companion_diagnostics(companion(),core_tokens=6000)['findings']]);self.assertIn('HIGH_CONTEXT',[x['rule'] for x in companion_diagnostics(companion(),core_tokens=6001)['findings']])
 def test_low_observed(self):
  self.assertIn('LOW_CONTEXT',[x['rule'] for x in companion_diagnostics(companion(),core_tokens=2,longest_scenario_tokens=3)['findings']])
 def test_short_full_not_preview(self):
  d=companion();d['full_description']='One two three';d['short_description']='A sufficiently detailed preview of an exciting mystery';self.assertIn('SHORT_FULL_DESCRIPTION',[x['rule'] for x in companion_diagnostics(d)['findings']])
 def test_longest_not_sum(self):
  d=companion();d['starting_scenarios']=[{'message':'a'*40},{'message':'b'*80}];self.assertEqual(companion_diagnostics(d)['metrics']['longest_scenario_estimated_tokens'],20)
 def test_no_negative_counts(self):
  with self.assertRaises(ValueError):companion_diagnostics(companion(),core_tokens=-1)
 def test_incomplete_companion(self):
  d=companion();del d['starting_scenarios'];self.assertEqual(kind(d),'companion');self.assertFalse(audit(d)['structure_ok'])
 def test_lorebook_no_companion_enum_assumption(self):
  from test_native import lore
  d=lore();d['tags']=['unverified_lore_tag'];self.assertTrue(audit(d)['structure_ok'])
