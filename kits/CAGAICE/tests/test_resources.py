import unittest, copy
from agent_contract import create_card, create_book, validate_card, validate_book, world_info_to_book
from resource_review import audit_bundle, simulate_case, audit_card, launcher_plan

def book():
 return create_book({'name':'Harbor','entries':[{'id':1,'keys':['harbor'],'content':'The bell is bronze.','strategy':'normal'},{'id':2,'keys':[],'content':'Keep the tides in mind.','strategy':'constant'}]})
def card():
 return create_card({'name':'Mara','description':'Cartographer','first_mes':'A bell rings.','alternate_greetings':['The door opens.']},'v3',book())
def bundle():
 return {'schema':'cagaice.resource-set/v1','cards':{'mara':card()},'lorebooks':{'harbor':book()},'personas':{'sailor':{'name':'Sailor','description':'A visitor'}},'memories':['voyage'],'launchers':[{'id':'one','name':'Harbor','character':'mara','greeting':1,'persona':'sailor','lorebooks':[],'memories':['voyage'],'app_tools':[],'mcp_servers':[]}],'global_lorebooks':[]}
class ResourceTests(unittest.TestCase):
 def test_card_roundtrip_and_embedded_book(self): self.assertEqual(validate_card(card()),card())
 def test_v2_and_v3_native(self):
  c=create_card({'name':'Mara','first_mes':'Hello','description':'A navigator'},'v2',book());self.assertEqual(c['spec'],'chara_card_v2');self.assertEqual(validate_card(c),c)
 def test_reject_advanced_or_unknown(self):
  for key,val in [('selective',True),('extensions',{'script':'x'}),('use_regex',True)]:
   b=book();b['entries'][0][key]=val
   with self.assertRaises(ValueError):validate_book(b,'v2')
 def test_bad_keys_and_duplicate_ids(self):
  for key,value in [('keys',[' ']),('id',2),('keys',['/harbor/i'])]:
   b=book();b['entries'][0][key]=value
   with self.assertRaises(ValueError):validate_book(b,'v2')
 def test_world_info_simple(self):
  b=world_info_to_book({'entries':{'7':{'key':['port'],'content':'Fog','constant':False},'8':{'key':[],'content':'Rain','constant':True}}},'Sea');self.assertEqual([x['constant'] for x in b['entries']],[False,True]);self.assertEqual(b['entries'][0]['id'],7)
 def test_world_info_advanced_not_lost(self):
  with self.assertRaises(ValueError):world_info_to_book({'entries':{'7':{'key':['port'],'content':'Fog','probability':30}}},'Sea')
 def test_invalid_refs_and_greeting(self):
  b=bundle();b['launchers'][0].update(greeting=2,persona='absent');r=audit_bundle(b);self.assertFalse(r['ready']);self.assertEqual({i['code'] for i in r['findings']},{'GREETING_RANGE','MISSING_PERSONA'})
 def test_simulation_positive_negative_and_window(self):
  b=bundle();r=simulate_case(b,{'launcher':'one','messages':['harbor','quiet'],'window':1,'expected':['card:mara:2']});self.assertTrue(r['pass']);self.assertFalse(r['native_verified']);r=simulate_case(b,{'launcher':'one','messages':['HARBOR'],'window':1,'expected':['card:mara:1','card:mara:2']});self.assertTrue(r['pass']);r=simulate_case(b,{'launcher':'one','messages':['quiet'],'window':1,'expected':['card:mara:1']});self.assertFalse(r['pass'])
 def test_global_and_attached_dedup(self):
  b=bundle();b['global_lorebooks']=['harbor'];b['launchers'][0]['lorebooks']=['harbor'];r=simulate_case(b,{'launcher':'one','messages':['harbor'],'window':1,'expected':['card:mara:1','card:mara:2','book:harbor:1','book:harbor:2']});self.assertTrue(r['pass']);self.assertIn('DUPLICATE_INJECTION',[i['code'] for i in audit_bundle(b)['findings']])
 def test_memory_and_tools_review(self):
  b=bundle();l=copy.deepcopy(b['launchers'][0]);l['id']='two';l['app_tools']=['Lorebooks'];b['launchers'].append(l);r=audit_bundle(b);self.assertIn('SHARED_MEMORY',[i['code'] for i in r['findings']]);self.assertIn('APP_TOOL_ACCESS',[i['code'] for i in r['findings']])
 def test_agency_and_duplicate_greetings_are_review_only(self):
  c=card();c['data']['first_mes']='You decide to leave.';c['data']['alternate_greetings']=['You decide to leave.'];r=audit_card(c);self.assertTrue(r['ready']);self.assertIn('AGENCY_CANDIDATE',[i['code'] for i in r['findings']]);self.assertIn('DUPLICATE_GREETING',[i['code'] for i in r['findings']]);self.assertFalse(r['native_verified'])

 def test_launcher_plan_preserves_selected_opening_and_scope(self):
  b=bundle();r=launcher_plan(b,'one');self.assertEqual(r['greeting']['text'],'The door opens.');self.assertEqual(r['persona']['name'],'Sailor');self.assertEqual(r['memory_labels'],['voyage']);self.assertEqual(r['format'],'manual_editor_worksheet');self.assertFalse(r['native_verified'])
 def test_malformed_book_is_value_error(self):
  with self.assertRaises(ValueError):create_card({'name':'A','description':'B','first_mes':'C'},'v2',[])
 def test_duplicate_greeting_count(self):
  c=card();c['data']['alternate_greetings']=[c['data']['first_mes']];self.assertEqual(audit_card(c)['opening_count'],2)


class ContextReview(unittest.TestCase):
 def test_chat_specific_book_does_not_change_launcher(self):
  b=bundle();original=copy.deepcopy(b)
  case={'launcher':'one','messages':['harbor'],'window':1,'expected':['card:mara:1','card:mara:2','book:harbor:1','book:harbor:2'],'chat_lorebooks':['harbor']}
  r=simulate_case(b,case);self.assertTrue(r['pass']);self.assertEqual(r['context_inventory']['chat_scope'],'supplied');self.assertEqual(r['context_inventory']['book_bindings']['harbor'],['chat'])
  self.assertEqual(b,original);self.assertEqual(launcher_plan(b,'one')['launcher_books'],[])
 def test_unsupplied_chat_scope_is_unknown_not_empty(self):
  b=bundle();r=simulate_case(b,{'launcher':'one','messages':['quiet'],'window':1,'expected':['card:mara:2']})
  self.assertEqual(r['context_inventory']['chat_scope'],'unknown')
  self.assertEqual(audit_bundle(b)['context_inventory']['one']['chat_scope'],'unknown')
 def test_duplicate_book_binding_explicit_but_counted_once_locally(self):
  b=bundle();b['global_lorebooks']=['harbor','harbor'];b['launchers'][0]['lorebooks']=['harbor']
  r=audit_bundle(b);ctx=r['context_inventory']['one'];self.assertEqual(ctx['book_bindings']['harbor'],['global','global','launcher'])
  self.assertEqual(ctx['lore_volume']['stored']['entries'],4);self.assertIn('REPEATED_BOOK_BINDING',[f['code'] for f in r['findings']])
 def test_exact_and_normalized_body_diagnostics_distinct(self):
  b=bundle();b['global_lorebooks']=['harbor']
  b['lorebooks']['harbor']['entries'][0]['content']='The bell  is bronze.'
  b['lorebooks']['harbor']['entries'][1]['content']='A different fact.'
  codes=[f['code'] for f in audit_bundle(b)['findings']]
  self.assertIn('NORMALIZED_LORE_MATCH',codes);self.assertNotIn('DUPLICATE_INJECTION',codes)
 def test_invalid_greeting_or_persona_blocks_context_inventory(self):
  for patch in [{'greeting':8},{'persona':'missing'},{'memories':['missing']}]:
   b=bundle();b['launchers'][0].update(patch);r=audit_bundle(b)
   self.assertFalse(r['ready']);self.assertNotIn('one',r['context_inventory'])
 def test_selected_greeting_and_body_volumes(self):
  b=bundle();b['cards']['mara']['data']['alternate_greetings']=['É'];b['cards']['mara']['data']['character_book']['entries'][0]['content']='水';b['cards']['mara']['data']['character_book']['entries'][1]['content']='é'
  r=simulate_case(b,{'launcher':'one','messages':['quiet'],'window':1,'expected':['card:mara:2'],'chat_lorebooks':[]})
  ctx=r['context_inventory'];self.assertEqual(ctx['opening_chars'],1);self.assertEqual(ctx['opening_utf8_bytes'],2)
  self.assertEqual(ctx['lore_volume']['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
  self.assertEqual(ctx['lore_volume']['constant'],{'entries':1,'body_chars':1,'body_utf8_bytes':2})
  self.assertEqual(ctx['lore_volume']['conditional'],{'entries':1,'body_chars':1,'body_utf8_bytes':3})
  self.assertEqual(ctx['lore_volume']['active'],{'entries':1,'body_chars':1,'body_utf8_bytes':2})
  self.assertEqual(ctx['lore_volume']['inactive'],{'entries':1,'body_chars':1,'body_utf8_bytes':3})
  self.assertEqual(ctx['memory_tokens'],'unknown');self.assertEqual(ctx['native_prompt_overhead'],'unknown')
 def test_chat_book_unknown_fails_closed(self):
  with self.assertRaises(ValueError):simulate_case(bundle(),{'launcher':'one','messages':['quiet'],'window':1,'expected':['card:mara:2'],'chat_lorebooks':['missing']})
 def test_local_simulation_old_case_still_valid(self):
  self.assertTrue(simulate_case(bundle(),{'launcher':'one','messages':['quiet'],'window':1,'expected':['card:mara:2']})['pass'])
