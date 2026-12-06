import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from bridge_core.portable_targets import plan_portable, build_portable
from bridge_core.portable_contract import create

TARGETS=('tavernstudio','airevival','chartale','errata')
class Wave9(unittest.TestCase):
    def source(self, **kw):
        fields=dict(name='Mara',description='Cartographer',first_mes='The bell rings.',alternate_greetings=['A door opens.'],system_prompt='Preserve player agency.',tags=['mystery'])
        fields.update(kw);return create(fields)
    def request(self,target,source=None):
        s=source or self.source();p=plan_portable(dict(target=target,source=s))
        return dict(target=target,source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']})
    def test_exact_v2_relay(self):
        for t in TARGETS:
            with self.subTest(target=t):
                r=self.request(t);b=build_portable(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload'],r['source']);self.assertFalse(b['native_verified'])
    def test_target_review_not_reusable(self):
        r=self.request('tavernstudio');r['target']='chartale';self.assertFalse(build_portable(r)['ready'])
    def test_foreign_sources(self):
        from test_conversion import vflip
        from test_reverse03 import source
        for t in TARGETS:
            for s in (vflip(),source()):
                p=plan_portable(dict(target=t,source=s));r=self.request(t,s);r['data']=p['draft'];b=build_portable(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload']['data'],p['draft'])
    def test_unsupported_active_extensions_not_dropped(self):
        for t in TARGETS:
            for key, value in [('extensions',{'foreign':{'scripts':[]}}),('character_book',{'entries':[]})]:
                s=self.source();s['data'][key]=value
                with self.assertRaises(ValueError):plan_portable(dict(target=t,source=s))
    def test_target_specific_review(self):
        for t,word in [('tavernstudio','duplicate'),('airevival','persona'),('chartale','world'),('errata','fragment')]:
            p=plan_portable(dict(target=t,source=self.source()));self.assertIn(word,p['review'][-1]['reason'].lower())
    def test_revival_greeting_utf16_boundary(self):
        self.request('airevival',self.source(first_mes='🙂'*2000))
        for s in (self.source(first_mes='🙂'*2001),self.source(alternate_greetings=['a'*4001])):
            with self.assertRaisesRegex(ValueError,'4000'):plan_portable(dict(target='airevival',source=s))
    def test_revival_conservative_prompt_budget(self):
        self.request('airevival',self.source(description='a'*15000,personality='b'*14900))
        with self.assertRaisesRegex(ValueError,'30000'):self.request('airevival',self.source(description='a'*30001))
    def test_chartale_serialized_bytes(self):
        with self.assertRaisesRegex(ValueError,'16000000'):self.request('chartale',self.source(description='é'*8000000))
    def test_errata_name_boundary(self):
        self.request('errata',self.source(name='a'*100))
        with self.assertRaisesRegex(ValueError,'100'):self.request('errata',self.source(name='a'*101))
    def test_post_review_foreign_data_checked(self):
        from test_conversion import vflip
        s=vflip();p=plan_portable(dict(target='airevival',source=s));r=self.request('airevival',s);r['data']=p['draft'];r['data']['first_mes']='x'*4001
        self.assertFalse(build_portable(r)['ready'])
    def test_cli_target(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'request.json';o=Path(d)/'card.json';a.write_text(json.dumps(self.request('errata')))
            b=subprocess.run([sys.executable,'bridge.py','build-portable-character',str(a),'--output',str(o)],capture_output=True,text=True);self.assertEqual(b.returncode,0,b.stdout+b.stderr);self.assertEqual(json.loads(o.read_text()),self.source())
    def test_release_version(self):
        r=subprocess.run([sys.executable,'bridge.py','version'],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['version'],__import__('pathlib').Path(__file__).resolve().parents[1].joinpath('README.md').read_text(encoding='utf-8').splitlines()[0].split()[2])
