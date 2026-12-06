import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[1]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_required_authoring_field(self):
        # Existing local template, synthetic requirement; not a native import test.
        obj=json.loads((ROOT/'templates'/'character.editor.json').read_text());parent=obj
        for k in '/sections/definition'.split('/')[1:-1]:parent=parent[k]
        key='definition';self.assertIn(key,parent);parent[key]='A reserved navigator who asks rather than assumes.'
        data=encode(obj);p=plan({'draft.json':row(data,checks=[{'pointer':'/sections/definition','op':'equals','value':'A reserved navigator who asks rather than assumes.'}])})
        self.assertEqual(audit({'draft.json':data},p)['status'],'matched_declared_package')
        del parent[key];data=encode(obj);p['files']['draft.json']['sha256']=row(data)['sha256']
        self.assertEqual(audit({'draft.json':data},p)['findings'][0]['code'],'missing_field')
