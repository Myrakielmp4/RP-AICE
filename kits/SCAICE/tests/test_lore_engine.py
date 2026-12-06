import unittest, copy, json, subprocess, sys, tempfile
from pathlib import Path
from native import new_draft
from lore_engine import audit_lore, simulate, audit_bundle, review_character

def book(*entries):
 return new_draft('spicychat','lorebook',{'title':'World','activation_plan':'Test','entries':[{'name':n,'keywords':k,'content':c} for n,k,c in entries]})
def msg(*texts):return [{'role':'user' if i%2==0 else 'assistant','text':t} for i,t in enumerate(texts)]
def request(b, texts, **kw):return dict(lorebook=b,messages=msg(*texts),character_name='Ada',user_name='Lee',**kw)
class LoreEngineTests(unittest.TestCase):
 def test_window_and_no_recursion(self):
  b=book(('Port',['port'],'The tower'),('Tower',['tower'],'Stone'))
  r=simulate(request(b,['port','x','x','x','x']));self.assertEqual(r['turns'][0]['candidates'],[0]);self.assertEqual(r['turns'][-1]['candidates'],[])
  self.assertNotIn(1,r['turns'][0]['candidates'])
 def test_phrase_boundary_and_wildcards(self):
  b=book(('A',['coffee shop'],'A'),('B',['*book'],'B'),('C',['home*'],'C'),('D',['port'],'D'))
  r=simulate(request(b,['coffee in a shop, notebook, homemade, transport']));self.assertEqual(r['turns'][0]['candidates'],[1,2])
  r=simulate(request(b,['Coffee shop and port']));self.assertEqual(r['turns'][0]['candidates'],[0,3])
 def test_macros_shared_keywords_and_assistant_message(self):
  b=book(('A',['{{user}}'],'A'),('B',['{{char}}'],'B'),('C',['lee'],'C'))
  r=simulate(request(b,['nothing','Lee and Ada']));self.assertEqual(r['turns'][-1]['candidates'],[0,1,2])
 def test_budget_and_unknown_order(self):
  b=book(('A',['port'],'A'*40),('B',['port'],'B'*40));r=simulate(request(b,['port'],budget_tokens=12,entry_tokens=[10,10]))['turns'][0]
  self.assertEqual(r['candidate_tokens'],20);self.assertEqual(r['selected_model'],[0]);self.assertEqual(r['omitted_model'],[1]);self.assertTrue(r['over_budget']);self.assertFalse(r['native_verified'])
 def test_budget_unknown_without_token_counts(self):
  r=simulate(request(book(('A',['x'],'text')),['x'],budget_tokens=10))['turns'][0];self.assertIsNone(r['over_budget']);self.assertIsNone(r['selected_model'])
 def test_explicit_case_sensitive_policy(self):
  r=simulate(request(book(('A',['PORT'],'text')),['port'],case_sensitive=True));self.assertEqual(r['turns'][0]['candidates'],[])
 def test_unsupported_patterns(self):
  for key in ('*','a*b','*a*','{{other}}'):
   b=book(('A',[key],'text'));self.assertTrue(audit_lore(b)['blocking']);
   with self.assertRaises(ValueError):simulate(request(b,['a']))
 def test_audit_collisions_and_duplicates(self):
  b=book(('A',['port'],'same'),('B',['PORT'],'same'),('C',['port*'],'other'));r=audit_lore(b);self.assertIn('duplicate-content',{x['code'] for x in r['findings']});self.assertIn('shared-key',{x['code'] for x in r['findings']});self.assertIn('overlap-witness',{x['code'] for x in r['findings']})
 def test_expected_regression_cases(self):
  b=book(('A',['port'],'text'));r=simulate(request(b,['port','nothing'],expected=[{'at':0,'candidates':[0]},{'at':1,'candidates':[]}]))
  self.assertFalse(r['passed']);self.assertEqual(r['checks'][1]['actual'],[0])
 def test_bad_request(self):
  b=book(('A',['port'],'text'))
  for kw in ({'entry_tokens':[True]},{'entry_tokens':[1,2]},{'budget_tokens':0},{'case_sensitive':'false'},{'expected':[{'at':1,'candidates':[0]}]}):
   with self.assertRaises(ValueError):simulate(request(b,['port'],**kw))
 def test_bundle_visibility_opening_and_attachment(self):
  d=new_draft('spicychat','character',{'title':'Ada','description':'Archivist','openings':['A','B']});b=book(('A',['port'],'text'))
  r=audit_bundle({'character':d,'lorebooks':[b,b],'visibility':'public','selected_opening':3});self.assertTrue(r['blocking']);self.assertTrue({'attachment-count','visibility','opening-index'}<={x['code'] for x in r['findings']})
 def test_character_flags_not_semantic_certification(self):
  d=new_draft('spicychat','character',{'title':'Ada','description':'Archivist','openings':['You decide to leave.','You decide to leave.']});r=review_character(d);self.assertFalse(r['native_verified']);self.assertIn('duplicate-opening',{x['code'] for x in r['findings']});self.assertIn('agency-review',{x['code'] for x in r['findings']});self.assertTrue(r['semantic_review_required'])
 def test_cli_failed_case_exit(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'req.json';f.write_text(json.dumps(request(book(('A',['x'],'text')),['x'],expected=[{'at':0,'candidates':[]}])));r=subprocess.run([sys.executable,'tool.py','simulate',str(f)],capture_output=True,text=True);self.assertEqual(r.returncode,2,r.stdout+r.stderr);self.assertFalse(json.loads(r.stdout)['passed'])

 def test_macro_agency_flag_and_work_bound(self):
  d=new_draft('spicychat','character',{'title':'Ada','description':'Archivist','openings':['{{user}} decides to leave.']});self.assertIn('agency-review',{x['code'] for x in review_character(d)['findings']})
  b=book(*[(str(i),['keyword'+str(i)],'text') for i in range(600)])
  with self.assertRaises(ValueError):simulate(request(b,['x'*100000]))


class LoreContextReviewTests(unittest.TestCase):
 def test_exact_and_normalized_body_diagnostics(self):
  b=book(('A',['port'],'US'),('B',['gate'],'us'),('C',['storm'],'US'))
  r=audit_lore(b);self.assertEqual([x['entries'] for x in r['findings'] if x['code']=='duplicate-content'],[[0,2]])
  self.assertEqual([x['entries'] for x in r['findings'] if x['code']=='normalized-content-match'],[[0,1,2]])
 def test_openings_and_fixed_scope_distinction(self):
  d=new_draft('spicychat','character',{'title':'Ada','description':'US','openings':['Go.','go.']})
  r=audit_bundle({'character':d,'lorebooks':[book(('A',['x'],'us'))],'visibility':'private','selected_opening':0})
  codes={x['code'] for x in r['findings']};self.assertNotIn('duplicate-opening',codes);self.assertIn('normalized-opening-match',codes);self.assertNotIn('core-lore-duplicate',codes);self.assertIn('core-lore-normalized-match',codes)
 def test_inventory_and_selection_unknown(self):
  b=book(('A',['port'],'é'),('B',['gate'],'水'))
  r=simulate(request(b,['port']));self.assertEqual(r['context_inventory']['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5,'body_utf16_units':2})
  v=r['turns'][0]['context_volume'];self.assertEqual(v['candidates']['entries'],1);self.assertEqual(v['untriggered']['entries'],1);self.assertIsNone(v['selected']);self.assertIsNone(v['omitted'])
 def test_budget_inventory_and_zero_cost(self):
  b=book(('A',['port'],'é'),('B',['port'],'水'))
  r=simulate(request(b,['port'],budget_tokens=2,entry_tokens=[0,3]));v=r['turns'][0]['context_volume']
  self.assertEqual(v['selected']['entries'],1);self.assertEqual(v['omitted']['entries'],1);self.assertEqual(r['zero_cost_entries'],[0]);self.assertFalse(r['complete_prompt_budget'])
