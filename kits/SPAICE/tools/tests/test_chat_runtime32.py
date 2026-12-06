import json,unittest
from pathlib import Path
from SPAICE_CORE.chat_runtime import normalize,compose,wrap_candidate
from SPAICE_CORE.catalog_economy import OperatingEconomy
from SPAICE_CORE.catalog_lua import native_candidate as maker_candidate
from SPAICE_CORE.portable_dungeon import PortableBreaker,native_candidate
ROOT=Path(__file__).resolve().parents[2]
class ChatRuntimeTests(unittest.TestCase):
 def setUp(self):
  self.m=OperatingEconomy(json.loads((ROOT/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'],{'repair_cost':2},{'rates':{}})
  self.b=PortableBreaker(self.m,tactics=True)
  self.s=self.m.step('maker',self.m.initial('maker'),'/dc 1 batch buy:3,buy:2,buy:1')
  self.p=self.m.save('maker',self.s,'demo')
  self.t=self.b.step(self.b.initial(),self.p)
 def test_bare_save(self):
  self.assertEqual(normalize('/save'),'/save slot')
  self.assertEqual(compose(self.b.turn(self.t,'/save')),self.b.save(self.t,'slot'))
 def test_copy_variants(self):
  for msg in [self.p+'\n',self.p.replace('\n','\r\n')+'\r\n','```text\n'+self.p+'\n```','```\n'+self.p+'\n```\n','/load\n```text\n'+self.p+'\n```']:
   self.assertEqual(normalize(msg),self.p)
   self.assertEqual(self.b.step(self.b.initial(),msg),self.t)
 def test_no_narrative_mutation(self):
  for msg in ['Load this please:\n'+self.p,self.p+'\nThanks',' '+self.p,'```text\n'+self.p+'\n```\nextra',self.p+'\n\n','/save now please']:
   self.assertEqual(self.b.step(self.b.initial(),msg),self.b.initial())
 def test_strict_internal_codec(self):
  with self.assertRaises(ValueError):self.m.load('maker',self.p+'\n')
 def test_bad_parts_never_display(self):
  for fields in [{},{'save_header':'!overflow','save_row':'abc'},{'save_header':'/load\nRPS1|x','save_row':'bad\nrow'}]:
   with self.assertRaises(ValueError):compose(fields)
 def test_wrap_native_structure(self):
  r=wrap_candidate(maker_candidate(self.m,'maker'));self.assertTrue(r['ready']);self.assertEqual(len(r['payload']['definition']['variables']),15)
  self.assertIn('chat-only',r['payload']['user_instructions'].lower())
 def test_seed_explicit_before_play(self):
  a=self.b.step(self.t,'/dc 1 seed 12345');self.assertEqual(a['rng'],12345);self.assertEqual(a['seq'],1)
  self.assertEqual(self.b.step(a,'/dc 2 seed 5'),a)
  self.assertEqual(self.b.origin(a),self.s)
 def test_tactical_report_and_save(self):
  a=self.b.step(self.t,'/dc 1 explore');r=self.b.turn(a,'/scout');self.assertIn('event=',r['report']);self.assertNotIn('seq',r)
  self.assertEqual(self.b.load(self.b.save(a,'demo')),a)
 def test_tactics_does_not_accept_legacy_breaker_save(self):
  old=PortableBreaker(self.m);p=old.save(old.step(old.initial(),self.p),'demo');self.assertEqual(self.b.step(self.b.initial(),p),self.b.initial())
 def test_native_budget(self):
  r=native_candidate(self.b);self.assertTrue(r['ready'],r);self.assertEqual(len(r['payload']['definition']['variables']),14)
 def test_disarm_and_parley_type_gates(self):
  for item in self.m.operational(self.s):
   a=dict(self.t,event=item,seq=1);kind=self.m.items[item]['kind']
   for verb,allowed in [('disarm',kind=='trap'),('parley',kind in ('staff','encounter'))]:
    t=self.b.step(a,'/dc 2 '+verb)
    if allowed:self.assertEqual(t['event'],0);self.assertEqual(t['supplies'],a['supplies']-1);self.assertEqual(t['integrity'],a['integrity'])
    else:self.assertEqual(t,a)
 def test_maker_readback_and_inspection(self):
  from SPAICE_CORE.chat_runtime import maker_turn
  self.assertEqual(maker_turn(self.m,self.s,'/status')['report'],'seq=1; cash=5; active=3; operational=3; reserve=0; danger=0; worth=3')
  r=maker_turn(self.m,self.s,'/inspect 3');self.assertIn('state=operational',r['report']);self.assertIn('cost=6',r['report']);self.assertNotIn('seq',r)
 def test_maker_rejection_explicit(self):
  from SPAICE_CORE.chat_runtime import maker_turn
  r=maker_turn(self.m,self.s,'/dc 2 buy 4');self.assertEqual(r,{'report':'Rejected; no gameplay change.'})
 def test_maker_chat_profile_removes_legacy_export(self):
  r=maker_candidate(self.m,'maker',chat_only=True);self.assertTrue(r['ready'],r);ids={v['id'] for v in r['payload']['definition']['variables']};self.assertIn('report',ids);self.assertNotIn('blueprint_export',ids);self.assertEqual(len(ids),15)
 def test_maker_save_uses_same_profile(self):
  from SPAICE_CORE.chat_runtime import maker_turn
  r=maker_turn(self.m,self.s,'/save');self.assertEqual(compose(r),self.m.save('maker',self.s,'slot'));self.assertNotIn('seq',r)
 def test_breaker_outcome_reports(self):
  r=self.b.turn(self.b.initial(),self.p);self.assertIn('event=0',r['report'])
  r=self.b.turn(self.t,'/dc 1 explore');self.assertIn('event=',r['report']);self.assertGreater(r['event'],0)
  self.assertEqual(self.b.turn(self.t,'/dc 1 resolve'),{'report':'Rejected; no gameplay change.'})
  self.assertEqual(self.b.turn(dict(self.t,report='old'),'ordinary text'),{'report':''})
