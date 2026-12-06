import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[1]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_embedded_book_entry(self):
        from STAICE_CORE.native import inspect
        obj=json.loads((ROOT/'templates/cards/card-v2-embedded.json').read_text())
        self.assertTrue(inspect(obj)['valid'])
        data=encode(obj);p=plan({'card.json':row(data,checks=[{'pointer':'/data/character_book/entries','op':'count','value':1}])})
        self.assertEqual(audit({'card.json':data},p)['status'],'matched_declared_package')
        obj['data']['character_book']['entries']=[];data=encode(obj);p['files']['card.json']['sha256']=row(data)['sha256'];self.assertEqual(audit({'card.json':data},p)['findings'][0]['code'],'field_check_failed')
