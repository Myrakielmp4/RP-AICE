import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[2]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_companion_opening_and_lore_dependency(self):
        from SPAICE_CORE.native import audit as native_audit
        obj=json.loads((ROOT/'templates/companions/single.draft.json').read_text())
        obj['starting_scenarios'].append({'title':'At dusk','message':'A bell rings.','portrait_id':None})
        self.assertTrue(native_audit(obj)['structure_ok'])
        data=encode(obj);lore=encode({'name':'Synthetic lore'})
        p=plan({'companion.json':row(data,checks=[{'pointer':'/starting_scenarios','op':'count','value':2}]),'lore.json':row(lore)},[['companion.json','lore.json']])
        self.assertEqual(audit({'companion.json':data,'lore.json':lore},p)['status'],'matched_declared_package')
        obj['starting_scenarios'].pop();self.assertTrue(native_audit(obj)['structure_ok']);data=encode(obj);p['files']['companion.json']['sha256']=row(data)['sha256']
        self.assertEqual({f['code'] for f in audit({'companion.json':data},p)['findings']},{'field_check_failed','missing_file','missing_dependency'})
