import copy, unittest
from VFAICE_CORE.lorebook_workflow import review_lorebook, compare_lorebook, probe_lorebook

def entry(title='Library', content='Opens at dawn.', **kw):
 return dict(title=title,content=content,activation='auto',keys=['library'],**kw)
def book(*entries,**kw):
 return dict(schema='vflip_lorebook_v1',schema_version=1,name='Example',entries=list(entries),**kw)
def codes(r):return {x['code'] for x in r['findings']}
class LorebookTests(unittest.TestCase):
 def test_valid(self):self.assertEqual(review_lorebook(book(entry()))['status'],'reviewable')
 def test_foreign(self):self.assertEqual(review_lorebook({'schema':'other'})['status'],'blocked')
 def test_invalid(self):self.assertEqual(review_lorebook(book(entry(probability=True)))['status'],'blocked')
 def test_empty(self):self.assertIn('empty_content',codes(review_lorebook(book(entry(content=' ')))))
 def test_duplicate_content(self):self.assertIn('duplicate_content',codes(review_lorebook(book(entry(),entry('Other')))))
 def test_duplicate_identity(self):self.assertIn('duplicate_entry_identity',codes(review_lorebook(book(entry(),entry(content='Other')))))
 def test_blank_keys(self):self.assertIn('blank_key',codes(review_lorebook(book({**entry(),'keys':[' ']}))))
 def test_duplicate_keys(self):self.assertIn('duplicate_key',codes(review_lorebook(book({**entry(),'keys':['library','library']}))))
 def test_shared_keys(self):self.assertIn('shared_key',codes(review_lorebook(book(entry(),entry('Other','Different')))))
 def test_case_distinction(self):self.assertNotIn('duplicate_key',codes(review_lorebook(book({**entry(caseSensitive=True),'keys':['A','a']}))))
 def test_case_insensitive(self):self.assertIn('duplicate_key',codes(review_lorebook(book({**entry(caseSensitive=False),'keys':['A','a']}))))
 def test_message_range(self):self.assertIn('message_range',codes(review_lorebook(book(entry(minMessages=5,maxMessages=2)))))
 def test_secondary_conflict(self):self.assertIn('secondary_conflict',codes(review_lorebook(book(entry(secondary={'all':['x'],'none':['x']})))))
 def test_regex_unverified(self):self.assertIn('regex_unverified',codes(review_lorebook(book(entry(useRegex=True)))))
 def test_write_code(self):self.assertIn('write_code_candidate',codes(review_lorebook(book(entry(content='```js\nfunction run(context) {}\n```')))))
 def test_disabled_counts(self):self.assertEqual(review_lorebook(book(entry(enabled=False)))['lorebook_summary']['enabled_explicit_false'],1)
 def test_total_chars(self):self.assertEqual(review_lorebook(book(entry(content='😀')))['lorebook_summary']['content_utf16_units'],2)
 def test_over_limit(self):self.assertIn('write_counter_candidate',codes(review_lorebook(book(entry(content='a'*1000001)))))
 def test_immutable(self):
  b=book(entry());old=copy.deepcopy(b);review_lorebook(b);self.assertEqual(b,old)
 def test_compare_removal(self):self.assertIn('entry_removed',codes(compare_lorebook(book(entry()),book())))
 def test_compare_reorder(self):self.assertIn('entry_reordered',codes(compare_lorebook(book(entry(),entry('Other')),book(entry('Other'),entry()))))
 def test_compare_metadata(self):self.assertIn('field_removed',codes(compare_lorebook(book(entry(extra=3)),book(entry()))))
 def test_compare_ambiguous(self):self.assertIn('ambiguous_entry_identity',codes(compare_lorebook(book(entry(),entry()),book(entry()))))
 def test_probe_literal(self):
  r=probe_lorebook(book(entry()),'The library opens.');self.assertEqual(r['literal_candidates'],[0]);self.assertFalse(r['native_validated'])
 def test_probe_regex_skipped(self):self.assertEqual(probe_lorebook(book(entry(useRegex=True)),'library')['not_evaluated'],[0])
 def test_probe_disabled(self):self.assertEqual(probe_lorebook(book(entry(enabled=False)),'library')['literal_candidates'],[])
 def test_probe_whole_word(self):self.assertEqual(probe_lorebook(book(entry(matchWholeWords=True)),'librarycard')['literal_candidates'],[])
 def test_probe_case_sensitive(self):self.assertEqual(probe_lorebook(book(entry(caseSensitive=True)),'Library')['literal_candidates'],[])
 def test_probe_bad_input(self):self.assertEqual(probe_lorebook(book(entry()),None)['status'],'blocked')
 def test_cli_probe(self):
  import subprocess,sys,json
  p=subprocess.run([sys.executable,'vfaice.py','probe-lorebook','templates/requests/lorebook_probe.json.example'],capture_output=True,text=True)
  self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['literal_candidates'],[0])
 def test_probe_escapes_literal_regex_chars(self):
  self.assertEqual(probe_lorebook(book({**entry(),'keys':['a.b']}),'axb')['literal_candidates'],[])
 def test_compare_change_type(self):self.assertIn('field_type_changed',codes(compare_lorebook(book(entry(extra=1)),book(entry(extra=True)))))
 def test_compare_no_mutation(self):
  a,b=book(entry()),book(entry(content='Different'));old=copy.deepcopy((a,b));compare_lorebook(a,b);self.assertEqual((a,b),old)
