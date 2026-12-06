import unittest
from copy import deepcopy
from native import create
from world import build_world, inspect_world, plan_card, plan_update, reconcile, audit_bundle, context_budget

def entry(title='Port',text='The port has a lighthouse.',**kw):
 return dict(title=title,text=text,hints=['port'],pinned=False,enabled=True,order=100,**kw)
def world(*entries):return {'name':'North','description':'Setting','entries':list(entries)}
def book(*entries):return build_world(world(*entries))
def imported(*entries,link=None,translation='original'):
 return {'world_id':'w1','name':'Custom name','description':'Custom description','entries':[dict(e,origin='import') for e in entries],'source_link':link,'source_sha256':'0'*64,'translation':translation}
class WorldTests(unittest.TestCase):
 def test_build(self):
  e=entry();e.update(pinned=True,enabled=False)
  b=book(e);r=inspect_world(b);self.assertEqual(r['entries'],[e]);self.assertEqual(r['pinned_enabled'],0)
 def test_empty(self):
  with self.assertRaises(ValueError):book()
 def test_duplicate_title(self):
  with self.assertRaises(ValueError):book(entry(),entry(' port '))
 def test_size(self):
  with self.assertRaises(ValueError):book(entry(text='😀'*10001))
 def test_count(self):
  with self.assertRaises(ValueError):book(*(entry(str(i)) for i in range(501)))
 def test_st_secondary_loss(self):
  b=book(entry());b['entries']['0']['keysecondary']=['guild'];b['entries']['0']['selective']=True
  r=inspect_world(b);self.assertIn('selective',str(r['review']));self.assertIn('guild',r['entries'][0]['hints'])
 def test_st_no_title(self):
  b=book(entry());b['entries']['0']['comment']='';self.assertEqual(inspect_world(b)['entries'][0]['title'],'port')
 def test_st_disabled_constant(self):
  b=book(entry());b['entries']['0'].update(constant=True,disable=True);r=inspect_world(b);self.assertTrue(r['entries'][0]['pinned']);self.assertFalse(r['entries'][0]['enabled'])
 def test_risu(self):
  r=inspect_world({'type':'risu','ver':1,'data':[{'mode':'folder','comment':'Folder'},{'mode':'normal','comment':'Port','key':'port,dock','content':'Text','alwaysActive':True,'insertorder':2,'secondkey':'ship','selective':True}]});self.assertEqual(r['entries'][0]['hints'],['port','dock','ship']);self.assertTrue(r['entries'][0]['pinned']);self.assertEqual(len(r['review']),2)
 def test_character_book(self):
  r=inspect_world({'entries':[{'name':'Port','keys':['port'],'secondary_keys':['dock'],'content':'Text','constant':True,'enabled':False,'insertion_order':5,'extensions':{}}],'extensions':{}});self.assertFalse(r['entries'][0]['enabled']);self.assertEqual(r['entries'][0]['order'],5)
 def test_skip_blank(self):
  b=book(entry(),entry('Gate'));b['entries']['1']['content']=' ';r=inspect_world(b);self.assertEqual(len(r['entries']),1);self.assertIn('empty',str(r['review']))
 def test_no_truncate(self):
  b=book(entry());b['entries']['0']['content']='a'*20001
  with self.assertRaises(ValueError):inspect_world(b)
 def test_card(self):
  c=create({'name':'Ada','description':'Cartographer','first_mes':'Hello','alternate_greetings':['Bye'],'creator_notes':'Private'})
  p=plan_card(c);self.assertEqual([x['text'] for x in p['scenarios']],['Hello','Bye']);self.assertNotIn('Private',str(p['editor_fields']));self.assertEqual(p['visibility'],'private')
 def test_card_book(self):
  c=create({'name':'Ada','description':'Cartographer','first_mes':'Hello'});c['data']['character_book']={'extensions':{},'entries':[{'keys':['a'],'content':'Text','enabled':True,'insertion_order':1,'extensions':{}}]};self.assertEqual(plan_card(c)['world']['entries'][0]['text'],'Text')
 def test_changed_file(self):
  r=plan_update({'existing':imported(entry()),'incoming':book(entry(text='New')),'translation':'original'});self.assertEqual(r['action'],'new_world');self.assertEqual(r['entries'][0]['text'],'New')
 def test_link_update(self):
  link='https://chub.ai/lorebooks/author/book';old=imported(entry(),link=link);old['entries'].append(dict(entry('Local'),origin='local'))
  r=plan_update({'existing':old,'incoming':book(entry(text='New'),entry('Gate')),'source_link':link,'translation':'original'});self.assertEqual(r['action'],'update_world');self.assertEqual(r['name'],'Custom name');self.assertEqual([e['title'] for e in r['entries']],['Port','Local','Gate']);self.assertEqual(r['entries'][0]['text'],'New')
 def test_local_collision(self):
  link='https://chub.ai/lorebooks/a/b';old=imported(link=link);old['entries']=[dict(entry(),origin='local')]
  r=plan_update({'existing':old,'incoming':book(entry(text='New')),'source_link':link,'translation':'original'});self.assertEqual(r['action'],'review_required');self.assertEqual(r['entries'][0]['text'],entry()['text'])
 def test_identical(self):
  b=book(entry());old=imported(entry());old['source_sha256']=inspect_world(b)['source_sha256'];r=plan_update({'existing':old,'incoming':b,'translation':'original'});self.assertEqual(r['action'],'open_existing')
 def test_translation_unknown(self):
  r=plan_update({'incoming':book(entry()),'translation':'fr'});self.assertEqual(r['action'],'review_required');self.assertFalse(r['translation_verified'])
 def test_reconcile(self):
  r=reconcile({'expected':[entry()], 'observed':[entry(text='Changed'),entry('Gate')]});self.assertEqual(r['changed'],['Port']);self.assertEqual(r['unexpected'],['Gate'])
 def test_bundle(self):
  r=audit_bundle({'worlds':[{'id':'north','book':book(entry())}], 'characters':[{'id':'a','world_ids':['north']},{'id':'b','world_ids':['north','missing']}]});self.assertEqual(r['shared_worlds'],{'north':['a','b']});self.assertEqual(r['missing_worlds'],[{'character':'b','world':'missing'}])
 def test_budget(self):
  r=context_budget({'capacity':1000,'fixed':200,'reserve':200,'entries':[{'id':'a','tokens':100,'status':'pinned'},{'id':'b','tokens':250,'status':'unknown'},{'id':'c','tokens':400,'status':'disabled'}]});self.assertEqual(r['history_range'],[250,500])
 def test_budget_bool(self):
  with self.assertRaises(ValueError):context_budget({'capacity':True,'fixed':0,'reserve':0,'entries':[]})
 def test_limit_update(self):
  link='https://chub.ai/lorebooks/a/b';old=imported(*(entry(str(i)) for i in range(500)),link=link)
  r=plan_update({'existing':old,'incoming':book(entry('New')),'source_link':link});self.assertEqual(r['action'],'review_required');self.assertIn('exceed 500',str(r['review']))
 def test_link_alias(self):
  old=imported(entry(),link='https://characterhub.org/lorebooks/a/b');r=plan_update({'existing':old,'incoming':book(entry(text='New')),'source_link':'lorebooks/a/b'});self.assertEqual(r['action'],'update_world')
 def test_link_untrusted(self):
  with self.assertRaises(ValueError):plan_update({'incoming':book(entry()),'source_link':'https://chub.ai.evil/lorebooks/a/b'})
 def test_v3_plan(self):
  c=create({'name':'Ada','description':'Cartographer','first_mes':'Hello'});c.update(spec='chara_card_v3',spec_version='3.0');c['data'].update(group_only_greetings=['Group welcome'],nickname='A',source=['source-id']);r=plan_card(c);self.assertEqual(len(r['scenarios']),1);self.assertEqual(r['review_only']['group_only_greetings'],['Group welcome']);self.assertEqual(r['review_only']['nickname'],'A')
 def test_v3_unknown(self):
  c=create({'name':'Ada','description':'Cartographer','first_mes':'Hello'});c.update(spec='chara_card_v3',spec_version='3.0');c['data'].update(group_only_greetings=[],alien=True)
  with self.assertRaises(ValueError):plan_card(c)
 def test_v3_assets_no_fetch(self):
  c=create({'name':'Ada','description':'Cartographer','first_mes':'Hello'});c.update(spec='chara_card_v3',spec_version='3.0');c['data'].update(group_only_greetings=[],assets=[{'type':'icon','name':'main','uri':'https://example.invalid/icon.png','ext':'png'}]);r=plan_card(c);self.assertEqual(r['review_only']['assets'],c['data']['assets']);self.assertNotIn('example.invalid',str(r['editor_fields']))
 def test_metadata_review(self):
  b=book(entry());b['token_budget']=500;b['entries']['0']['probability']=0;r=inspect_world(b);self.assertIn('token_budget',str(r['review']));self.assertIn('probability',str(r['review']))
 def test_cli_templates(self):
  import subprocess,sys,json
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]
  for cmd in ('build-world','inspect-world','plan-card','plan-update','reconcile-world','audit-bundle','context-budget'):
   with self.subTest(cmd=cmd):
    p=subprocess.run([sys.executable,str(root/'tool.py'),cmd,str(root/'templates'/f'{cmd}.request.json')],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertIsInstance(json.loads(p.stdout),dict)
 def test_update_change_register(self):
  link='https://chub.ai/lorebooks/a/b';old=imported(entry(),entry('Retired'),link=link);old['entries'].append(dict(entry('Local'),origin='local'))
  r=plan_update({'existing':old,'incoming':book(entry(text='New'),entry('Gate')),'source_link':link});self.assertEqual(r['changes']['replaced'],['Port']);self.assertEqual(r['changes']['added'],['Gate']);self.assertEqual(r['changes']['absent_from_source'],['Retired']);self.assertEqual(r['changes']['preserved_local'],['Local']);self.assertEqual(r['target_world_id'],'w1');self.assertEqual(r['action'],'review_required')
 def test_distinct_titles_review(self):
  r=inspect_world({'entries':[{'name':'Port','comment':'Harbor','keys':['port'],'content':'Text','enabled':True,'insertion_order':5,'extensions':{}}]});self.assertIn('distinct',str(r['review']))

class WorldMetadataTests(unittest.TestCase):
 def test_inspection_retains_source_name_description(self):
  b=book(entry());r=inspect_world(b);self.assertEqual(r['name'],b['name']);self.assertEqual(r['description'],b['description'])
 def test_new_world_plan_preserves_source_metadata(self):
  b=book(entry());r=plan_update({'incoming':b});self.assertEqual(r['action'],'new_world');self.assertEqual(r['name'],'North');self.assertEqual(r['description'],'Setting')
 def test_changed_file_uses_new_metadata_not_old(self):
  b=book(entry());b['name']='New world';b['description']='New setting';r=plan_update({'existing':imported(entry()),'incoming':b});self.assertEqual((r['name'],r['description']),('New world','New setting'))
 def test_missing_source_metadata_not_invented(self):
  b=book(entry());del b['name'];del b['description'];r=plan_update({'incoming':b});self.assertIsNone(r['name']);self.assertIsNone(r['description'])
 def test_malformed_source_metadata_refused(self):
  b=book(entry());b['description']={'private':'text'}
  with self.assertRaises(ValueError):inspect_world(b)


class SourceScopeReview(unittest.TestCase):
 def linked(self):
  link='https://chub.ai/lorebooks/a/b';prior=book(entry(),entry('Gate'))
  old=imported(entry(),entry('Gate'),link=link);old['source_sha256']=inspect_world(prior)['source_sha256']
  return {'existing':old,'incoming':book(entry(text='New port.'),entry('Gate')),'source_link':link,'previous_source':prior}
 def test_conflicting_local_edit_retained(self):
  q=self.linked();q['existing']['entries'][0]['text']='Locally revised port.'
  snapshot=deepcopy(q);r=plan_update(q)
  self.assertEqual(r['action'],'review_required');self.assertEqual(r['entries'][0]['text'],'Locally revised port.')
  self.assertEqual(r['replacement_review'][0]['status'],'local_edit_conflict')
  self.assertEqual(r['replacement_review'][0]['incoming']['text'],'New port.');self.assertEqual(q,snapshot)
 def test_unchanged_upstream_local_edit_not_discarded(self):
  q=self.linked();q['existing']['entries'][1]['text']='Local gate.'
  r=plan_update(q);self.assertEqual(r['entries'][1]['text'],'Local gate.')
  self.assertEqual(r['replacement_review'][1]['status'],'local_edit_preserved')
  self.assertEqual(r['action'],'review_required')
 def test_verified_baseline_clean_replacement(self):
  q=self.linked();r=plan_update(q)
  self.assertEqual(r['action'],'update_world');self.assertEqual(r['entries'][0]['text'],'New port.')
  self.assertEqual(r['replacement_review'][0]['status'],'matches_previous_source')
  self.assertTrue(r['previous_source_verified']);self.assertFalse(r['native_apply_ready'])
 def test_wrong_previous_source_rejected(self):
  q=self.linked();q['previous_source']=book(entry(text='Wrong.'))
  with self.assertRaisesRegex(ValueError,'fingerprint'):plan_update(q)
 def test_legacy_replacement_explicitly_unverified(self):
  q=self.linked();del q['previous_source'];r=plan_update(q)
  self.assertFalse(r['previous_source_verified']);self.assertTrue(r['replacement_review_required'])
  self.assertEqual(r['replacement_review'][0]['status'],'no_verified_baseline')
  self.assertEqual(r['replacement_review'][0]['existing']['text'],entry()['text'])
 def test_world_inventory_and_secondary_hint_loss(self):
  b=book(entry(text='é'),entry('Gate',text='水'));b['entries']['0']['constant']=True;b['entries']['1']['disable']=True
  b['entries']['0']['keysecondary']=['dock']
  r=inspect_world(b);v=r['context_inventory']
  self.assertEqual(v['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
  self.assertEqual(v['enabled_pinned']['entries'],1);self.assertEqual(v['disabled']['entries'],1)
  self.assertEqual(r['secondary_hint_conversions'],['Port'])
 def test_duplicate_scopes_not_based_on_first_occurrence(self):
  books=[{'id':i,'book':book(entry('Port',text='Same.'))} for i in ('a','b','c')]
  r=audit_bundle({'worlds':books,'characters':[{'id':'one','world_ids':['a']},{'id':'two','world_ids':['b','c']}]})
  g=r['duplicate_groups'][0];self.assertEqual(g['coattached_characters'],['two'])
  self.assertEqual(r['character_context']['two']['stored']['entries'],2)
  self.assertEqual(r['character_context']['one']['stored']['entries'],1)
 def test_reconcile_field_changes(self):
  a=entry();b=deepcopy(a);b.update(enabled=False,pinned=True)
  r=reconcile({'expected':[a],'observed':[b]})
  self.assertEqual(r['changed_fields'],{'Port':['enabled','pinned']})
 def test_original_world_transport_unchanged(self):
  b=book(entry());self.assertEqual(inspect_world(b)['entries'],[entry()])
