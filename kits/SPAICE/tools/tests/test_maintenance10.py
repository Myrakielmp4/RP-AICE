import unittest
from copy import deepcopy
from SPAICE_CORE.maintenance import audit_set, repair_backup, digest, semantic_request, validate_semantic
from SPAICE_CORE.review_metrics import scorecard
A='11111111-1111-4111-8111-111111111111'; B='22222222-2222-4222-8222-222222222222'; C='33333333-3333-4333-8333-333333333333'
def book():return {'id':A,'name':'World','short_description':'World reference','access_level':'private','image_id':A,'nsfw':False,'very_nsfw':False,'tags':[],'content':[{'id':B,'title':'City','text':'A city.\nA street.'}],'extension':{'preserve':True}}
def companion():return {'id':C,'temperature_offset_percentage':0,'name':'Mira','display_name':'Mira','short_description':'A sailor','full_description':'A sailor in a port city.','card':'A sailor.\nNever speak for the player.','access_level':'private','tags':[],'sus':False,'very_sus':False,'image':{'id':C},'starting_scenarios':[{'title':'Arrival','message':'The bell rings.'}]}
def playbook():return {'name':'P','description':'Test engine','definition':{'variables':[],'rules':{'phase_1':[],'phase_2':[]},'starting_context':{'lorebooks':[{'lorebook_id':A,'default_enabled':True,'chapters':[{'chapter_id':B}]}]},'starting_scenarios':[]},'lorebook_ids':[A],'lorebooks':[{'id':A,'name':'World','access_level':'private','chapters':[{'id':B,'title':'City'}]}]}
class SetAudit(unittest.TestCase):
 def test_resolves_local_book(self):
  r=audit_set({'resources':{'world':book(),'engine':playbook()}}); self.assertTrue(r['structure_ok']);self.assertEqual(r['metrics']['resolved_books'],1);self.assertFalse(r['native_verified'])
 def test_missing_book_unknown_not_fail(self):
  r=audit_set({'resources':{'engine':playbook()}});self.assertTrue(r['structure_ok']);self.assertIn('BOOK_NOT_SUPPLIED',[f['rule'] for f in r['findings']])
 def test_closed_missing_book_blocks(self):
  r=audit_set({'closed_set':True,'resources':{'engine':playbook()}});self.assertFalse(r['structure_ok'])
 def test_stale_chapter(self):
  b=book();b['content'][0]['id']=C;r=audit_set({'resources':{'world':b,'engine':playbook()}});self.assertFalse(r['structure_ok']);self.assertIn('STALE_CHAPTER',[f['rule'] for f in r['findings']])
 def test_duplicate_identity_case_insensitive(self):
  b=book();b['id']='abcdefab-1111-4111-8111-111111111111';c=deepcopy(b);c['id']=b['id'].upper();r=audit_set({'resources':{'one':b,'two':c}});self.assertFalse(r['structure_ok'])
 def test_identical_backup_not_silently_removed(self):
  b=book();r=audit_set({'resources':{'one':b,'two':b}});self.assertIn('DUPLICATE_OBJECT_ID',[f['rule'] for f in r['findings']]);self.assertEqual(r['metrics']['resources'],2)
 def test_mixed_bad_resource_isolated(self):
  r=audit_set({'resources':{'good':book(),'bad':{'name':'x'},'manual':{'kind':'post','title':'T','body':'B'}}});self.assertFalse(r['structure_ok']);self.assertTrue(r['resources']['good']['structure_ok']);self.assertTrue(r['resources']['manual']['structure_ok'])
 def test_lore_lint(self):
  b=book();b['content'][0]['text']='# Heading\n\nBody';r=audit_set({'resources':{'world':b}});self.assertIn('ORPHAN_HEADER',[f['rule'] for f in r['findings']])
class Repair(unittest.TestCase):
 def request(self,b,edits):return {'source':b,'source_sha256':digest(b),'reviewed':True,'edits':edits}
 def test_explicit_change_preserves_unknown_and_ids(self):
  b=book();b['very_nsfw']=None;old=deepcopy(b);r=repair_backup(self.request(b,[{'path':['very_nsfw'],'old':None,'new':False}]))
  self.assertTrue(r['ready']);self.assertEqual(r['payload']['extension'],b['extension']);self.assertEqual(r['payload']['id'],A);self.assertEqual(b,old)
 def test_stale_hash_blocks(self):
  b=book();q=self.request(b,[{'path':['name'],'old':'World','new':'New'}]);b['name']='Other';self.assertFalse(repair_backup(q)['ready'])
 def test_identity_and_visibility_protected(self):
  for path,old,new in [(['id'],A,C),(['image_id'],A,C),(['access_level'],'private','public'),(['content',0,'id'],B,C)]:
   self.assertFalse(repair_backup(self.request(book(),[{'path':path,'old':old,'new':new}]))['ready'])
 def test_wrong_old_and_type(self):
  b=book();self.assertFalse(repair_backup(self.request(b,[{'path':['nsfw'],'old':0,'new':True}]))['ready'])
 def test_explicit_missing_flag(self):
  b=book();del b['very_nsfw'];r=repair_backup(self.request(b,[{'path':['very_nsfw'],'missing':True,'new':False}]));self.assertTrue(r['ready'])
 def test_no_partial_payload(self):
  b=book();r=repair_backup(self.request(b,[{'path':['name'],'old':'World','new':'New'},{'path':['content',0,'id'],'old':B,'new':C}]));self.assertIsNone(r['payload']);self.assertEqual(b['name'],'World')
 def test_unreviewed_blocks(self):
  q=self.request(book(),[]);q['reviewed']=False;self.assertFalse(repair_backup(q)['ready'])
 def test_remaining_structural_errors_block(self):
  b=book();b['nsfw']=None;r=repair_backup(self.request(b,[{'path':['name'],'old':'World','new':'New'}]));self.assertFalse(r['ready']);self.assertIsNone(r['payload'])
class Semantic(unittest.TestCase):
 def finding(self):return {'id':'agency.1','field':'card','line':2,'excerpt':'Never speak for the player.','dimension':'function','severity':'minor','confidence':0.6,'explanation':'Check wording in context.','suggested_fix':'Review wording.'}
 def test_exact_evidence(self):
  b=companion();q=semantic_request(b);r=validate_semantic({'source':b,'report':{'source_sha256':q['source_sha256'],'findings':[self.finding()]}});self.assertTrue(r['structure_ok']);self.assertEqual(len(r['accepted']),1);self.assertFalse(r['semantic_truth_verified'])
 def test_stale_report(self):
  b=companion();h=digest(b);b['card']+='\nChange';r=validate_semantic({'source':b,'report':{'source_sha256':h,'findings':[self.finding()]}});self.assertFalse(r['structure_ok']);self.assertEqual(r['accepted'],[])
 def test_wrong_excerpt_or_line(self):
  for field,value in [('line',1),('excerpt','invented'),('confidence',1),('field','id')]:
   f=self.finding();f[field]=value;b=companion();r=validate_semantic({'source':b,'report':{'source_sha256':digest(b),'findings':[f]}});self.assertFalse(r['structure_ok'])
 def test_duplicate_findings(self):
  b=companion();f=self.finding();r=validate_semantic({'source':b,'report':{'source_sha256':digest(b),'findings':[f,f]}});self.assertFalse(r['structure_ok'])
 def test_lore_nested_source(self):
  q=semantic_request(book());self.assertEqual(q['fields']['content[0].text'],'A city.\nA street.')
 def test_prompt_public_separate(self):
  q=semantic_request({'kind':'prompt','title':'P','description':'Public','prompt':'Private instructions'});self.assertEqual(q['fields']['prompt'],'Private instructions')
 def test_post_prompt_scoring(self):
  for k in ('post','prompt'):
   r=scorecard(k,{'presentation':'partial'},[]);self.assertTrue(r['provisional']);self.assertEqual(r['strict_score'],100)

class Batch(unittest.TestCase):
 def test_batch_isolates_invalid_json_and_missing(self):
  import tempfile,json
  from pathlib import Path
  from SPAICE_CORE.maintenance import audit_batch
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'good.json').write_text(json.dumps(book()));(p/'bad.json').write_text('{"x":1,"x":2}')
   r=audit_batch(p,{'files':['good.json','bad.json','absent.json']});self.assertFalse(r['structure_ok']);self.assertTrue(r['resources']['good.json']['structure_ok']);self.assertEqual(len(r['read_errors']),2)
 def test_batch_traversal_and_symlink(self):
  import tempfile,json
  from pathlib import Path
  from SPAICE_CORE.maintenance import audit_batch
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'root').mkdir();(p/'outside.json').write_text(json.dumps(book()));(p/'root'/'link.json').symlink_to(p/'outside.json')
   r=audit_batch(p/'root',{'files':['../outside.json','link.json',str(p/'outside.json')]});self.assertFalse(r['structure_ok']);self.assertEqual(len(r['read_errors']),3);self.assertEqual(r['resources'],{})
 def test_batch_duplicate_names_rejected(self):
  from SPAICE_CORE.maintenance import audit_batch
  from pathlib import Path
  with self.assertRaises(ValueError):audit_batch(Path('.'),{'files':['one.json','one.json']})
 def test_batch_unchanged_bytes(self):
  import tempfile,json
  from pathlib import Path
  from SPAICE_CORE.maintenance import audit_batch
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);f=p/'good.json';f.write_text(json.dumps(book(),indent=2));before=f.read_bytes();r=audit_batch(p,{'files':['good.json']});self.assertTrue(r['structure_ok']);self.assertEqual(before,f.read_bytes());self.assertEqual(len(r['file_sha256']['good.json']),64)
