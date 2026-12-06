import json, tempfile, subprocess, sys, unittest, copy
from pathlib import Path
from native import new_draft
from moescape_engine import audit_bundle, simulate, context_budget, plan_editor_bundle, group_plan, compare_retrieval, audit_preset
ROOT=Path(__file__).resolve().parents[1]
def character(name='Ada'):
 return new_draft('moescape','character',{'title':name,'character_name':name,'description':'Archivist','personality':'Curious and direct','premise':'At the port','openings':['Ada opens the door.','Ada examines a map.'],'publication':'An archivist.'},{'creator_notes':'PRIVATE AUTHOR','system_prompt':'Remain in character','mes_example':'Ada: Welcome.'})
def book(id,keys,content='Port facts',depth=2,enabled=True,visibility='private'):
 return {'id':id,'scan_depth':depth,'enabled':enabled,'visibility':visibility,'draft':new_draft('moescape','lorebook',{'title':id,'entries':[{'name':id,'keywords':keys,'content':content}],'activation_plan':'Test triggers'})}
def bundle(**kwargs):
 return dict(character=character(),lorebooks=[book('port',['port'])],selected_opening=0,visibility='private',**kwargs)
class EngineTests(unittest.TestCase):
 def test_depth_per_book_and_expiry(self):
  b=[book('a',['port'],depth=1),book('b',['port'],depth=2)]
  r=simulate({'lorebooks':b,'messages':[{'role':'assistant','text':'Port'},{'role':'user','text':'Silence'},{'role':'assistant','text':'Wind'}]})
  self.assertEqual([x['candidates'] for x in r['turns']],[['a:0','b:0'],['b:0'],[]]);self.assertEqual(r['turns'][0]['selection'],'ambiguous')
 def test_single_candidate_no_invented_rank(self):
  r=simulate({'lorebooks':[book('a',['port']),book('b',['port'])],'messages':[{'role':'user','text':'Port'}]})
  self.assertIsNone(r['turns'][0]['selected']);self.assertEqual(r['turns'][0]['max_injected_entries'],1)
 def test_disabled_and_no_recursive_scan(self):
  r=simulate({'lorebooks':[book('a',['port'],'secret'),book('b',['secret']),book('c',['port'],enabled=False)],'messages':[{'role':'user','text':'Port'}]})
  self.assertEqual(r['turns'][0]['candidates'],['a:0'])
 def test_macros_and_word_boundaries(self):
  r=simulate({'lorebooks':[book('a',['{{char}}','{user}','port'])],'character_name':'Ada','user_name':'Sam','messages':[{'role':'user','text':'Airport'},{'role':'assistant','text':'SAM arrives'}]})
  self.assertEqual([t['candidates'] for t in r['turns']],[[],['a:0']])
 def test_oversize_utf16_no_silent_cut(self):
  r=simulate({'lorebooks':[book('a',['port'],'😀'*2049)],'messages':[{'role':'user','text':'port'}]})
  self.assertEqual(r['turns'][0]['selection'],'oversize_or_uncertain');self.assertIsNone(r['turns'][0]['selected'])
 def test_expectations_detect_failure(self):
  r=simulate({'lorebooks':[book('a',['port'])],'messages':[{'role':'user','text':'port'}],'expected':[{'at':0,'candidates':[]}]});self.assertFalse(r['passed'])
 def test_duplicate_book_id_rejected(self):
  with self.assertRaises(ValueError):simulate({'lorebooks':[book('a',['port']),book('a',['map'])],'messages':[{'role':'user','text':'port'}]})
 def test_invalid_depth_and_roles(self):
  for b,m in [(book('a',['port'],depth=0),{'role':'user','text':'port'}),(book('a',['port']),{'role':'system','text':'port'})]:
   with self.assertRaises(ValueError):simulate({'lorebooks':[b],'messages':[m]})
 def test_unknown_regex_blocked(self):
  with self.assertRaises(ValueError):simulate({'lorebooks':[book('a',['/port.*/'])],'messages':[{'role':'user','text':'port'}]})
 def test_cross_book_conflict_and_private_sharing(self):
  b=bundle();b['visibility']='public';b['lorebooks'].append(book('second',['PORT'],'Archivist'))
  r=audit_bundle(b);codes={x['code'] for x in r['findings']};self.assertTrue({'shared-key','core-lore-duplicate','private-lore-review'}<=codes);self.assertTrue(r['blocking'])
 def test_budget_not_sum_of_all_lore(self):
  r=context_budget({'context_tokens':4096,'output_reserve':512,'overhead_tokens':100,'fixed_tokens':{'character':1000,'persona':100,'memory_box':200,'preset':50},'history_tokens':[300,400,500],'candidate_lore_tokens':[200,800]})
  self.assertEqual(r['lore_reserve'],800);self.assertEqual(r['remaining_history_tokens'],1334);self.assertEqual(r['retained_history_indices'],[0,1,2]);self.assertEqual(r['status'],'fits')
 def test_budget_eviction_and_unknown_counts(self):
  r=context_budget({'context_tokens':1024,'output_reserve':200,'overhead_tokens':100,'fixed_tokens':{'character':300},'history_tokens':[300,200,100],'candidate_lore_tokens':[100]});self.assertEqual(r['retained_history_indices'],[1,2]);self.assertEqual(r['status'],'history_trimmed')
  with self.assertRaises(ValueError):context_budget({'context_tokens':1024,'output_reserve':200,'fixed_tokens':{},'history_tokens':[],'candidate_lore_tokens':[]})
 def test_budget_overflow(self):
  r=context_budget({'context_tokens':512,'output_reserve':200,'overhead_tokens':100,'fixed_tokens':{'character':400},'history_tokens':[20],'candidate_lore_tokens':[]});self.assertEqual(r['status'],'fixed_overflow');self.assertEqual(r['retained_history_indices'],[])
 def test_plan_privacy_and_opening_preservation(self):
  b=bundle(memory_box='PRIVATE MEMORY',persona=new_draft('moescape','persona',{'title':'Sam','description':'PRIVATE PERSONA'}));b['selected_opening']=1
  r=plan_editor_bundle(b);self.assertEqual(r['character_fields']['first_message'],'Ada examines a map.');self.assertEqual(r['unselected_openings'],[{'index':0,'text':'Ada opens the door.'}]);self.assertEqual(r['private_chat_settings']['memory_box'],'PRIVATE MEMORY');self.assertNotIn('PRIVATE',json.dumps(r['character_fields']));self.assertEqual(r['review_only']['creator_notes'],'PRIVATE AUTHOR')
 def test_group_main_and_mentions(self):
  r=group_plan({'characters':[character(),character('Béa')],'main_index':1,'messages':['@Ada hello','@Ghost hello']});self.assertEqual(r['main_character'],'Béa');self.assertEqual(r['mentions'][0]['candidates'],['Ada']);self.assertEqual(r['mentions'][1]['candidates'],[])
  with self.assertRaises(ValueError):group_plan({'characters':[character()]*4,'main_index':0})
 def test_cli_failed_expectations(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'req.json';p.write_text(json.dumps({'lorebooks':[book('a',['port'])],'messages':[{'role':'user','text':'port'}],'expected':[{'at':0,'candidates':[]}]}));r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'simulate',str(p)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)['passed'])
 def test_retrieval_regression(self):
  base={'lorebooks':[book('a',['port'])],'messages':[{'role':'user','text':'port'}]}
  after=copy.deepcopy(base);after['lorebooks'][0]['draft']['sections']['entries'][0]['keywords']=['harbor']
  r=compare_retrieval({'before':base,'after':after});self.assertFalse(r['passed']);self.assertEqual(r['changes'][0]['removed'],['a:0'])
  self.assertTrue(compare_retrieval({'before':base,'after':base})['passed'])
 def test_retrieval_requires_identical_corpus(self):
  base={'lorebooks':[book('a',['port'])],'messages':[{'role':'user','text':'port'}]}
  after=copy.deepcopy(base);after['messages'][0]['text']='map'
  with self.assertRaises(ValueError):compare_retrieval({'before':base,'after':after})
 def test_preset_parameter_sanity(self):
  d=new_draft('moescape','preset',{'title':'Draft','purpose':'Consistent scene','test_cases':['Repeat same opening']})
  req={'preset':d,'parameters':{'max_new_tokens':256,'temperature':0.8,'top_p':0.9,'top_k':40,'repetition_penalty':1.1},'context_tokens':4096}
  self.assertFalse(audit_preset(req)['blocking']);req['parameters']['top_p']=1.5;self.assertTrue(audit_preset(req)['blocking'])
 def test_preset_output_exceeds_context(self):
  d=new_draft('moescape','preset',{'title':'Draft','purpose':'Test','test_cases':['Test']})
  req={'preset':d,'parameters':{'max_new_tokens':4096,'temperature':1,'top_p':1,'top_k':0,'repetition_penalty':1},'context_tokens':4096}
  self.assertTrue(audit_preset(req)['blocking'])
 def test_private_memory_in_attached_lore(self):
  b=bundle(memory_box='Secret personal note');b['lorebooks'][0]['draft']['sections']['entries'][0]['content']='Secret personal note for the archive.'
  self.assertTrue(audit_bundle(b)['blocking'])
 def test_private_memory_in_opening(self):
  b=bundle(memory_box='Secret personal note');b['character']['sections']['openings'][0]='Secret personal note was written on a wall.'
  self.assertTrue(audit_bundle(b)['blocking'])
 def test_retrieval_reports_content_change(self):
  base={'lorebooks':[book('a',['port'])],'messages':[{'role':'user','text':'port'}]}
  after=copy.deepcopy(base);after['lorebooks'][0]['draft']['sections']['entries'][0]['content']='Updated port facts'
  r=compare_retrieval({'before':base,'after':after});self.assertTrue(r['passed']);self.assertEqual(r['content_changed'],['a:0'])
class EditorConservationTests(unittest.TestCase):
 def test_distinct_example_sources_require_resolution(self):
  b=bundle();b['character']['sections']['examples']=['Ada: The map is incomplete.']
  self.assertTrue(audit_bundle(b)['blocking'])
  with self.assertRaises(ValueError):plan_editor_bundle(b)
 def test_identical_example_sources_are_transferable(self):
  b=bundle();b['character']['sections']['examples']=['Ada: Welcome.']
  self.assertEqual(plan_editor_bundle(b)['character_fields']['example_dialogue'],'Ada: Welcome.')
 def test_whitespace_name_uses_title(self):
  b=bundle();b['character']['sections']['character_name']='   '
  self.assertEqual(plan_editor_bundle(b)['character_fields']['name'],'Ada')
  self.assertEqual(group_plan({'characters':[b['character']],'main_index':0})['main_character'],'Ada')
 def test_private_text_in_effective_name_blocks_transfer(self):
  b=bundle(memory_box='PRIVATE MEMORY');b['character']['sections']['character_name']='PRIVATE MEMORY'
  self.assertTrue(audit_bundle(b)['blocking'])
 def test_private_text_in_title_fallback_blocks_transfer(self):
  b=bundle(memory_box='PRIVATE MEMORY');b['character']['sections']['character_name']='';b['character']['sections']['title']='PRIVATE MEMORY'
  self.assertTrue(audit_bundle(b)['blocking'])


class ContextScopeReviewTests(unittest.TestCase):
 def test_disabled_oversize_is_review_not_blocker(self):
  from moescape_engine import audit_lore
  b=book('old',['port'],'a'*4097,enabled=False);r=audit_lore([b])
  self.assertFalse(r['blocking']);self.assertEqual(r['findings'][0]['severity'],'moderate')
  self.assertTrue(audit_lore([dict(b,enabled=True)])['blocking'])
 def test_exact_and_normalized_body_groups(self):
  from moescape_engine import audit_lore
  r=audit_lore([book('a',['port'],'US'),book('b',['gate'],'us'),book('c',['storm'],'US')])
  self.assertEqual([f['entries'] for f in r['findings'] if f['code']=='duplicate-content'],[['a:0','c:0']])
  self.assertEqual([f['entries'] for f in r['findings'] if f['code']=='normalized-content-match'],[['a:0','b:0','c:0']])
 def test_candidate_inventory_and_ambiguous_selection(self):
  r=simulate({'lorebooks':[book('a',['port'],'é'),book('b',['port'],'水'),book('c',['gate'],'Other',enabled=False)],'messages':[{'role':'user','text':'port'}]})
  self.assertEqual(r['context_inventory']['stored'],{'entries':3,'body_chars':7,'body_utf8_bytes':10})
  self.assertEqual(r['context_inventory']['disabled']['entries'],1)
  self.assertEqual(r['turns'][0]['context_volume']['candidates']['entries'],2)
  self.assertIsNone(r['turns'][0]['context_volume']['selected'])
 def test_dormant_source_and_book_controls_reported(self):
  a={'lorebooks':[book('a',['port']),book('b',['gate'],enabled=False)],'messages':[{'role':'user','text':'Silence'}]}
  b=copy.deepcopy(a);b['lorebooks'][1]['draft']['sections']['entries'][0]['keywords']=['bridge'];b['lorebooks'][0]['scan_depth']=3;b['lorebooks'].reverse()
  r=compare_retrieval({'before':a,'after':b})
  self.assertTrue(r['passed']);self.assertEqual(r['entry_fields_changed'],{'b:0':['keywords']});self.assertEqual(r['book_fields_changed'],{'a':['scan_depth']});self.assertTrue(r['book_order_changed'])
 def test_private_literal_in_combined_personality(self):
  q=bundle(memory_box='Secret personal note');s=q['character']['sections'];s['description']='Secret personal';s['personality']='note'
  r=audit_bundle(q);self.assertTrue(r['blocking']);self.assertIn('editor/personality',[f.get('location') for f in r['findings']])
 def test_private_literal_in_lore_metadata(self):
  q=bundle(memory_box='Secret personal note');q['lorebooks'][0]['draft']['sections']['entries'][0]['keywords']=['Secret personal note']
  self.assertTrue(audit_bundle(q)['blocking'])
 def test_separate_recommended_preset_and_private_settings(self):
  d=new_draft('moescape','preset',{'title':'Recommended','purpose':'Consistent scene','test_cases':['Repeat opening']})
  q=bundle(preset=d,memory_box='Private memory text');q['recommended_preset']=copy.deepcopy(d);q['recommended_preset']['sections']['title']='Creator recommendation'
  old=copy.deepcopy(q);r=plan_editor_bundle(q)
  self.assertEqual(r['recommended_preset'],q['recommended_preset']);self.assertEqual(r['private_chat_settings']['preset'],d);self.assertEqual(q,old)
 def test_private_text_in_recommended_preset(self):
  q=bundle(memory_box='Private memory text');q['recommended_preset']=new_draft('moescape','preset',{'title':'Recommended','purpose':'Private memory text','test_cases':['Repeat opening']})
  self.assertTrue(audit_bundle(q)['blocking'])
 def test_existing_private_plan_conserved(self):
  q=bundle();r=plan_editor_bundle(q);self.assertEqual(r['lorebook_settings'],q['lorebooks']);self.assertEqual(r['character_fields']['personality'],'Archivist\n\nCurious and direct')

if __name__=='__main__':unittest.main()
