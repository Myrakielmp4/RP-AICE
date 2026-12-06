import unittest, copy
from native import create
from fragments import build_bundle, audit_bundle, audit_story, plan_branch, compare_stories, context_budget, plan_card

STAMP='2026-11-28T08:00:00Z'
def fragment(name='Ada',kind='character',content='Archivist.',sticky=False):
 return dict(type=kind,name=name,description='',content=content,tags=[],sticky=sticky)
def bundle(*rows):
 return dict(source='12345678-1234-4234-8234-123456789abc',exportedAt=STAMP,storyName='Archives',fragments=list(rows))
def story():
 def f(id,kind,name,content,sticky=False,refs=(),archived=False):
  return dict(id=id,**fragment(name,kind,content,sticky),refs=list(refs),placement='user',archived=archived,version=1)
 return dict(schema='eraice.story/v1',name='Archives',timeline='main',fragments=[f('ch-abcd','character','Ada','Archivist.'),f('gl-abcd','guideline','Tone','Keep the tone.',True),f('kn-abcd','knowledge','Map','The map is old.',refs=['ch-abcd']),f('pr-abcd','prose','Opening','A bell rings.'),f('pr-efgh','prose','Alternative','The gate opens.'),f('mk-abcd','marker','Chapter 1',''),f('pr-ijkl','prose','Second','Ada waits.')],chain=[dict(variants=['mk-abcd'],selected='mk-abcd'),dict(variants=['pr-abcd','pr-efgh'],selected='pr-abcd'),dict(variants=['pr-ijkl'],selected='pr-ijkl')])
class BundleTests(unittest.TestCase):
 def test_build(self):
  req=bundle(fragment(),fragment('Tone','guideline','Stay grounded.',True));r=build_bundle(req);self.assertEqual(r['_errata'],'fragment-bundle');self.assertEqual(r['version'],1);self.assertEqual(r['fragments'],req['fragments']);self.assertTrue(audit_bundle(r)['valid'])
 def test_unknown_fields_refused(self):
  f=fragment();f['refs']=['ch-abcd'];self.assertRaises(ValueError,build_bundle,bundle(f))
 def test_native_constraints(self):
  for field,value in [('name','😀'*51),('description','a'*251),('type','plugin'),('sticky',1),('tags',['']),('content','')]:
   f=fragment();f[field]=value
   with self.subTest(field=field): self.assertRaises(ValueError,build_bundle,bundle(f))
 def test_uuid_and_time(self):
  for k,v in [('source','fake'),('exportedAt','2026-11-28'),('exportedAt','2026-99-99T00:00:00Z')]:
   r=bundle(fragment());r[k]=v;self.assertRaises(ValueError,build_bundle,r)
 def test_duplicate_names_warning(self):
  r=audit_bundle(build_bundle(bundle(fragment(),fragment())));self.assertTrue(r['warnings'])
 def test_native_import_reject_unknown_envelope(self):
  r=build_bundle(bundle(fragment()));r['attachments']=[];self.assertRaises(ValueError,audit_bundle,r)
class StoryTests(unittest.TestCase):
 def test_active_chain(self):
  r=audit_story(story());self.assertEqual(r['active_prose'],['pr-abcd','pr-ijkl']);self.assertEqual(r['inactive_variants'],['pr-efgh']);self.assertEqual(r['sticky'],['gl-abcd'])
 def test_unresolved_ref(self):
  s=story();s['fragments'][2]['refs']=['kn-zzzz'];self.assertRaises(ValueError,audit_story,s)
 def test_archived_selected_rejected(self):
  s=story();s['fragments'][3]['archived']=True;self.assertRaises(ValueError,audit_story,s)
 def test_no_repeated_slot(self):
  s=story();s['chain'].append(s['chain'][1]);self.assertRaises(ValueError,audit_story,s)
 def test_missing_selected(self):
  s=story();s['chain'][1]['selected']='pr-ijkl';self.assertRaises(ValueError,audit_story,s)
 def test_marker_variants_rejected(self):
  s=story();s['chain'][0]['variants'].append('pr-efgh');self.assertRaises(ValueError,audit_story,s)
 def test_branch_isolated(self):
  s=story();original=copy.deepcopy(s);r=plan_branch(dict(story=s,timeline='alternate',selections={'1':'pr-efgh'},keep_through=1));self.assertEqual(s,original);self.assertEqual(r['story']['timeline'],'alternate');self.assertEqual(r['story']['chain'][-1]['selected'],'pr-efgh');self.assertEqual(r['detached_prose'],['pr-ijkl']);self.assertEqual(len(r['story']['fragments']),len(s['fragments']))
 def test_branch_invalid_selection(self):
  self.assertRaises(ValueError,plan_branch,dict(story=story(),timeline='alt',selections={'1':'pr-ijkl'},keep_through=1))
 def test_branch_no_silent_reuse_name(self):
  self.assertRaises(ValueError,plan_branch,dict(story=story(),timeline='main',selections={},keep_through=2))
 def test_compare_content_and_variants(self):
  s=story();t=copy.deepcopy(s);t['fragments'][0]['content']='Historian.';t['chain'][1]['selected']='pr-efgh';r=compare_stories(s,t);self.assertEqual(r['changed'],['ch-abcd']);self.assertTrue(r['chain_changed']);self.assertEqual(r['same_version_changed'],['ch-abcd'])
 def test_context_retains_selected_only(self):
  s=story();r=context_budget(dict(story=s,capacity=100,reserve=10,fixed=20,costs={'gl-abcd':10,'kn-abcd':10,'pr-abcd':40,'pr-ijkl':20},retrieved=['kn-abcd']));self.assertEqual(r['prose'],['pr-ijkl']);self.assertEqual(r['excluded_prose'],['pr-abcd']);self.assertEqual(r['used'],70)
 def test_context_no_implicit_reference_activation(self):
  r=context_budget(dict(story=story(),capacity=100,reserve=10,fixed=20,costs={'gl-abcd':10,'kn-abcd':10,'pr-abcd':10,'pr-ijkl':10},retrieved=['kn-abcd']));self.assertNotIn('ch-abcd',r['included']);self.assertIn('ch-abcd',r['unretrieved_refs'])
 def test_context_missing_cost(self):
  self.assertRaises(ValueError,context_budget,dict(story=story(),capacity=100,reserve=10,fixed=20,costs={},retrieved=[]))
 def test_context_reject_prose_retrieval(self):
  self.assertRaises(ValueError,context_budget,dict(story=story(),capacity=100,reserve=10,fixed=20,costs={},retrieved=['pr-efgh']))
 def test_context_overflow(self):
  r=context_budget(dict(story=story(),capacity=20,reserve=10,fixed=20,costs={'gl-abcd':10,'pr-abcd':10,'pr-ijkl':10},retrieved=[]));self.assertEqual(r['overflow'],20);self.assertEqual(r['prose'],[])
class CardTests(unittest.TestCase):
 def test_plan_card(self):
  c=create(dict(name='Ada',description='Archivist.',first_mes='Bell rings.',alternate_greetings=['Gate opens.'],system_prompt='Stay grounded.',creator_notes='private'));r=plan_card(c);self.assertEqual(r['opening_variants'],['Bell rings.','Gate opens.']);self.assertIn('data.creator_notes',r['review_only']);self.assertEqual([x['type'] for x in r['items']],['character','prose','guideline']);self.assertNotIn('private',str(r['items']))
 def test_lore_mapping(self):
  c=create(dict(name='Ada',description='Archivist.',first_mes='Bell rings.'));c['data']['character_book']={'entries':[dict(keys=['map'],content='Map',enabled=False,constant=True,insertion_order=0,extensions={},secondary_keys=['port'],selective=True)]};r=plan_card(c);e=r['items'][-1];self.assertEqual(e['type'],'guideline');self.assertFalse(e['selected']);self.assertTrue(e['sticky']);self.assertEqual(e['tags'],['map']);self.assertTrue(r['warnings'])
 def test_v3_group_openings_separate(self):
  c=create(dict(name='Ada',description='Archivist.',first_mes='Bell rings.'));c.update(spec='chara_card_v3',spec_version='3.0');c['data']['group_only_greetings']=['All arrive.'];r=plan_card(c);self.assertEqual(r['group_openings'],['All arrive.']);self.assertEqual(r['opening_variants'],['Bell rings.'])
 def test_null_book_reject(self):
  c=create(dict(name='Ada',description='Archivist.',first_mes='Bell rings.'));c['data']['character_book']=None;self.assertRaises(ValueError,plan_card,c)
if __name__=='__main__':unittest.main()
