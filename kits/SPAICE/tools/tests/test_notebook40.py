import unittest
import test_outcomes39
from SPAICE_CORE.breaker_outcomes import OutcomeBreaker
from SPAICE_CORE.chat_runtime import compose
from SPAICE_CORE.portable_dungeon import native_candidate

class NotebookTests(unittest.TestCase):
 def setUp(self):
  t=test_outcomes39.OutcomeTests();t.setUp();self.m=t.m;self.packet=t.packet;self.b=OutcomeBreaker(t.m,{str(k):v for k,v in t.b.equipment.items()},notebook=True);self.s=self.b.step(self.b.initial(),self.packet)
 def test_explicit_roundtrip(self):
  s=self.b.step(self.s,'/dc 1 note Bridge needs repair.');self.assertEqual(s['seq'],1)
  self.assertEqual(self.b.turn(s,'/note')['report'],'player note=Bridge needs repair.')
  self.assertEqual(self.b.step(s,'/dc 2 note '),s)
  s=self.b.step(s,'/dc 2 enter 2');s=self.b.step(s,'/dc 3 disarm');self.assertEqual(self.b.outcomes(s),{2:'d'})
  self.assertEqual(self.b.note(s),'Bridge needs repair.')
  self.assertEqual(self.b.load(compose(self.b.turn(s,'/save'))),s)
  self.assertEqual(self.b.step(s,'/dc 4 clear-note')['gear'].split('!')[-1],'')
 def test_invalid_no_mutation(self):
  for msg in ['/dc 1 note a|b','/dc 1 note a!b','/dc 1 note a\nb','/dc 1 note '+'a'*65,'/dc 1 note  leading','/dc 1 clear-note','/dc 2 note wrong','I remember a thing']:
   self.assertEqual(self.b.step(self.s,msg),self.s,msg)
  self.assertEqual(self.b.step(self.b.initial(),'/dc 1 note premature'),self.b.initial())
 def test_budget_and_profile(self):
  self.assertLessEqual(self.b.note_capacity(self.s),64)
  s=self.b.step(self.s,'/dc 1 note '+'A'*self.b.note_capacity(self.s));self.assertTrue(self.b.valid(s));self.assertFalse(self.b.valid(dict(s,gear=s['gear']+'!')))
  old=OutcomeBreaker(self.m,{str(k):v for k,v in self.b.equipment.items()});self.assertNotEqual(old.profile(),self.b.profile());self.assertEqual(old.step(old.initial(),self.b.save(s,'slot')),old.initial())
 def test_candidate(self):
  result=native_candidate(self.b);self.assertTrue(result['ready'],result);self.assertEqual(len(result['payload']['definition']['variables']),15);self.assertIn('/note',result['payload']['user_instructions'])
 def test_capacity_reserved_at_maximum(self):
  import json
  from pathlib import Path
  from SPAICE_CORE.room_layout import LayoutEconomy
  spec=json.loads((Path(__file__).resolve().parents[2]/'templates/catalogs/economy-workshop.request.json').read_text())['catalog'];e=spec['items'][0];ids=list(range(9000,9160));spec.update(sectors=['S'+str(i) for i in range(1,10)],caps=[160]*9,budgets=[99999],default_budget=99999,items=[dict(e,id=i,sector=1 if i<9020 else 2+(i-9020)%8,cost=1,kind='reward',requires=[],groups=[],major=False,danger=0) for i in ids])
  m=LayoutEconomy(spec,{'repair_cost':1},{'rates':{'9000':{'income':1,'upkeep':1}}},{'rooms':{str(i):1 for i in ids}});s=m.initial('maker');s.update(active='f'*40,reserve='0'*40,damage='0'*40,cycles=999999,income=999999,upkeep_spent=999999,maintenance_spent=99839,raid_rng=2147483646,seq=999999,layout='2'*9)
  b=OutcomeBreaker(m,{str(i):{'protection':1,'durability':9} for i in ids[:8]},notebook=True);t=b.step(b.initial(),m.save('maker',s,'slot'));self.assertEqual(b.origin(t),s)
  cap=b.note_capacity(t);self.assertLess(cap,64);self.assertEqual(b.step(t,'/dc 1 note '+'A'*(cap+1)),t)
  records={i:('c' if i in ids[:8] else 'r') for i in ids};inner=b.decode(t);inner.update(visited=b.base.mask(set(ids)),seq=999998,rng=2147483646,ring=10,event=0,loot=99999,gear='9000;'+','.join(f'{i}:9' for i in ids[:8])+'~'+','.join(f'{i}:r' for i in ids[-6:]))
  t=b.encode(inner,records,'A'*cap);self.assertTrue(b.valid(t));save=b.save(t,'abcdefghijkl');self.assertLessEqual(len(save.splitlines()[-1]),400);self.assertEqual(b.load(save),t);self.assertEqual(len(b.outcomes(t)),160)
