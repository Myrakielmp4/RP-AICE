import unittest, copy
from VFAICE_CORE.native import audit_native
from VFAICE_CORE.lorebook_workflow import review_lorebook

def avatar(**kw): return dict(schema='vflip_character_v1',schema_version=1,avatar={'name':'Test',**kw})
def lore(**kw): return dict(schema='vflip_lorebook_v1',schema_version=1,name='Test',entries=[dict(title='Probe',content='',contentKind='script',scriptSource='function run(context) { return {text:"",state:context.state}; }',activation='constant',keys=[],**kw)])
def world(**kw): return dict(schema='vflip_world_v1',schema_version=1,world={'name':'Test',**kw})
def chapter(**kw): return dict(id='test',title='Test',kind='ending',when={'mode':'all','conditions':[{'source':'variable','key':'counter','operator':'gte','value':1}]},then=[{'type':'variable_set','key':'counter','value':0}],**kw)
def codes(r): return {f['code'] for f in r['findings']}
class Exports(unittest.TestCase):
 def test_note_object(self): self.assertEqual(audit_native(avatar(characterNote={'text':'x','position':'depth','depth':4,'role':'system','interval':1}))['status'],'reviewable')
 def test_note_limit(self): self.assertIn('source_limit',codes(audit_native(avatar(characterNote={'text':'a'*4001}))))
 def test_note_bad(self): self.assertEqual(audit_native(avatar(characterNote={'text':7}))['status'],'blocked')
 def test_legacy_note(self): self.assertIn('legacy_note',codes(audit_native(avatar(characterNote='old'))))
 def test_script(self):
  r=review_lorebook(lore()); self.assertNotIn('empty_content',codes(r)); self.assertNotIn('unknown_entry_field',codes(r)); self.assertEqual(r['lorebook_summary']['script_entries'],1)
 def test_no_keys(self): self.assertNotIn('no_primary_keys',codes(review_lorebook(lore())))
 def test_bad_source(self):
  d=lore();d['entries'][0]['scriptSource']=12; self.assertEqual(audit_native(d)['status'],'blocked')
 def test_foreign(self):
  d=lore();d['entries'][0]['scriptSource']='context.character.scenario = "a";';self.assertIn('foreign_runtime_candidate',codes(audit_native(d)))
 def test_missing_entrypoint(self):
  d=lore();d['entries'][0]['scriptSource']='const x = 1;';self.assertIn('script_entrypoint_candidate',codes(audit_native(d)))
 def test_no_mutation(self):
  d=lore(); before=copy.deepcopy(d);review_lorebook(d); self.assertEqual(d,before)
 def test_chapter(self): self.assertEqual(audit_native(world(chapters=[chapter()]))['status'],'reviewable')
 def test_invalid_mode(self):
  c=chapter();c['when']['mode']='unknown';self.assertIn('native_group_mode',codes(audit_native(world(chapters=[c]))))
 def test_empty_named_variable(self):
  c=chapter();c['when']['conditions'][0]['key']='';self.assertIn('native_blank_key',codes(audit_native(world(chapters=[c]))))
 def test_room_value_not_key(self):
  c=chapter();c['when']['conditions']=[{'source':'room','key':'','operator':'eq','value':'library'}];self.assertNotIn('native_blank_key',codes(audit_native(world(chapters=[c],rooms=[{'name':'Library'}]))))
 def test_unknown_effect(self):
  c=chapter();c['then'][0]['type']='future';self.assertIn('native_effect_type',codes(audit_native(world(chapters=[c]))))
 def test_bad_effect_value(self):
  c=chapter();c['then'][0]['value']=True;self.assertIn('native_effect_value',codes(audit_native(world(chapters=[c]))))
 def test_group_not(self):
  c=chapter();c['when']['mode']='not';self.assertNotIn('native_group_mode',codes(audit_native(world(chapters=[c]))))
 def test_director_ref(self): self.assertIn('director_metric_ref',codes(audit_native(avatar(relationshipDirector={'metrics':[{'key':'bond','min':0,'max':100,'initial':0}],'bands':[{'id':'a','metricKey':'absent','min':0,'exitMin':0}]}))))
 def test_director_range(self): self.assertIn('director_metric_range',codes(audit_native(avatar(relationshipDirector={'metrics':[{'key':'bond','min':0,'max':100,'initial':101}]}))))
 def test_exported_room_ref_value(self):
  c=chapter();c['when']['conditions']=[{'source':'room','key':'','operator':'eq','value':'library'}];r=audit_native(world(chapters=[c],rooms=[{'name':'Library'}]));self.assertNotIn('reference_type',codes(r));self.assertNotIn('unresolved_room_ref',codes(r))
 def test_room_ref_value_unknown(self):
  c=chapter();c['when']['conditions']=[{'source':'room','key':'','operator':'eq','value':'missing'}];self.assertIn('unresolved_room_ref',codes(audit_native(world(chapters=[c],rooms=[{'name':'Library'}]))))
