import json,unittest,uuid
from pathlib import Path
from JAICE_CORE.audit import analyze_text
ROOT=Path(__file__).resolve().parents[2]
def native_entry(uid=0, ident='4e2c23ac-3702-4ede-9624-8a61f4ac76f7'):
 return {'uid':uid,'id':ident,'key':['castle'],'content':'Castle lore.','activationMode':'standard','placement':'default','placementPosition':'after','insertion_order':100,'enabled':True}
class JanitorIdContract(unittest.TestCase):
 def test_export_template_native_id(self):
  e=json.loads((ROOT/'templates/lorebooks/static-reference.json').read_text())[0]
  self.assertEqual(uuid.UUID(e['id']).version,4)
  self.assertFalse(e['enabled'])
  self.assertIsInstance(e['insertion_order'],int)
  self.assertEqual(e['keysRaw'],', '.join(e['key']))
 def test_distinct_id_domains(self):
  r=analyze_text('world.lorebook.json',json.dumps({'entries':{'0':native_entry()}}))
  self.assertFalse(any(f['rule']=='LOREBOOK_ALIAS_CONFLICT' for f in r['findings']))
 def test_duplicate_native_uuid(self):
  r=analyze_text('world.lorebook.json',json.dumps({'entries':{'0':native_entry(), '1':native_entry(1)}}))
  self.assertTrue(any(f['rule']=='LOREBOOK_DUPLICATE_NATIVE_ID' for f in r['findings']))
 def test_missing_native_id(self):
  e=native_entry(); del e['id']
  r=analyze_text('world.lorebook.json',json.dumps({'entries':{'0':e}}))
  self.assertTrue(any(f['rule']=='LOREBOOK_NATIVE_ID_REQUIRED' for f in r['findings']))

class JanitorDeliveryContract(unittest.TestCase):
 def test_reject_old_st_export_even_without_native_fields(self):
  e={'uid':0,'key':['atlas'],'content':'Map.'}
  r=analyze_text('Atlas - JanitorAI.json',json.dumps({'entries':{'0':e}}))
  self.assertTrue(any(f['rule']=='LOREBOOK_NATIVE_ID_REQUIRED' and f['severity']=='blocking' for f in r['findings']))
 def test_reject_missing_key_or_content_in_editor_array(self):
  for field in ('key','content'):
   e=native_entry(); del e[field]
   r=analyze_text('Atlas - JanitorAI.json',json.dumps([e]))
   self.assertTrue(any(f['rule']=='LOREBOOK_NATIVE_REQUIRED_FIELDS' and f['severity']=='blocking' for f in r['findings']))
 def test_good_export_array_rejects_envelope(self):
  e=json.loads((ROOT/'templates/lorebooks/static-reference.json').read_text())[0]
  r=analyze_text('Atlas - JanitorAI.json',json.dumps([e]))
  self.assertFalse(any(f['severity']=='blocking' for f in r['findings']),r['findings'])
  r=analyze_text('Atlas - JanitorAI.json',json.dumps({'entries':{'0':e}}))
  self.assertTrue(any(f['rule']=='LOREBOOK_NATIVE_ROOT' for f in r['findings']))
 def test_duplicate_native_uuid_blocks_export(self):
  e=native_entry(); f=native_entry(1)
  r=analyze_text('Atlas - JanitorAI.json',json.dumps({'entries':{'0':e,'1':f}}))
  self.assertTrue(any(f['rule']=='LOREBOOK_DUPLICATE_NATIVE_ID' and f['severity']=='blocking' for f in r['findings']))
 def test_publish_gate_checks_explicit_lorebook_even_without_filename_hint(self):
  from tempfile import TemporaryDirectory
  from JAICE_CORE.release import validate_release
  from JAICE_CORE.workspace import Workspace
  with TemporaryDirectory() as d:
   p=Path(d); (p/'bot.json').write_text(json.dumps({'name':'Atlas','personality':'Archivist.','scenario':'Library.','first_mes':'Hello.','content_rating':'Limited'})); (p/'book.json').write_text(json.dumps({'entries':{'0':{'uid':0,'key':['atlas'],'content':'Map.'}}}))
   r=validate_release(Workspace(d),'bot.json',[],mode='publish',avatar_review_confirmed=True,lorebooks=['book.json'])
   self.assertFalse(r['ready']);self.assertTrue(any('LOREBOOK_NATIVE_ID_REQUIRED' in x for x in r['blockers']))
 def test_native_preflight_explicit_target(self):
  from tempfile import TemporaryDirectory
  from JAICE_CORE.workspace import Workspace
  from JAICE_CORE.tools import registry
  with TemporaryDirectory() as d:
   p=Path(d); (p/'book.json').write_text(json.dumps({'entries':{'0':{'uid':0,'key':['atlas'],'content':'Map.'}}}))
   r=registry(Workspace(d)).call('lorebook_preflight',{'path':'book.json'})
   self.assertFalse(r['success']);self.assertTrue(any(f['rule']=='LOREBOOK_NATIVE_ID_REQUIRED' for f in r['findings']))

 def test_generated_templates_have_distinct_ids(self):
  from tempfile import TemporaryDirectory
  from JAICE_CORE.catalog import generate_template
  from JAICE_CORE.workspace import Workspace
  with TemporaryDirectory() as d:
   w=Workspace(d)
   generate_template(w,'lorebook.static','a.json');generate_template(w,'lorebook.static','b.json')
   a=json.loads(w.read('a.json'))[0];b=json.loads(w.read('b.json'))[0]
   self.assertNotEqual(a['id'],b['id']);self.assertEqual(uuid.UUID(a['id']).version,4)

if __name__=='__main__':unittest.main()
