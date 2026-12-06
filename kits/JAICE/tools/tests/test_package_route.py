import json, hashlib, unittest
from pathlib import Path
from final_package import audit
ROOT=Path(__file__).resolve().parents[2]
def encode(obj):return json.dumps(obj,ensure_ascii=False).encode('utf-8')
def row(b,fmt='json',checks=()):return {'format':fmt,'sha256':hashlib.sha256(b).hexdigest(),'checks':list(checks),'forbidden':[]}
def plan(rows,links=()):return {'complete':True,'files':rows,'links':list(links),'unresolved':[]}
class RoutePackageTest(unittest.TestCase):
    def test_numbered_openers_and_script(self):
        from JAICE_CORE.bot_folders import get_templates,parse_options
        template=get_templates('bot.single')
        expected=dict(template);expected['01_Options.txt']+='- mechanics.js\n'
        self.assertEqual(parse_options(expected['01_Options.txt'])['linked_scripts'],['mechanics.js'])
        files={p:v.encode() for p,v in expected.items()};files['mechanics.js']=b'// synthetic script fixture';files['07_Avatar.png']=(ROOT/'templates/bots/single/07_Avatar.png').read_bytes()
        p=plan({k:row(v,'binary' if k.endswith('.png') else 'text') for k,v in files.items()},[['01_Options.txt','mechanics.js']])
        self.assertEqual(audit(files,p)['status'],'matched_declared_package')
        del files['05_First_messages/02_Alternative.md'];del files['mechanics.js']
        self.assertEqual({f['code'] for f in audit(files,p)['findings']},{'missing_file','missing_dependency'})
