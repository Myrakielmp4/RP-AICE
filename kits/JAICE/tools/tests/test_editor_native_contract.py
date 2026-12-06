import json,unittest,uuid
from pathlib import Path
from JAICE_CORE.audit import analyze_text
ROOT=Path(__file__).resolve().parents[2]
# Directly supplied by user from JanitorAI JSON editor, 2026-12-02.
NATIVE={'category':'general','content':'Example lore','enabled':True,'id':'45f8b58a-9404-4795-90c4-31ac4ba7e9d8','key':[],'keysRaw':'','minMessages':0,'priority':1,'probability':100,'insertion_order':100,'keywordsRaw':''}
def audit(data):
 return analyze_text('example.json',json.dumps(data),janitor_lorebook=True)['findings']
class NativeEditorContract(unittest.TestCase):
 def test_no_envelope_even_when_all_fields_valid(self):
  self.assertTrue(any(f['rule']=='LOREBOOK_NATIVE_ROOT' for f in audit({'entries':{'0':NATIVE}})))
 def test_native_user_sample(self):
  self.assertFalse(any(f['severity']=='blocking' for f in audit([NATIVE])))
 def test_all_native_editor_fields_required(self):
  for field in ('category','enabled','keysRaw','minMessages','priority','probability','insertion_order','keywordsRaw'):
   with self.subTest(field=field):
    e=dict(NATIVE);del e[field]
    self.assertTrue(any(f['severity']=='blocking' for f in audit([e])))
 def test_incorrect_native_field_types(self):
  for field,value in [('category',None),('enabled',1),('keysRaw',[]),('minMessages',-1),('priority','1'),('probability',101),('insertion_order','100'),('keywordsRaw',[]),('id',0)]:
   with self.subTest(field=field):
    self.assertTrue(any(f['severity']=='blocking' for f in audit([{**NATIVE,field:value}])))
 def test_blank_active_content(self):
  self.assertTrue(any(f['severity']=='blocking' for f in audit([{**NATIVE,'content':''}])))
 def test_template_matches_user_sample(self):
  a=json.loads((ROOT/'templates/lorebooks/static-reference.json').read_text());self.assertIsInstance(a,list);self.assertEqual(set(a[0]),set(NATIVE));self.assertFalse(a[0]['enabled']);self.assertEqual(a[0]['category'],'general')
if __name__=='__main__':unittest.main()
