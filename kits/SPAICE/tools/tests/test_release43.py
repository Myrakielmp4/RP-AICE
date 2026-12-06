import copy,unittest,json
from pathlib import Path
from SPAICE_CORE.release_matrix import chapter_fingerprint,context_review
from SPAICE_CORE.chat_runtime import maker_turn,compose
from SPAICE_CORE.catalog_economy import OperatingEconomy
ROOT=Path(__file__).resolve().parents[2]
class ForecastTests(unittest.TestCase):
 def setUp(self):
  spec=json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog']
  self.m=OperatingEconomy(spec,{'repair_cost':2},{'rates':{'1':{'income':3,'upkeep':1},'2':{'income':2,'upkeep':1},'3':{'income':1,'upkeep':2}}})
  self.s=self.m.step('maker',self.m.initial('maker'),'/dc 1 batch buy:1,buy:2,reserve:3')
 def test_forecast_matches_commit(self):
  s=self.s;patch=maker_turn(self.m,s,'/cycleinfo');q=self.m.projected(s);cash=self.m.totals(s)['remaining'];net=q['income']-q['upkeep']
  self.assertEqual(patch,{'report':f'cycles=0; income={q["income"]}; upkeep={q["upkeep"]}; net={net}; cash_after={cash+net}; allowed=yes'})
  t=self.m.step('maker',s,'/dc 2 cycle');self.assertEqual(self.m.totals(t)['remaining'],cash+net)
 def test_empty_rejected_and_stale_cleared(self):
  s=dict(self.m.initial('maker'),save_header='old',save_row='old');p=maker_turn(self.m,s,'/cycleinfo')
  self.assertTrue(p['report'].endswith('allowed=no'));self.assertEqual(p['save_header'],'');self.assertEqual(p['save_row'],'');self.assertNotIn('seq',p)
 def test_damage_and_reserve(self):
  s=dict(self.s,damage=self.m.mask({1}));self.assertTrue(self.m.valid('maker',s));self.assertIn('income=0;',maker_turn(self.m,s,'/cycleinfo')['report'])
 def test_unaffordable_cycle(self):
  m=OperatingEconomy(self.m.spec,{'repair_cost':2},{'rates':{'1':{'income':0,'upkeep':9999}}});s=m.step('maker',m.initial('maker'),'/dc 1 buy 1')
  self.assertTrue(maker_turn(m,s,'/cycleinfo')['report'].endswith('allowed=no'));self.assertEqual(m.step('maker',s,'/dc 2 cycle'),s)
class TargetBindingTests(unittest.TestCase):
 def setUp(self):
  self.source={'content':[{'title':'A','text':'Origin'}]};self.ctx={'common_chapters':[{'title':'Setting','text':'Summary'}],'master':{'chapters':[]},'breaker':{'chapters':[]}}
  self.plan={'A':{'sha256':chapter_fingerprint(self.source['content'][0]),'status':'partial','targets':['common:Setting'],'reason':'Partial summary'}}
 def test_exact_targets(self):
  from SPAICE_CORE.release_matrix import bind_review_targets,verify_bound_review
  binding=bind_review_targets(self.ctx,self.plan);self.assertTrue(verify_bound_review(self.source,self.ctx,self.plan,binding)['target_hashes_verified'])
  self.ctx['common_chapters'][0]['text']='Changed';self.assertRaises(ValueError,verify_bound_review,self.source,self.ctx,self.plan,binding)
 def test_unreviewed_addition_and_plan_change(self):
  from SPAICE_CORE.release_matrix import bind_review_targets,verify_bound_review
  b=bind_review_targets(self.ctx,self.plan);c=copy.deepcopy(self.ctx);c['breaker']['chapters'].append({'title':'New','text':'New text'})
  self.assertRaises(ValueError,verify_bound_review,self.source,c,self.plan,b)
  self.plan['A']['reason']='Changed';self.assertRaises(ValueError,verify_bound_review,self.source,self.ctx,self.plan,b)
 def test_duplicate_target(self):
  from SPAICE_CORE.release_matrix import bind_review_targets
  self.ctx['common_chapters']*=2;self.assertRaises(ValueError,bind_review_targets,self.ctx,self.plan)

class CompiledContextTests(unittest.TestCase):
 def setUp(self):
  self.ctx={'common_chapters':[{'title':'Shared','text':'Same'}],'master':{'chapters':[{'title':'Master only','text':'Master'}]},'breaker':{'chapters':[{'title':'Breaker only','text':'Breaker'}]}}
  self.lots={r:{'lorebook':{'content':copy.deepcopy(self.ctx['common_chapters']+self.ctx[r]['chapters'])}} for r in ('master','breaker')}
 def test_compiled_match(self):
  from SPAICE_CORE.release_matrix import verify_compiled_context
  self.assertEqual(verify_compiled_context(self.ctx,self.lots),{'master':2,'breaker':2})
 def test_mismatch_or_wrong_role(self):
  from SPAICE_CORE.release_matrix import verify_compiled_context
  for variant in ('modified','missing','wrong_role','duplicate'):
   with self.subTest(variant=variant):
    lots=copy.deepcopy(self.lots);rows=lots['master']['lorebook']['content']
    if variant=='modified':rows[0]['text']='Different'
    if variant=='missing':rows.pop(0)
    if variant=='wrong_role':rows+=self.ctx['breaker']['chapters']
    if variant=='duplicate':rows.append(rows[0])
    self.assertRaises(ValueError,verify_compiled_context,self.ctx,lots)
