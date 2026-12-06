import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[1]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_existing_conversion_openings(self):
        from bridge_core.editor_targets import plan_editor
        req=json.loads((ROOT/'templates/editor-tipsy.request.json').read_text());out=plan_editor(req)['draft']
        self.assertEqual(len(out['sections']['openings']),2)
        data=encode(out);p=plan({'editor.json':row(data,checks=[{'pointer':'/sections/openings','op':'equals','value':[req['source']['data']['first_mes']]+req['source']['data']['alternate_greetings']}])})
        self.assertEqual(audit({'editor.json':data},p)['status'],'matched_declared_package')
        out['sections']['openings'].pop();data=encode(out);p['files']['editor.json']['sha256']=row(data)['sha256'];self.assertEqual(audit({'editor.json':data},p)['findings'][0]['code'],'field_check_failed')
