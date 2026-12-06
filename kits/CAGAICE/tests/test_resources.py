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
