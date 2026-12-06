import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from native import create
from agnai_contract import validate_memory,create_character_book,validate_card_book
from agnai_deep import simulate_memory,audit_memory,compare_memory,simulate_events,audit_scenario,plan_editor,context_budget,test_memory_cases,audit_character,test_event_cases,build_card_request
ROOT=Path(__file__).resolve().parents[1]
def entry(name,key,priority=0,weight=0,enabled=True):
 return dict(name=name,entry=name+' facts.',keywords=[key],priority=priority,weight=weight,enabled=enabled)
def book(*entries):return dict(kind='memory',name='World',description='',entries=list(entries))
def request(*entries):return dict(books=[dict(id='world',owner=None,book=book(*entries))],participants=['Ada','Bryn'],speaker='Ada',user='Player',history=['archive','the port'],depth=2,budget=100,costs={f'world:{i}':10 for i in range(len(entries))})
def scenario():return dict(prompt='The gate is closed.',override=True,user_instructions='Choose freely.',events=[dict(id='start',trigger='greeting',type='world',prompt='A bell rings.',required=[],assign=[]),dict(id='open',trigger='manual',type='hidden',prompt='Open the gate.',required=['!open'],assign=['open']),dict(id='close',trigger='manual',type='character',prompt='The gate closes.',required=['open'],assign=['!open'],speaker='Ada')])
def evreq():return dict(scenario=scenario(),participants=['Ada','Bryn'],initial_flags=[],steps=[dict(trigger='greeting'),dict(trigger='greeting'),dict(trigger='manual'),dict(trigger='manual')])
class MemoryTests(unittest.TestCase):
 def test_valid(self):self.assertEqual(validate_memory(book(entry('Port','port'))),book(entry('Port','port')))
 def test_invalid(self):
  for patch in [dict(priority=True),dict(weight=0.5),dict(keywords=['[a]']),dict(keywords=['a***b']),dict(keywords=['a*b*c']),dict(constant=True),dict(enabled='false'),dict(keywords=[''])]:
   e=entry('Port','port');e.update(patch)
   with self.subTest(patch=patch),self.assertRaises(ValueError):validate_memory(book(e))
 def test_globs_and_boundary(self):
  r=request(entry('Book','book*'),entry('Ebook','?book'),entry('All','*'));r['history']=['ebook'];self.assertEqual(simulate_memory(r)['selected'],['world:2','world:1'])
  r['history']=['BOOKS'];self.assertEqual(simulate_memory(r)['selected'],['world:2','world:0'])
 def test_depth_and_disabled(self):
  r=request(entry('A','archive'),entry('P','port',enabled=False));r['depth']=1;self.assertEqual(simulate_memory(r)['selected'],[])
 def test_budget_break_not_skip(self):
  r=request(entry('A','port',9),entry('B','port',5),entry('C','port',1));r['costs']={'world:0':30,'world:1':70,'world:2':1};self.assertEqual(simulate_memory(r)['selected'],['world:0'])
 def test_recency_then_weight(self):
  r=request(entry('A','archive',5,10),entry('B','port',5,0));self.assertEqual(simulate_memory(r)['selected'],['world:1','world:0']);r['budget']=11;self.assertEqual(simulate_memory(r)['selected'],['world:1'])
 def test_equal_budget_excluded(self):
  r=request(entry('A','port'));r['budget']=10;self.assertEqual(simulate_memory(r)['selected'],[])
 def test_speaker_scope_and_macro(self):
  r=request(entry('A','port'));r['books'].append(dict(id='b',owner='Bryn',book=book(entry('B','port'))));r['books'][0]['book']['entries'][0]['entry']='{{char}} meets {{user}}.';r['costs']['b:0']=10
  self.assertEqual(simulate_memory(r)['prompt'],'Ada meets Player.');r['speaker']='Bryn';self.assertIn('b:0',simulate_memory(r)['selected'])
 def test_history_loading_warning(self):
  r=request(entry('A','port'));r['depth']=101;self.assertTrue(simulate_memory(r)['warnings'])
 def test_cost_required(self):
  r=request(entry('A','port'));r['costs']={}
  with self.assertRaises(ValueError):simulate_memory(r)
 def test_audit_collisions(self):
  r=request(entry('A','port'),entry('B','port'));r['books'][0]['book']['entries'][1]['entry']='A facts.';a=audit_memory(r);self.assertTrue(any(x['code']=='shared-keyword' for x in a['findings']));self.assertTrue(any(x['code']=='duplicate-content' for x in a['findings']))
 def test_compare_content(self):
  r=request(entry('A','port'));s=copy.deepcopy(r);s['books'][0]['book']['entries'][0]['entry']='Changed.';self.assertTrue(compare_memory(dict(before=r,after=s))['changed']);self.assertTrue(compare_memory(dict(before=r,after=s))['prompt_changed'])
 def test_compare_settings(self):
  r=request(entry('A','port'));s=copy.deepcopy(r);s['budget']=101;self.assertEqual(compare_memory(dict(before=r,after=s))['changed_settings'],['budget'])
 def test_cases(self):
  r=request(entry('A','port'));self.assertTrue(test_memory_cases(dict(cases=[dict(request=r,expected=['world:0'])]))['passed']);self.assertFalse(test_memory_cases(dict(cases=[dict(request=r,expected=[])]))['passed'])
 def test_native_book_embedded(self):
  c=create(dict(name='Ada',description='Archivist',first_mes='Hello'));out=create_character_book(c,book(entry('Port','port',3,20,False)));e=out['data']['character_book']['entries'][0];self.assertEqual((e['priority'],e['insertion_order'],e['enabled']),(3,20,False));self.assertEqual(validate_card_book(out),out)
 def test_decorator_rejected(self):
  b=book(entry("Port","port"));b["entries"][0]["entry"]="@@activate\nText";self.assertRaises(ValueError,validate_memory,b)
 def test_build_card_request_strict(self):
  c=create(dict(name="Ada",description="Archivist",first_mes="Hi"));self.assertRaises(ValueError,build_card_request,dict(card=c,book=book(entry("Port","port")),unexpected=True))
 def test_reject_unsupported_book(self):
  c=create_character_book(create(dict(name='Ada',description='A',first_mes='Hi')),book(entry('A','port')));c['data']['character_book']['entries'][0]['constant']=True
  with self.assertRaises(ValueError):validate_card_book(c)
class ScenarioTests(unittest.TestCase):
 def test_sequence(self):
  r=simulate_events(evreq());self.assertEqual([x.get('selected') for x in r['steps']],['start',None,'open','close']);self.assertEqual(r['flags'],[])
 def test_ambiguous_requires_choice(self):
  r=evreq();r['scenario']['events'].append(dict(id='other',trigger='manual',type='world',prompt='Something.',required=[],assign=[]));r['steps']=[dict(trigger='manual')];a=simulate_events(r);self.assertEqual(a['steps'][0]['status'],'ambiguous');self.assertEqual(a['flags'],[])
 def test_choice_and_hidden(self):
  r=evreq();r['steps']=[dict(trigger='manual',choice='open')];a=simulate_events(r);self.assertEqual(a['flags'],['open']);self.assertFalse(a['steps'][0]['visible_to_player'])
 def test_invalid_choice(self):
  r=evreq();r['steps']=[dict(trigger='manual',choice='close')];self.assertRaises(ValueError,simulate_events,r)
 def test_contradiction(self):
  r=evreq();r['scenario']['events'][1]['required']=['open','!open'];self.assertRaises(ValueError,simulate_events,r)
 def test_greeting_flags(self):
  r=evreq();r['scenario']['events'][0]['assign']=['start'];self.assertRaises(ValueError,simulate_events,r)
 def test_unknown_speaker(self):
  r=evreq();r['scenario']['events'][2]['speaker']='Player';self.assertRaises(ValueError,simulate_events,r)
 def test_unreachable_and_message_warning(self):
  r=evreq();r['scenario']['events'][1].update(required=['missing'],trigger='message');a=audit_scenario(r);self.assertTrue(any(x['code']=='unassigned-flag' for x in a['findings']));self.assertTrue(any(x['code']=='message-extra-reply' for x in a['findings']))
 def test_editor_private_and_group(self):
  c=create(dict(name='Bryn',description='Scout',first_mes='{{char}} looks around.',alternate_greetings=['Rain falls.'],creator_notes='private'));r=plan_editor(dict(card=c,participants=['Ada','Bryn'],main='Ada',scenario=scenario()));self.assertNotIn('private',json.dumps(r['editor_fields']));self.assertEqual(len(r['editor_fields']['greetings']),2);self.assertTrue(r['warnings'])
 def test_character_audit(self):
  c=create(dict(name="Ada",description="Archivist",personality="Archivist",first_mes="{{user}}: I speak",alternate_greetings=["{{user}}: I speak"],creator_notes="private-note"));a=audit_character(dict(card=c,main="Ada",private_markers=["Archivist"]));self.assertTrue({"duplicate-core","duplicate-opening","agency-review","private-marker"}<=set(x["code"] for x in a["findings"]));self.assertNotIn("private-note",json.dumps(a))
 def test_event_cases(self):
  r=evreq();self.assertTrue(test_event_cases(dict(cases=[dict(request=r,expected_selected=["start",None,"open","close"],expected_flags=[])]))["passed"]);self.assertFalse(test_event_cases(dict(cases=[dict(request=r,expected_selected=[],expected_flags=[])]))["passed"])
 def test_context(self):
  a=context_budget(dict(capacity=100,core=20,response=20,reserve=5,memory=30,chat_embeds=5,user_embeds=10));self.assertEqual(a['history_remaining'],10)
 def test_cli(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'in.json';o=Path(d)/'out.json';p.write_text(json.dumps(request(entry('A','port'))));cmd=[sys.executable,str(ROOT/'tool.py'),'simulate-memory',str(p),'--output',str(o)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertEqual(json.loads(o.read_text())['selected'],['world:0']);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)


class MemoryContextAuditTests(unittest.TestCase):
 def test_exact_duplicate_distinct_from_normalized_match(self):
  r=request(entry('A','port'),entry('B','port'),entry('C','port'))
  for e,body in zip(r['books'][0]['book']['entries'],('Port of A','Port of A','port  of A')):e['entry']=body
  findings=audit_memory(r)['findings']
  self.assertIn(dict(code='duplicate-content',refs=['world:0','world:1']),findings)
  self.assertIn(dict(code='normalized-content-match',refs=['world:0','world:1','world:2']),findings)
 def test_normalized_match_not_exact_duplicate(self):
  r=request(entry('A','port'),entry('B','port'))
  for e,body in zip(r['books'][0]['book']['entries'],('US','us')):e['entry']=body
  codes={f['code'] for f in audit_memory(r)['findings']}
  self.assertNotIn('duplicate-content',codes);self.assertIn('normalized-content-match',codes)
 def test_normalized_matches_respect_character_scope(self):
  r=request();r['books']=[dict(id='a',owner='Ada',book=book(dict(entry('A','port'),entry='Port'))),dict(id='b',owner='Bryn',book=book(dict(entry('B','port'),entry='port')))];r['costs']={}
  self.assertFalse(any(f['code'] in ('duplicate-content','normalized-content-match') for f in audit_memory(r)['findings']))
 def test_global_scope_overlaps_with_character_scope(self):
  r=request(dict(entry('A','port'),entry='Port'))
  r['books'] += [dict(id='b',owner='Bryn',book=book(dict(entry('B','port'),entry='port')))]
  self.assertIn(dict(code='normalized-content-match',refs=['b:0','world:0']),audit_memory(r)['findings'])
 def test_static_volume_partitions_by_enabled_and_speaker_scope(self):
  r=request(dict(entry('A','port'),entry='é'),dict(entry('B','port',enabled=False),entry='éé'))
  r['books'] += [dict(id='b',owner='Bryn',book=book(dict(entry('C','port'),entry='水'),dict(entry('D','port',enabled=False),entry='x')))]
  a=audit_memory(r)['inventory'];t=a['total'];self.assertEqual(a['speaker'],'Ada')
  self.assertEqual(t['enabled_in_speaker_scope'],dict(entries=1,body_chars=1,body_utf8_bytes=2))
  self.assertEqual(t['enabled_other_speaker'],dict(entries=1,body_chars=1,body_utf8_bytes=3))
  self.assertEqual(t['disabled'],dict(entries=2,body_chars=3,body_utf8_bytes=5))
  self.assertEqual(t['stored'],dict(entries=4,body_chars=5,body_utf8_bytes=10))
  self.assertEqual(a['books'][1]['owner'],'Bryn')
 def test_simulation_volume_is_rendered_and_budget_limited(self):
  r=request(dict(entry('A','port',priority=9),entry='{{char}}: é'),dict(entry('B','port',priority=1),entry='{{user}}: 水'));r['budget']=11
  v=simulate_memory(r)['context_volume'];self.assertEqual(v['candidate_bodies'],dict(entries=2,body_chars=len('Ada: é')+len('Player: 水'),body_utf8_bytes=len('Ada: éPlayer: 水'.encode())))
  self.assertEqual(v['selected_bodies'],dict(entries=1,body_chars=len('Ada: é'),body_utf8_bytes=len('Ada: é'.encode())))
  self.assertEqual(v['selected_prompt'],dict(chars=len('Ada: é'),utf8_bytes=len('Ada: é'.encode())))
  r['budget']=100;v=simulate_memory(r)['context_volume'];self.assertEqual(v['selected_prompt']['chars'],v['selected_bodies']['body_chars']+1)
