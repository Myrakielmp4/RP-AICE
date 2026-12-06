import unittest,subprocess,sys,json,tempfile
from pathlib import Path
from native import create,validate,strict_load
from review_metrics import scorecard
ROOT=Path(__file__).resolve().parents[1]
class NativeTests(unittest.TestCase):
 def test_valid(self):
  c=create({'name':'Mara','description':'Cartographer','first_mes':'The harbor bell rings.','alternate_greetings':['The door opens.']});self.assertEqual(validate(c),c)
 def test_reject_unsupported(self):
  for extra in ({'extensions':{'unknown':True}},{'character_book':{}},{'tags':[1]}):
   with self.assertRaises(ValueError):create(dict(name='Mara',description='Cartographer',first_mes='Hello',**extra))
 def test_empty_core_and_opening(self):
  for f in ({'name':'A','first_mes':'Hello'},{'name':'A','description':'A cartographer'}):
   with self.assertRaises(ValueError):create(f)
 def test_duplicate_json(self):
  with self.assertRaises(ValueError):strict_load('{"name":"A","name":"B"}')
 def test_score_coverage(self):
  r=scorecard('bot',{'compliance':'partial'},[]);self.assertEqual(r['reviewed_coverage'],20);self.assertEqual(r['full_coverage'],0)
 def test_cli_no_overwrite_and_roundtrip(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'fields.json';o=Path(t)/'card.json';f.write_text(json.dumps({'name':'A','description':'Cartographer','first_mes':'Hello'}));cmd=[sys.executable,str(ROOT/'tool.py'),'build',str(f),'--output',str(o)];self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);r=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(o)],capture_output=True,text=True);self.assertEqual(r.returncode,0);self.assertFalse(json.loads(r.stdout)['native_verified'])

class RinContextInventoryTests(unittest.TestCase):
 def card(self,**extra):
  return create({'name':'Neris','description':'Café ⚓','personality':'Calm','scenario':'Harbor','first_mes':'Start A','alternate_greetings':['Start B longer'],'mes_example':'Voice','creator_notes':'Private','tags':['sea'],**extra})
 def inventory(self,c):
  from native import context_inventory
  return context_inventory(c)
 def test_stored_permanent_candidates_exclude_examples_and_metadata(self):
  r=self.inventory(self.card())
  self.assertEqual(r['groups']['permanent_candidates'],{'characters':21,'utf8_bytes':24})
  self.assertEqual(r['groups']['dialogue_examples'],{'characters':5,'utf8_bytes':5})
  self.assertEqual(r['groups']['metadata'],{'characters':10,'utf8_bytes':10})
 def test_openings_are_not_concatenated(self):
  r=self.inventory(self.card())
  self.assertEqual(r['opening_variants'],[{'field':'first_mes','characters':7,'utf8_bytes':7},{'field':'alternate_greetings[0]','characters':14,'utf8_bytes':14}])
  self.assertIsNone(r['selected_opening'])
  self.assertIsNone(r['native_token_count'])
  self.assertFalse(r['native_verified'])
 def test_duplicate_candidates_are_not_removed(self):
  c=self.card(personality='Café ⚓',scenario='  CAFÉ ⚓ ')
  before=json.dumps(c,ensure_ascii=False)
  r=self.inventory(c)
  self.assertIn(['description','personality'],r['exact_duplicates'])
  self.assertIn(['description','personality','scenario'],r['normalized_matches'])
  self.assertEqual(json.dumps(c,ensure_ascii=False),before)
 def test_stored_text_total(self):
  c=self.card()
  r=self.inventory(c)
  values=[v for raw in c['data'].values() for v in (raw if isinstance(raw,list) else [raw]) if isinstance(v,str)]
  self.assertEqual(r['stored_text'],{'characters':sum(map(len,values)),'utf8_bytes':sum(len(v.encode('utf-8')) for v in values)})
 def test_native_scope_is_unknown(self):
  r=self.inventory(self.card())
  self.assertIsNone(r['native_context_limit'])
  self.assertIsNone(r['native_token_count'])
  self.assertFalse(r['native_verified'])
 def test_unrecognized_extensions_remain_rejected(self):
  c=self.card();c['data']['extensions']={'unknown':True}
  with self.assertRaises(ValueError):self.inventory(c)
 def test_cli_retains_legacy_fields(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'card.json';f.write_text(json.dumps(self.card()),encoding='utf-8')
   result=subprocess.run([sys.executable,str(ROOT/'tool.py'),'audit',str(f)],capture_output=True,text=True)
   self.assertEqual(result.returncode,0)
   r=json.loads(result.stdout)
   self.assertEqual(r['openings'],2)
   self.assertIn('estimated_core_tokens',r)
   self.assertEqual(r['context_inventory']['groups']['permanent_candidates']['utf8_bytes'],24)
