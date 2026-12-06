import unittest
from copy import deepcopy
from SPAICE_CORE.builder import build
from SPAICE_CORE.editor_plan import audit_editor_plan, preview_gates
from SPAICE_CORE.publication import render_publication
from SPAICE_CORE.ure import make_ure

class Publication(unittest.TestCase):
 def test_collection_manual_fields(self):
  r=render_publication({'kind':'collection','name':'Harbor','description':'Welcome.','companions':[{'name':'Mira','description':'A sailor.'}],'lorebook_display':'companion_lorebooks'})
  self.assertEqual(r['delivery'],'manual_editor'); self.assertIsNone(r['native_payload']); self.assertIn('**Mira**',r['fields']['description']); self.assertIn('Welcome.',r['fields']['description'])
 def test_post_preserves_markdown(self):
  r=render_publication({'kind':'post','title':'Notes','body':'## Updates\n\n- First item\n\n**Important**'})
  self.assertEqual(r['fields']['body'],'## Updates\n\n- First item\n\n**Important**')
 def test_prompt_body_separate(self):
  r=render_publication({'kind':'prompt','title':'Pacing','description':'Public summary','prompt':'Preserve {{user}} agency.\nDo not skip choices.'})
  self.assertNotIn('Public summary',r['fields']['prompt']); self.assertEqual(r['fields']['prompt'],'Preserve {{user}} agency.\nDo not skip choices.')
 def test_no_unsupported_link(self):
  with self.assertRaises(ValueError):render_publication({'kind':'collection','name':'A','description':'B','companions':[{'name':'X','url':'javascript:alert(1)'}]})
 def test_required_fields(self):
  for r in ({'kind':'post','title':'A','body':' '},{'kind':'prompt','title':'A'},{'kind':'unknown'}):
   with self.assertRaises(ValueError):render_publication(r)
 def test_no_fake_import(self):
  for k in ('collection','post','prompt'):
   with self.assertRaises(ValueError):build({'reviewed':True,'metadata':{},'draft':{'name':'X','kind':k}})

class URE(unittest.TestCase):
 def test_default_drafts(self):
  r=make_ure({}); self.assertFalse(r['native_verified']);self.assertFalse(r['playbook_request']['reviewed']);self.assertFalse(r['lorebook_request']['reviewed'])
  self.assertEqual(r['playbook_request']['draft']['lorebook_ids'],[])
 def test_build_candidates(self):
  r=make_ure({'reviewed':True});
  for key in ('playbook_request','lorebook_request'):
   b=build(r[key]);self.assertTrue(b['ready'],b['errors']);self.assertEqual(b['payload']['id'],b['payload']['image_id'])
 def test_editor_budget_and_gates(self):
  p=make_ure({})['editor_plan'];a=audit_editor_plan(p);self.assertTrue(a['ready'],a);self.assertEqual(a['metrics']['scripts'],1);self.assertEqual(a['metrics']['llm_rules'],0)
  ambient=preview_gates(p,{})['availability'];quiet=preview_gates(p,{'event_mode':'quiet'})['availability'];event=preview_gates(p,{'event_mode':'event'})['availability'];self.assertTrue(ambient['ure/core']);self.assertTrue(quiet['ure/core']);self.assertFalse(quiet['ure/events']);self.assertTrue(event['ure/events'])
 def test_binding_exact_content(self):
  r=make_ure({'reviewed':True});b=build(r['lorebook_request'])['payload'];out=make_ure({'reviewed':True,'attached_lorebook':b});p=out['playbook_request']['draft'];self.assertEqual(p['lorebook_ids'],[b['id']]);self.assertTrue(build(out['playbook_request'])['ready']);self.assertEqual(len(p['lorebooks'][0]['chapters']),len(b['content']))
  b['content'][0]['text']='Different';self.assertRaises(ValueError,make_ure,{'attached_lorebook':b})
 def test_no_mutation(self):
  r=make_ure({'reviewed':True});b=build(r['lorebook_request'])['payload'];old=deepcopy(b);make_ure({'attached_lorebook':b});self.assertEqual(old,b)
 def test_scripts_same_in_design_and_native(self):
  r=make_ure({});self.assertEqual(r['editor_plan']['rules']['before'][0]['code'],r['playbook_request']['draft']['definition']['rules']['phase_1'][0]['actions'][0]['code'])
