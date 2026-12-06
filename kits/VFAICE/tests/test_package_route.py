import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[1]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_source_defined_section(self):
        from VFAICE_CORE.native import audit_native
        obj=json.loads((ROOT/'templates/native/character.json.example').read_text());obj['avatar']['definitionSections']['voice']='Dry humor.'
        self.assertEqual(audit_native(obj)['status'],'reviewable')
        data=encode(obj);p=plan({'character.json':row(data,checks=[{'pointer':'/avatar/definitionSections/voice','op':'equals','value':'Dry humor.'}])})
        self.assertEqual(audit({'character.json':data},p)['status'],'matched_declared_package')
        del obj['avatar']['definitionSections']['voice'];self.assertEqual(audit_native(obj)['status'],'reviewable')
        data=encode(obj);p['files']['character.json']['sha256']=row(data)['sha256'];self.assertEqual(audit({'character.json':data},p)['findings'][0]['code'],'missing_field')
