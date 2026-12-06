import unittest, copy
from native import create
import studio as s
H='a'*64
class WorldTests(unittest.TestCase):
 def setUp(self):
  self.entries=[{'name':'Port','keys':['port'],'content':'A harbor.','enabled':True,'order':10},{'name':'Gate','keys':['gate'],'content':'A gate.','enabled':False,'order':20}]
  self.book=s.build_world({'entries':self.entries})
 def test_build(self):
  self.assertEqual(self.book['entries']['0']['key'],['port']);self.assertTrue(self.book['entries']['1']['disable'])
 def test_unknown(self):
  self.entries[0]['regex']=True
  with self.assertRaises(ValueError):s.build_world({'entries':self.entries})
 def test_no_empty(self):
  self.entries[0]['keys']=[]
  with self.assertRaises(ValueError):s.build_world({'entries':self.entries})
 def test_duplicate_keys(self):
  self.entries[0]['keys']=['port','PORT']
  with self.assertRaises(ValueError):s.build_world({'entries':self.entries})
 def test_probe_bound(self):
  r=s.probe_world({'world':self.book,'bound':True,'messages':['The port and gate.'],'match':'substring'})
  self.assertEqual(r['candidates'],['0']);self.assertFalse(r['native_verified'])
 def test_probe_unbound(self):
  self.assertEqual(s.probe_world({'world':self.book,'bound':False,'messages':['port'],'match':'substring'})['candidates'],[])
 def test_exact_vs_partial(self):
  args={'world':self.book,'bound':True,'messages':['airport'],'match':'whole-word'}
  self.assertEqual(s.probe_world(args)['candidates'],[]);args['match']='substring';self.assertEqual(s.probe_world(args)['candidates'],['0'])
 def test_advanced_unknown(self):
  self.book['entries']['0']['useProbability']=True
  self.assertEqual(s.probe_world({'world':self.book,'bound':True,'messages':['port'],'match':'substring'})['indeterminate'],['0'])
 def test_compare_observed(self):
  r=s.compare_observed({'expected':['0'],'observed':['1']});self.assertEqual(r['missing'],['0']);self.assertEqual(r['unexpected'],['1'])
 def test_observed_duplicate(self):
  with self.assertRaises(ValueError):s.compare_observed({'expected':['0','0'],'observed':[]})
class PresetTests(unittest.TestCase):
 def setUp(self):
  self.p={'name':'base','context':8192,'response':1024,'temperature':0.8,'top_p':0.9,'min_p':0.05,'top_k':40,'prompts':[{'id':'system','text':'Be consistent','enabled':True}]}
  self.q=copy.deepcopy(self.p);self.q.update(name='chat',context=4096,response=512)
  self.a={'global':self.p,'chat':self.q,'model_context':8192,'fixed_tokens':1000,'world_tokens':500,'history_tokens':3000,'overhead_tokens':100}
 def test_override(self):
  r=s.audit_preset(self.a);self.assertEqual(r['selected'],'chat');self.assertEqual(r['history_capacity'],1984);self.assertEqual(r['history_overflow'],1016)
 def test_global(self):
  self.a['chat']=None;self.assertEqual(s.audit_preset(self.a)['selected'],'base')
 def test_model_cap(self):
  self.a['model_context']=2048;self.assertEqual(s.audit_preset(self.a)['effective_context'],2048)
 def test_invalid_probability(self):
  self.q['top_p']=1.2
  with self.assertRaises(ValueError):s.audit_preset(self.a)
 def test_no_secret(self):
  self.q['api_key']='never echo'
  with self.assertRaises(ValueError):s.audit_preset(self.a)
 def test_duplicate_prompt(self):
  self.q['prompts']*=2
  with self.assertRaises(ValueError):s.audit_preset(self.a)
 def test_negative_budget(self):
  self.a['fixed_tokens']=5000;self.assertEqual(s.audit_preset(self.a)['fixed_overflow'],2016)
class MigrationTests(unittest.TestCase):
 def setUp(self):
  self.a={'existing':[{'kind':'card','name':'Ada','sha256':H}], 'incoming':[{'id':'a','kind':'card','name':'ada','sha256':'b'*64},{'id':'w','kind':'world','name':'Port','sha256':H},{'id':'p','kind':'preset','name':'Default','sha256':H}], 'decisions':{'a':{'action':'rename','name':'Ada 2'}}, 'bindings':[{'card':'a','world':'w','preset':'p'}]}
 def test_rename(self):
  r=s.plan_migration(self.a);self.assertTrue(r['ready']);self.assertEqual(r['actions'][0]['destination'],'Ada 2');self.assertEqual(r['bindings'][0]['card'],'Ada 2')
 def test_no_silent_overwrite(self):
  self.a['decisions']={};r=s.plan_migration(self.a);self.assertFalse(r['ready']);self.assertEqual(r['actions'][0]['action'],'review')
 def test_overwrite_requires_backup(self):
  self.a['decisions']['a']={'action':'overwrite','target_sha256':H,'accept_related_data_risk':True}
  with self.assertRaises(ValueError):s.plan_migration(self.a)
 def test_overwrite_reviewed(self):
  self.a['backup_sha256']='c'*64;self.a['decisions']['a']={'action':'overwrite','target_sha256':H,'accept_related_data_risk':True};self.assertTrue(s.plan_migration(self.a)['ready'])
 def test_overwrite_stale(self):
  self.a['backup_sha256']='c'*64;self.a['decisions']['a']={'action':'overwrite','target_sha256':'d'*64,'accept_related_data_risk':True}
  with self.assertRaises(ValueError):s.plan_migration(self.a)
 def test_rename_collision(self):
  self.a['decisions']['a']['name']='Ada'
  with self.assertRaises(ValueError):s.plan_migration(self.a)
 def test_skip_not_binding(self):
  self.a['decisions']['a']={'action':'skip'};self.assertFalse(s.plan_migration(self.a)['ready'])
 def test_missing_dependency(self):
  self.a['bindings'][0]['world']='unknown'
  with self.assertRaises(ValueError):s.plan_migration(self.a)
 def test_encrypted_manual(self):
  self.a['incoming'][0]['encrypted']=True;self.assertFalse(s.plan_migration(self.a)['ready'])
 def test_reconcile(self):
  p=s.plan_migration(self.a); observed=[{'kind':a['kind'],'name':a['destination'],'sha256':a['sha256']} for a in p['actions']]+self.a['existing'];r=s.reconcile({'request':self.a,'observed':observed});self.assertTrue(r['matches']);observed[0]['sha256']=H;self.assertFalse(s.reconcile({'request':self.a,'observed':observed})['matches'])
 def test_invalid_hash(self):
  self.a['incoming'][0]['sha256']='x'
  with self.assertRaises(ValueError):s.plan_migration(self.a)
 def test_no_duplicate_incoming(self):
  self.a['incoming'].append(copy.deepcopy(self.a['incoming'][0]))
  with self.assertRaises(ValueError):s.plan_migration(self.a)
class FingerprintTests(unittest.TestCase):
 def test_card_rename(self):
  card=create({'name':'Ada','description':'Archivist','first_mes':'A bell rings.'});a=s.fingerprint_asset({'kind':'card','payload':card});card['data']['name']='Ada 2';b=s.fingerprint_asset({'kind':'card','payload':card});self.assertEqual(a['sha256'],b['sha256']);self.assertNotEqual(a['name'],b['name']);card['data']['description']='Other';self.assertNotEqual(a['sha256'],s.fingerprint_asset({'kind':'card','payload':card})['sha256'])
 def test_world_rename(self):
  w=s.build_world({'entries':[{'name':'Port','keys':['port'],'content':'A harbor.','enabled':True,'order':10}]});a=s.fingerprint_asset({'kind':'world','name':'A','payload':w});b=s.fingerprint_asset({'kind':'world','name':'B','payload':w});self.assertEqual(a['sha256'],b['sha256'])
 def test_no_private_payload(self):
  a=s.fingerprint_asset({'kind':'card','payload':create({'name':'Ada','description':'Archivist','first_mes':'Hello','creator_notes':'secret note'})});self.assertNotIn('secret note',str(a))
 def test_unknown_preset(self):
  with self.assertRaises(ValueError):s.fingerprint_asset({'kind':'preset','payload':{'name':'A','api_key':'secret'}})
 def test_null_decision(self):
  a=MigrationTests();a.setUp();a.a['decisions']['a']=None
  with self.assertRaises(ValueError):s.plan_migration(a.a)
 def test_reconcile_missing_existing(self):
  a=MigrationTests();a.setUp();p=s.plan_migration(a.a);r=s.reconcile({'request':a.a,'observed':[{'kind':e['kind'],'name':e['destination'],'sha256':e['sha256']} for e in p['actions']]});self.assertEqual(r['missing'],[['card','ada']])
class AdditionalTests(unittest.TestCase):
 def test_no_empty_world(self):
  with self.assertRaises(ValueError):s.build_world({'entries':[]})
 def test_decorator_indeterminate(self):
  w=s.build_world({'entries':[{'name':'Port','keys':['port'],'content':'A harbor.','enabled':True,'order':10}]})
  w['entries']['0']['content']='@@activate\nA harbor.'
  self.assertEqual(s.probe_world({'world':w,'bound':True,'messages':['port'],'match':'substring'})['indeterminate'],['0'])
 def test_reconcile_name_case(self):
  a=MigrationTests();a.setUp();p=s.plan_migration(a.a);observed=[{'kind':e['kind'],'name':e['destination'],'sha256':e['sha256']} for e in p['actions']]+a.a['existing'];observed[0]['name']='ADA 2';self.assertFalse(s.reconcile({'request':a.a,'observed':observed})['matches'])

 def test_build_decorator_rejected(self):
  with self.assertRaises(ValueError):s.build_world({'entries':[{'name':'Port','keys':['port'],'content':'@@activate\nA harbor.','enabled':True,'order':10}]})
 def test_memo_neutral(self):
  w=s.build_world({'entries':[{'name':'Port','keys':['port'],'content':'A harbor.','enabled':True,'order':10}]});w['entries']['0']['addMemo']=True
  self.assertEqual(s.probe_world({'world':w,'bound':True,'messages':['port'],'match':'substring'})['candidates'],['0'])


class ContextConservationTests(unittest.TestCase):
 def world(self):
  w=WorldTests();w.setUp();b=w.book
  b['entries']['0']['content']='é';b['entries']['1']['content']='水'
  b['entries']['2']=dict(b['entries']['0'],uid=2,content='Unknown',key=['storm'],position=4)
  return b
 def test_world_inventory(self):
  r=s.inspect_world(self.world());v=r['context_inventory']
  self.assertEqual(v['stored'],{'entries':3,'body_chars':9,'body_utf8_bytes':12})
  self.assertEqual(v['disabled']['entries'],1);self.assertEqual(v['enabled_indeterminate']['entries'],1);self.assertEqual(v['enabled_literal']['entries'],1)
 def test_advanced_position_is_indeterminate(self):
  r=s.probe_world({'world':self.world(),'bound':True,'messages':['port storm'],'match':'substring'})
  self.assertEqual(r['candidates'],['0']);self.assertEqual(r['indeterminate'],['2'])
  self.assertEqual(r['context_volume']['candidate_bodies']['entries'],1)
  self.assertEqual(r['context_volume']['indeterminate']['entries'],1)
 def test_unbound_inventory(self):
  r=s.probe_world({'world':self.world(),'bound':False,'messages':['port storm'],'match':'substring'})
  v=r['context_volume'];self.assertEqual(v['unbound']['entries'],2);self.assertEqual(v['disabled']['entries'],1);self.assertEqual(v['candidate_bodies']['entries'],0)
 def test_normalized_matches_not_exact_duplicates(self):
  b=self.world();b['entries']['0']['content']='US';b['entries']['2']['content']='us'
  r=s.inspect_world(b);self.assertEqual(r['duplicate_content_groups'],[]);self.assertEqual(r['normalized_content_groups'],[['0','2']])
 def migration(self):
  m=MigrationTests();m.setUp();a=m.a;p=s.plan_migration(a)
  return {'request':a,'observed':[{'kind':e['kind'],'name':e['destination'],'sha256':e['sha256']} for e in p['actions']]+a['existing']}
 def test_definitions_only_not_binding_evidence(self):
  r=s.reconcile(self.migration());self.assertTrue(r['matches']);self.assertIsNone(r['bindings_match']);self.assertFalse(r['complete_reconciliation'])
 def test_observed_binding_changes(self):
  a=self.migration();a['observed_bindings']=[{'card':'Ada 2','world':None,'preset':'Default'}]
  r=s.reconcile(a);self.assertTrue(r['matches']);self.assertFalse(r['bindings_match']);self.assertFalse(r['complete_reconciliation']);self.assertEqual(r['missing_bindings'],[{'card':'Ada 2','world':'Port','preset':'Default'}])
 def test_observed_binding_equal(self):
  a=self.migration();a['observed_bindings']=[{'card':'Ada 2','world':'Port','preset':'Default'}]
  r=s.reconcile(a);self.assertTrue(r['bindings_match']);self.assertTrue(r['complete_reconciliation']);self.assertFalse(r['native_verified'])
 def test_preset_partial_budget(self):
  p=PresetTests();p.setUp();p.a['world_tokens']=0
  r=s.audit_preset(p.a);self.assertFalse(r['complete_prompt_budget']);self.assertEqual(r['zero_supplied_costs'],['world_tokens'])
 def test_existing_world_candidate_unchanged(self):
  w=WorldTests();w.setUp();self.assertEqual(s.build_world({'entries':w.entries}),w.book)
