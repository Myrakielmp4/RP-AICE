import unittest
from bridge_core.portable_targets import plan_portable, build_portable
from bridge_core.portable_contract import create

TARGETS=('talemate','scyllachat','tavernai')
class Wave8(unittest.TestCase):
    def source(self):
        return create(dict(name='Ada',description='Archivist',first_mes='A bell rings.',alternate_greetings=['A door opens.'],system_prompt='Preserve player agency.',tags=['mystery']))
    def request(self,target,source=None):
        s=source or self.source();p=plan_portable(dict(target=target,source=s))
        return dict(target=target,source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']})
    def test_exact_v2_relay(self):
        for t in TARGETS:
            with self.subTest(target=t):
                r=self.request(t);b=build_portable(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload'],r['source']);self.assertFalse(b['native_verified'])
    def test_target_review_not_reusable(self):
        r=self.request('talemate');r['target']='scyllachat';self.assertFalse(build_portable(r)['ready'])
    def test_modified_source_rejected(self):
        r=self.request('tavernai');r['source']['data']['description']='Modified';self.assertFalse(build_portable(r)['ready'])
    def test_foreign_sources(self):
        from test_conversion import vflip
        from test_reverse03 import source
        for t in TARGETS:
            for s in (vflip(),source()):
                p=plan_portable(dict(target=t,source=s));r=self.request(t,s);r['data']=p['draft'];b=build_portable(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload']['data'],p['draft'])
    def test_unsupported_active_extensions_not_dropped(self):
        for t in TARGETS:
            s=self.source();s['data']['extensions']={'talemate':{'customScripts':[]}}
            with self.assertRaises(ValueError):plan_portable(dict(target=t,source=s))
    def test_target_specific_review(self):
        for t,word in [('talemate','episodes'),('scyllachat','lua'),('tavernai','legacy')]:
            p=plan_portable(dict(target=t,source=self.source()));self.assertIn(word,p['review'][-1]['reason'].lower())
    def test_cli_target(self):
        import tempfile,subprocess,sys,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'request.json';o=Path(d)/'card.json';a.write_text(json.dumps(self.request('scyllachat')))
            b=subprocess.run([sys.executable,'bridge.py','build-portable-character',str(a),'--output',str(o)],capture_output=True,text=True);self.assertEqual(b.returncode,0,b.stdout+b.stderr);self.assertEqual(json.loads(o.read_text()),self.source())

    def test_release_version(self):
        import subprocess,sys,json
        r=subprocess.run([sys.executable,'bridge.py','version'],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['version'],__import__('pathlib').Path(__file__).resolve().parents[1].joinpath('README.md').read_text(encoding='utf-8').splitlines()[0].split()[2])
