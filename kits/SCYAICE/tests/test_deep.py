import unittest, copy
from scylla_contract import validate_world, validate_card
from deep import simulate, compare_lore, audit_world, audit_pipeline, audit_card

def row(i=0, **kw):
 return dict(uid=i,key=['port'],content='The harbor has a lighthouse.',order=10,position=0,**kw)
def book(*rows): return {'entries':{str(r['uid']):r for r in rows}}
def request(b, messages, **kw):
 return dict(world=b,steps=[{'messages':m,'rolls':{},'budget':10} for m in messages],costs={str(x):1 for x in b['entries']},scan_depth=1,recursive=False,**kw)
class DeepTests(unittest.TestCase):
 def test_valid_preserves_native(self):
  b=book(row(sticky=2,cooldown=1,delay=1,probability=50,useProbability=True)); self.assertEqual(validate_world(b),b)
 def test_reject_ambiguous_and_unknown(self):
  for extra in ({'sticky':True},{'selectiveLogic':3},{'group':'secret'},{'keysecondary':['ship']},{'probability':None},{'useProbability':False,'probability':10},{'position':2}):
   r=row();r.update(extra)
   with self.subTest(extra=extra),self.assertRaises(ValueError):validate_world(book(r))
 def test_disabled_stays_disabled(self):
  b=book(row(disable=True));self.assertEqual(simulate(request(b,[['port']]))['steps'][0]['selected'],[])
 def test_primary_secondary(self):
  b=book(row(selective=True,keysecondary=['ship']));r=simulate(request(b,[['port'],['port','port ship']]))
  self.assertEqual([x['selected'] for x in r['steps']],[[],['0']])
 def test_constant(self):
  r=row(constant=True);r['key']=[];self.assertEqual(simulate(request(book(r),[['quiet']]))['steps'][0]['selected'],['0'])
 def test_delay_sticky_cooldown(self):
  b=book(row(delay=2,sticky=2,cooldown=1));m=['port','port','quiet','quiet','port','port']
  req=request(b,[m[:i] for i in range(1,len(m)+1)]);r=simulate(req)
  self.assertEqual([x['selected'] for x in r['steps']],[[],['0'],['0'],['0'],[],['0']])
 def test_probability_requires_roll(self):
  b=book(row(probability=50,useProbability=True));req=request(b,[['port']]);
  with self.assertRaises(ValueError):simulate(req)
  req['steps'][0]['rolls']={'0':50};self.assertEqual(simulate(req)['steps'][0]['selected'],[])
  req['steps'][0]['rolls']={'0':49};self.assertEqual(simulate(req)['steps'][0]['selected'],['0'])
 def test_recursion_and_budget(self):
  r=row(1);r.update(key=['lighthouse'],order=20,content='A light guides ships.');b=book(row(),r);req=request(b,[['port']]);req['recursive']=True;req['steps'][0]['budget']=1
  x=simulate(req)['steps'][0];self.assertEqual(x['candidates'],['0','1']);self.assertEqual(x['selected'],['1'])
 def test_budget_not_refresh_timers(self):
  b=book(row(sticky=2));req=request(b,[['port'],['port','quiet']]);req['steps'][0]['budget']=0
  self.assertEqual([x['selected'] for x in simulate(req)['steps']],[[],[]])
 def test_no_hidden_history_rewrite(self):
  with self.assertRaises(ValueError):simulate(request(book(row()),[['port'],['quiet']]))
 def test_word_boundaries_and_case(self):
  b=book(row(caseSensitive=True,matchWholeWords=True));m=['Port','portal','port'];self.assertEqual([x['selected'] for x in simulate(request(b,[m[:i] for i in range(1,4)]))['steps']],[[],[],['0']])
 def test_compare_content(self):
  b=book(row());a=request(b,[['port']]);c=copy.deepcopy(a);c['world']['entries']['0']['content']='Changed.';self.assertEqual(compare_lore({'before':a,'after':c})['changed_content'],['0'])
 def test_audit_collisions(self):
  r=row(1);r['content']='The harbor has a lighthouse.';a=audit_world(book(row(),r));self.assertTrue(any(x['kind']=='shared_key' for x in a['findings']));self.assertTrue(any(x['kind']=='duplicate_content' for x in a['findings']))
 def test_pipeline_linear(self):
  p={'nodes':[{'id':'p','kind':'prepare','max_output_tokens':100},{'id':'m','kind':'main','max_output_tokens':500},{'id':'r','kind':'rewrite','max_output_tokens':500},{'id':'o','kind':'output'}],'edges':[['p','m'],['m','r'],['r','o']]};a=audit_pipeline(p);self.assertEqual(a['max_calls'],3);self.assertEqual(a['max_output_tokens'],1100)
 def test_pipeline_retry_bound(self):
  p={'nodes':[{'id':'m','kind':'main','max_output_tokens':100},{'id':'r','kind':'rewrite','max_output_tokens':200},{'id':'j','kind':'judge','max_output_tokens':50,'max_attempts':3},{'id':'o','kind':'output'}],'edges':[['m','r'],['r','j'],['j','o']]};a=audit_pipeline(p);self.assertEqual(a['max_calls'],7);self.assertEqual(a['max_output_tokens'],850)
 def test_pipeline_bad_graph(self):
  p={'nodes':[{'id':'m','kind':'main','max_output_tokens':100},{'id':'o','kind':'output'}],'edges':[['m','o'],['o','m']]};self.assertRaises(ValueError,audit_pipeline,p)
 def test_card_v3(self):
  from native import create
  c=create(dict(name='Ada',description='Archivist',first_mes='The door opens.'));c.update(spec='chara_card_v3',spec_version='3.0');c['data']['group_only_greetings']=['Welcome.'];self.assertEqual(validate_card(c),c)
  self.assertEqual(audit_card(c)['group_openings'],1)
 def test_card_opaque_rejected(self):
  from native import create
  c=create(dict(name='Ada',description='Archivist',first_mes='The door opens.'));c['data']['extensions']={'script':'do something'};self.assertRaises(ValueError,validate_card,c)
 def test_budget_and_bundle(self):
  from deep import context_budget,audit_bundle
  from native import create
  a=context_budget(dict(capacity=1000,preset=100,card=300,persona=50,lore=100,history=400,output=100,overhead=50));self.assertEqual(a['history_available'],300);self.assertEqual(a['history_overflow'],100)
  c=create(dict(name='Ada',description='The harbor has a lighthouse.',first_mes='Door opens.'));self.assertTrue(any(x['kind']=='core_lore_duplicate' for x in audit_bundle({'card':c,'world':book(row())})['findings']))
 def test_pipeline_output_ambiguity(self):
  p={'nodes':[{'id':'m','kind':'main','max_output_tokens':100},{'id':'r','kind':'rewrite','max_output_tokens':100},{'id':'o','kind':'output'}],'edges':[['m','r'],['m','o'],['r','o']]};self.assertRaises(ValueError,audit_pipeline,p)
 def test_recursion_guards(self):
  a=row(preventRecursion=True);b=row(1);b['key']=['lighthouse'];r=request(book(a,b),[['port']]);r['recursive']=True;self.assertEqual(simulate(r)['steps'][0]['selected'],['0'])
 def test_cli_build_and_failure(self):
  import tempfile,subprocess,sys,json
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as t:
   i=Path(t)/'in.json';o=Path(t)/'out.json';i.write_text(json.dumps(book(row())))
   c=[sys.executable,str(root/'tool.py'),'build-world',str(i),'--output',str(o)]
   self.assertEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text()),book(row()));self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0)
   i.write_text(json.dumps({'simulation':request(book(row()),[['port']]),'expected_selected':[[]]}));r=subprocess.run([sys.executable,str(root/'tool.py'),'test-lore',str(i)],capture_output=True,text=True);self.assertEqual(r.returncode,2)
 def test_shared_card_privacy_and_v3_compare(self):
  from deep import audit_bundle,compare_card
  from scylla_contract import create_card
  c=create_card(dict(name='Ada',description='Private marker secret.',first_mes='Door opens.',group_only_greetings=['Welcome.']));a=audit_bundle({'card':c,'world':book(row()),'private_markers':['secret']});self.assertTrue(any(f.get('field')=='description' and f['kind']=='private_marker_in_shareable_field' for f in a['findings']))
  d=copy.deepcopy(c);d['data']['group_only_greetings']=['Come in.'];self.assertEqual(compare_card({'before':c,'after':d})['changed_fields'],['group_only_greetings'])


class EmbeddedCardReviewTests(unittest.TestCase):
 def source(self):
  return {'fields':{'name':'Neris','description':'Lookout.','first_mes':'Amber again.'},'character_book':{'name':'Harbor','extensions':{},'scan_depth':2,'token_budget':400,'recursive_scanning':False,'entries':[{'id':7,'keys':['amber'],'content':'é','enabled':True,'insertion_order':12,'position':'after_char','extensions':{}},{'id':8,'keys':['gate'],'content':'水','enabled':False,'insertion_order':20,'position':'before_char','extensions':{}}]}}
 def test_embedded_candidate_preserves_all_fields(self):
  from deep import build_embedded_card,validate_editor_card
  s=self.source();before=copy.deepcopy(s);c=build_embedded_card(s)
  self.assertEqual(c['spec'],'chara_card_v2');self.assertEqual(c['data']['character_book'],s['character_book']);self.assertEqual(validate_editor_card(c),c);self.assertEqual(s,before)
 def test_unsupported_book_controls_rejected(self):
  from deep import build_embedded_card
  for k,v in [('position',3),('extensions',{'sticky':2}),('enabled',1),('use_regex',True)]:
   s=self.source();s['character_book']['entries'][0][k]=v
   with self.assertRaises(ValueError):build_embedded_card(s)
 def test_card_inventory_and_wrapping_system_prompt(self):
  from deep import build_embedded_card
  s=self.source();s['fields']['system_prompt']='{{original}} Respect agency.'
  r=audit_card(build_embedded_card(s));self.assertEqual(r['system_prompt_mode'],'wraps_original')
  self.assertEqual(r['embedded_book']['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
  self.assertEqual(r['embedded_book']['disabled']['entries'],1);self.assertFalse(r['native_verified'])
 def test_embedded_and_independent_lore_not_same_scope(self):
  from deep import build_embedded_card,audit_bundle
  s=self.source();c=build_embedded_card(s);w=row();w['content']='é'
  r=audit_bundle({'card':c,'world':book(w)})
  self.assertTrue(any(f['kind']=='cross_resource_body_match' for f in r['findings']))
  self.assertFalse(r['native_verified']);self.assertIsNotNone(r['world'])
 def test_embedded_only_bundle_and_private_markers(self):
  from deep import build_embedded_card,audit_bundle
  s=self.source();s['character_book']['entries'][0]['keys']=['secret'];c=build_embedded_card(s)
  r=audit_bundle({'card':c,'private_markers':['secret']})
  self.assertIsNone(r['world']);self.assertTrue(any(f['kind']=='private_marker_in_embedded_lore' for f in r['findings']))
 def test_world_exact_and_normalized_groups(self):
  a,b,c=row(),row(1),row(2);a['content']='US';b['content']='us';c['content']='US'
  fs=audit_world(book(a,b,c))['findings']
  self.assertEqual([f['entries'] for f in fs if f['kind']=='duplicate_content'],[['0','2']]);self.assertEqual([f['entries'] for f in fs if f['kind']=='normalized_content_match'],[['0','1','2']])
 def test_candidate_budget_and_source_inventory(self):
  a,b,c=row(),row(1),row(2,disable=True);a['content']='é';b['content']='水';c['content']='x'
  q=request(book(a,b,c),[['port']]);q['steps'][0]['budget']=1
  r=simulate(q);self.assertEqual(r['context_inventory']['stored'],{'entries':3,'body_chars':3,'body_utf8_bytes':6})
  self.assertEqual(r['steps'][0]['context_volume']['selected']['entries'],1);self.assertEqual(r['steps'][0]['context_volume']['excluded_budget']['entries'],1);self.assertEqual(r['steps'][0]['context_volume']['disabled']['entries'],1)
 def test_compare_embedded_changes(self):
  from deep import build_embedded_card,compare_card
  a=build_embedded_card(self.source());b=copy.deepcopy(a);b['data']['character_book']['entries'][0]['content']='Updated'
  self.assertEqual(compare_card({'before':a,'after':b})['changed_fields'],['character_book'])
 def test_legacy_world_contract_stays_unchanged(self):
  w=book(row(sticky=2));self.assertEqual(validate_world(w),w)
