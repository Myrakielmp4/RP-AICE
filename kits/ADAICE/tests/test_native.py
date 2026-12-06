import unittest,subprocess,sys,json,tempfile
from pathlib import Path
from native import validate_cards,validate_scenario,strict_load
from review_metrics import scorecard
ROOT=Path(__file__).resolve().parents[1]
class NativeTests(unittest.TestCase):
 def cards(self):return [{'keys':'Archive','value':'The Archive closes at dusk.','type':'location','useForCharacterCreation':False}]
 def test_valid(self):self.assertEqual(validate_cards(self.cards()),self.cards())
 def test_reject_unsafe(self):
  c=self.cards()[0]
  for cards in ([],[c,c],[dict(c,unknown=True)],[dict(c,useForCharacterCreation=0)],[dict(c,keys='Archive,')]):
   with self.assertRaises(ValueError):validate_cards(cards)
 def test_duplicate_json(self):
  with self.assertRaises(ValueError):strict_load('{"keys":"A","keys":"B"}')
 def test_scenario_distinct(self):
  s=dict(title='Archive',public_description='',opening='The bell rings.',ai_instructions='',plot_essentials='',authors_note='',story_cards=[]);self.assertEqual(validate_scenario(s),s)
  with self.assertRaises(ValueError):validate_cards(s)
  with self.assertRaises(ValueError):validate_scenario(dict(s,script='code'))
 def test_score_coverage(self):self.assertEqual(scorecard('bot',{'compliance':'partial'},[])['reviewed_coverage'],20)
 def test_cli_no_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'fields.json';o=Path(t)/'cards.json';f.write_text(json.dumps(self.cards()));cmd=[sys.executable,str(ROOT/'tool.py'),'build',str(f),'--output',str(o)];self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text()),self.cards());self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

class StoryCardCapTests(unittest.TestCase):
 def cards(self, n, start=0):
  return [{'keys':f'Location {i}', 'value':f'Location {i} has its own history.', 'title':f'Location {i}'} for i in range(start,start+n)]
 def test_limit_exact_preserves_all_cards(self):
  cards=self.cards(5000);self.assertEqual(validate_cards(cards),cards)
 def test_limit_overflow(self):
  cards=self.cards(5001)
  with self.assertRaisesRegex(ValueError,'5000'):validate_cards(cards)
  self.assertEqual(len(cards),5001)
 def test_scenario_overflow(self):
  s=dict(title='Archive',public_description='',opening='The bell rings.',ai_instructions='',plot_essentials='',authors_note='',story_cards=self.cards(5001))
  with self.assertRaisesRegex(ValueError,'5000'):validate_scenario(s)
 def test_merge_overflow(self):
  from advanced import plan_merge
  with self.assertRaisesRegex(ValueError,'5000'):plan_merge(self.cards(5000),self.cards(1,5000))
 def test_build_rejects_without_output(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'source.json';o=Path(t)/'cards.json';f.write_text(json.dumps(self.cards(5001)))
   original=f.read_bytes();r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'build',str(f),'--output',str(o)],capture_output=True,text=True)
   self.assertNotEqual(r.returncode,0);self.assertIn('5000',r.stdout);self.assertFalse(o.exists());self.assertEqual(f.read_bytes(),original)
