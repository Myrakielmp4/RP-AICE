import unittest
from SPAICE_CORE.originality import inspect_titles, visible_sections, review_names
class Originality(unittest.TestCase):
 def test_static_html(self):
  h,t=visible_sections('<h2>BOSS : Alice</h2><p>Hello <b>world</b></p><script>SECRET</script><style>HIDDEN</style><h3>Bob</h3>')
  self.assertEqual(h,['BOSS : Alice','Bob']);self.assertNotIn('SECRET',t);self.assertNotIn('HIDDEN',t)
 def test_normalized_name(self):self.assertEqual(inspect_titles(['BOSS : Éloïse'],['Eloise'])[0]['kind'],'normalized')
 def test_source_prefix(self):self.assertEqual(inspect_titles(['Lady Kira'],['Kira'])[0]['kind'],'embedded')
 def test_long_phrase(self):
  a=review_names(['Original'],['Other'],['An entirely original sequence of eight distinct tokens appears here'], 'An entirely original sequence of eight distinct tokens appears here')
  self.assertEqual(a['description_overlap_ids'],[0]);self.assertEqual(a['title_matches'],[])
 def test_short_shared_words(self):self.assertEqual(inspect_titles(['Slime colony'],['Colony of Dawn']),[])
