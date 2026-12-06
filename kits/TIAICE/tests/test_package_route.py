import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[1]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_editor_field_required_by_brief(self):
        from native import validate_draft
        obj=json.loads((ROOT/'templates/character.editor.json').read_text());obj['sections']['classification']='Explicit synthetic review.'
        validate_draft(obj);data=encode(obj);p=plan({'editor.json':row(data,checks=[{'pointer':'/sections/classification','op':'nonblank'}])})
        self.assertEqual(audit({'editor.json':data},p)['status'],'matched_declared_package')
        del obj['sections']['classification'];validate_draft(obj);data=encode(obj);p['files']['editor.json']['sha256']=row(data)['sha256'];self.assertEqual(audit({'editor.json':data},p)['findings'][0]['code'],'missing_field')
