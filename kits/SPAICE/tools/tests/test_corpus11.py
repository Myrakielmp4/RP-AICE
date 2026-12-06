import json, tempfile, unittest, zipfile
from pathlib import Path
from SPAICE_CORE.native import strict_load, audit
from SPAICE_CORE.corpus import audit_archives, plan_candidate

class CorpusTests(unittest.TestCase):
    def test_overflow_is_rejected(self):
        with self.assertRaises(ValueError): strict_load('{"x":1e999}')
    def test_zip_manifest_reports_missing_and_duplicate_without_extracting(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for name in ('a.zip','b.zip'):
                with zipfile.ZipFile(root/name,'w') as z: z.writestr('x.json','{}')
            r=audit_archives(root,{'archives':['a.zip','b.zip'],'members':['x.json','missing.json']})
            self.assertEqual([x['status'] for x in r['records']],['ambiguous','missing'])
    def test_archive_audit_retains_unknown_shapes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with zipfile.ZipFile(root/'a.zip','w') as z:z.writestr('x.json','{}')
            r=audit_archives(root,{'archives':['a.zip'],'members':['x.json']})
            self.assertEqual(r['records'][0]['status'],'blocked')
    def test_manifest_path_validation(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):audit_archives(td,{'archives':['../a.zip'],'members':['x.json']})
    def test_new_candidate_preserves_opener_and_requires_explicit_lock_policy(self):
        d={'card':'x','locked_starting_message':'Hello','starting_scenarios':[{'message':'Hello'}]}
        r=plan_candidate(d,{})
        self.assertFalse(r['edits'])
        r=plan_candidate(d,{'locked_starting_message':False})
        self.assertEqual(r['edits'][0]['new'],False)
        self.assertEqual(d['locked_starting_message'],'Hello')
    def test_nonduplicate_lock_text_not_discarded(self):
        d={'card':'x','locked_starting_message':'Different','starting_scenarios':[{'message':'Hello'}]}
        self.assertFalse(plan_candidate(d,{'locked_starting_message':False})['edits'])
    def test_case_duplicate_chapter_id(self):
        uid='ab123456-1234-4123-8123-123456789abc'
        r=audit({'name':'x','content':[{'id':uid,'title':'a','text':'a'},{'id':uid.upper(),'title':'b','text':'b'}]})
        self.assertIn('DUPLICATE_CHAPTER_ID',[f['rule'] for f in r['findings']])
    def test_tag_plan_only_explicit_mapping(self):
        d={'card':'x','tags':['Female','fandom']}
        r=plan_candidate(d,{'tag_map':{'Female':'female'}})
        self.assertEqual(r['edits'][0]['new'],['female','fandom'])
        self.assertIn('fandom',r['unresolved_tags'])
    def test_no_auto_classification(self):
        r=plan_candidate({'name':'x','content':[],'nsfw':True},{})
        self.assertFalse(any(e['path']==['very_nsfw'] for e in r['edits']))
    def test_narrative_findings_have_locations_in_archive_report(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            d={'name':'Test','card':'test','starting_scenarios':[{'title':'First','message':'You walk into the room.'}]}
            with zipfile.ZipFile(root/'a.zip','w') as z:z.writestr('x.json',json.dumps(d))
            r=audit_archives(root,{'archives':['a.zip'],'members':['x.json']})
            self.assertEqual(r['records'][0]['status'],'blocked')
            self.assertTrue(any(f['rule']=='AGENCY_FORCED_ACTION' and f['location']!='$' for f in r['records'][0]['findings']))
