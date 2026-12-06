import unittest,json,copy
from pathlib import Path
from SPAICE_CORE.native import audit,strict_load,overlap,split_chunks
from SPAICE_CORE.review_metrics import scorecard,context_budget
from SPAICE_CORE.narrative_semantics import detect_player_agency,audit_formal_narrative
from SPAICE_CORE.trace_audit import audit_trace,compare_traces
from SPAICE_CORE.dialogue_naturalness import check_dialogue_revision
ROOT=Path(__file__).resolve().parents[2]
def companion():return strict_load((ROOT/'templates/companions/single.draft.json').read_text())
def lore():return dict(name='Harbor',access_level='private',short_description='Harbor lore',tags=[],nsfw=False,very_nsfw=False,image_id='',content=[dict(id='12345678-1234-1234-1234-123456789abc',title='Harbor',text='The harbor watch patrols the western quay during storms. The captain keeps the keys.')])
class Native(unittest.TestCase):
 def test_templates(self):
  for p in (ROOT/'templates/companions').glob('*.json'):
   with self.subTest(p=p):self.assertTrue(audit(strict_load(p.read_text()))['structure_ok'])
 def test_lore_template(self):
  d=strict_load((ROOT/'templates/lorebooks/lorebook.draft.json').read_text());self.assertTrue(audit(d)['structure_ok']);self.assertFalse(audit(d)['native_verified'])
 def test_json_duplicate(self):
  with self.assertRaises(ValueError):strict_load('{"a":1,"a":2}')
 def test_json_nan(self):
  for x in ('NaN','Infinity','-Infinity'):
   with self.assertRaises(ValueError):strict_load('{"a":'+x+'}')
 def test_multiple_starters(self):
  d=companion();d['starting_scenarios'].append(dict(title='Other',message='You took a seat and waited.',portrait_id=None));r=audit(d)
  self.assertEqual(r['metrics']['openers'],2);self.assertTrue(any(f.get('source_field')=='opening[1].message' and f['severity']=='warning' and f['candidate_severity']=='blocking' for f in r['findings']))
 def test_malformed_starter(self):
  d=companion();d['starting_scenarios']=[None,{'title':'A','message':4}];self.assertFalse(audit(d)['structure_ok'])
 def test_no_tag_cap(self):
  d=companion();from SPAICE_CORE.tag_inventory import COMPANION_TAGS;d['tags']=list(COMPANION_TAGS)[:35];self.assertTrue(audit(d)['structure_ok']);self.assertTrue(audit(d)['unknown'])
 def test_tag_enum(self):
  d=companion();d['tags']=['not_in_enum'];self.assertIn('TAG_NOT_IN_SUPPLIED_ENUM',[f['rule'] for f in audit(d,['female'])['findings']])
 def test_tag_wrong_type(self):
  d=companion();d['tags']=[None,{}];self.assertFalse(audit(d)['structure_ok'])
 def test_lore(self):self.assertTrue(audit(lore())['structure_ok'])
 def test_lore_null_image(self):
  d=lore();d['image_id']=None;self.assertFalse(audit(d)['structure_ok'])
 def test_lore_duplicate_ids(self):
  d=lore();d['content'].append(copy.deepcopy(d['content'][0]));self.assertFalse(audit(d)['structure_ok'])
 def test_lore_large(self):
  d=lore();d['content'][0]['text']='a'*410000;self.assertTrue(audit(d)['structure_ok'])
 def test_chunks(self):self.assertEqual(split_chunks('A\n\nB\n---\nC'),['A','B','C'])
 def test_overlap(self):
  d=companion();d['card']=lore()['content'][0]['text'];self.assertEqual(len(overlap({'a':d,'b':lore()})),1)
 def test_unknown_fields_preserved(self):
  d=companion();d['future_field']={'new':True};before=copy.deepcopy(d);audit(d);self.assertEqual(d,before)
 def test_unknown_format(self):self.assertFalse(audit({'name':'Old','personality':'A'})['structure_ok'])
 def test_collection_partial_without_tags(self):
  d=dict(name='Collection',access_level='private',companions=[],lorebook_display='none',lorebooks=[]);self.assertTrue(audit(d)['structure_ok'])
 def test_enum_bad_type(self):
  with self.assertRaises(ValueError):audit(companion(),{'bad':'shape'})
 def test_native_never_claimed(self):self.assertFalse(audit(companion())['native_verified'])
class Metrics(unittest.TestCase):
 def test_blocker_cap(self):
  r=scorecard('playbook',{'function':'full'},[dict(id='a',dimension='function',severity='blocker',status='open')]);self.assertEqual(r['strict_score'],59)
 def test_unknown_not_100(self):self.assertIsNone(scorecard('companion',{},[])['strict_score'])
 def test_debt_retained(self):
  a=dict(id='a',dimension='intent',severity='major',status='deferred');b=scorecard('companion',{'intent':'full'},[a],scope='x')
  with self.assertRaises(ValueError):scorecard('companion',{'intent':'full'},[],scope='x',previous=b)
 def test_fixed_requires_evidence(self):
  a=dict(id='a',dimension='intent',severity='major',status='open');b=scorecard('companion',{'intent':'full'},[a],scope='x')
  with self.assertRaises(ValueError):scorecard('companion',{'intent':'full'},[dict(a,status='fixed')],scope='x',previous=b)
 def test_collection_weights(self):self.assertEqual(scorecard('collection',{'compliance':'full'},[])['reviewed_coverage'],25)
 def test_context_unknown_limit(self):
  r=context_budget({'companion':100},[]);self.assertIsNone(r['scenarios']['typical']['overflow']);self.assertIsNone(r['scenarios']['typical']['headroom'])
 def test_context_memory_state(self):
  fixed=dict(companion=100,persona=50,overhead=10,history=200,reserve=100,memory=30,playbook_state=10)
  r=context_budget(fixed,[dict(id='lore',low=0,typical=100,worst=300)],budget=700);self.assertEqual(r['scenarios']['typical']['headroom'],100);self.assertTrue(r['scenarios']['worst']['overflow'])
 def test_context_unknown_counts(self):
  r=context_budget({'companion':100},[],budget=50);self.assertTrue(r['scenarios']['worst']['overflow']);self.assertIsNone(r['scenarios']['worst']['headroom'])
 def test_context_duplicate(self):
  with self.assertRaises(ValueError):context_budget({},[{'id':'a'},{'id':'a'}])
class Narrative(unittest.TestCase):
 def test_agency_question(self):self.assertFalse(detect_player_agency('Do you remember the key?', 'opening'))
 def test_agency_past(self):self.assertTrue(detect_player_agency('You took a seat and waited.', 'opening'))
 def test_formal_conflict(self):self.assertIn('RULES_INCOMPATIBLE',[f['rule'] for f in audit_formal_narrative({'card':'Always write 2 paragraphs.','advanced_prompt':'Exactly write 4 paragraphs.'})])
 def test_different_npcs(self):self.assertNotIn('CONTRADICTION_BEHAVIOR',[f['rule'] for f in audit_formal_narrative({'card':'Alice always agrees with {{user}}. Bob always disagrees with {{user}}.'})])
 def test_trace(self):
  d={'schema':'spaice.roleplay-transcript/v1','turns':[{'role':'user','content':'What now?'},{'role':'assistant','content':'You took a seat and waited.'}]};r=audit_trace(d);self.assertGreater(r['player_agency_findings'],0);self.assertFalse(r['live_models_invoked'])
 def test_trace_comparison(self):
  d={'schema':'spaice.roleplay-transcript/v1','turns':[{'role':'user','content':'What now?'},{'role':'assistant','content':'Mara waits.'}]};e=copy.deepcopy(d);e['turns'][0]['content']='Different';self.assertFalse(compare_traces({'A':d,'B':e})['prompts_aligned'])
 def test_dialogue_helper(self):self.assertIsInstance(check_dialogue_revision('"Hello."','"Hi."'),dict)
if __name__=='__main__':unittest.main()
