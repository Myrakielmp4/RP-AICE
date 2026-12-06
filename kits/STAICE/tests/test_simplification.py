import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from STAICE_CORE.native import inspect, card, world
from STAICE_CORE.automation import build_qr
from STAICE_CORE.batch import audit_batch
from STAICE_CORE.pngcard import embed
from test_core import png
from test_prompts import preset
from test_batch import item

ROOT=Path(__file__).resolve().parents[1]

def cli(path):
    p=subprocess.run([sys.executable,str(ROOT/'staice.py'),'inspect',str(path)],capture_output=True,text=True)
    return p.returncode,json.loads(p.stdout)

class SimplificationTests(unittest.TestCase):
    def test_preset_common_inspect(self):
        data=preset(); data['proxy_password']='PRIVATE_SECRET'
        r=inspect(data)
        self.assertEqual(r['kind'],'chat-preset');self.assertTrue(r['valid'])
        self.assertNotIn('PRIVATE_SECRET',json.dumps(r))
        self.assertTrue(any(f['level']=='warning' and f.get('code')=='connection_fields' for f in r['findings']))
    def test_invalid_preset_common_inspect(self):
        r=inspect({'prompts':[],'prompt_order':[]})
        self.assertEqual(r['kind'],'chat-preset');self.assertFalse(r['valid'])
    def test_ambiguous_shape_rejected(self):
        r=inspect({'entries':{},'qrList':[],'version':2})
        self.assertEqual(r['kind'],'unknown');self.assertFalse(r['valid'])
    def test_explicit_card_metadata_preserved(self):
        c=card({'name':'test'});c['qrList']=[]
        self.assertEqual(inspect(c)['kind'],'card-v2');self.assertTrue(inspect(c)['valid'])
    def test_cli_png(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'card.png';p.write_bytes(embed(png(),card({'name':'Test'})))
            original=p.read_bytes();code,r=cli(p)
            self.assertEqual(code,0);self.assertEqual(r['kind'],'card-v2');self.assertEqual(p.read_bytes(),original)
    def test_cli_png_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'card.png';p.write_bytes(b'bad')
            r=subprocess.run([sys.executable,str(ROOT/'staice.py'),'inspect',str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertNotIn('Traceback',r.stderr)
    def test_cli_qr_common_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'qr.json';q=build_qr('Example',[{'label':'Test','message':'/echo hello'}]);p.write_text(json.dumps(q))
            code,r=cli(p);self.assertEqual(code,0);self.assertEqual(r,inspect(q));self.assertEqual(r['kind'],'quick-reply-v2')
    def test_cli_regex_common_report(self):
        with tempfile.TemporaryDirectory() as d:
            q=json.loads((ROOT/'templates/regex/rule.json').read_text());p=Path(d)/'regex.json';p.write_text(json.dumps(q))
            code,r=cli(p);self.assertEqual(code,0);self.assertEqual(r,inspect(q));self.assertEqual(r['kind'],'regex')
    def test_cli_preset(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'preset.json';p.write_text(json.dumps(preset()));code,r=cli(p)
            self.assertEqual(code,0);self.assertEqual(r['kind'],'chat-preset')
    def test_reverse_dependency_chain(self):
        rows=[item(str(i),requires=[str(i+1)],target_name=f'Card {i}') for i in range(120)]
        rows.append(item('120',requires=['missing'],target_name='Last'))
        result=audit_batch({'items':rows});self.assertEqual(result['counts']['blocked'],121)
        self.assertIn('blocked_dependency',result['items'][0]['issues'])
    def test_dependency_cycle_with_blocker(self):
        r=audit_batch({'items':[item('a',requires=['b']),item('b',requires=['a','missing']),item('c',requires=['a'])]})
        self.assertEqual(r['counts']['blocked'],3)
    def test_dependency_cycle_without_blocker(self):
        r=audit_batch({'items':[item('a',requires=['b']),item('b',requires=['a'])]})
        self.assertTrue(r['valid']);self.assertEqual(r['counts']['blocked'],0)
