import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[1]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_manual_field_delivery(self):
        # The local worksheet defines the requested field; file split is an editorial choice.
        self.assertIn('## '+'Personality / character core',(ROOT/'templates/CONTENT_WORKSHEET.md').read_text())
        files={'name.txt':b'Mara','requested-field.txt':b'The chart room opens.'}
        p=plan({k:row(v,'text') for k,v in files.items()})
        self.assertEqual(audit(files,p)['status'],'matched_declared_package')
        del files['requested-field.txt']
        self.assertEqual(audit(files,p)['findings'][0]['code'],'missing_file')
