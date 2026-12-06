import copy, hashlib, io, json, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from test_card_versions import v3
from test_charx import archive
from bridge_core.charx import inspect_charx, extract_charx_card
from bridge_core.charx_build import plan_charx, build_charx, verify_charx, extract_asset, load_assets

P='assets/icon/images/a.png'
Q='assets/emotion/images/happy.webp'
def fixture():
    c=v3();c['data']['assets']=[{'type':'icon','uri':'embeded://'+P,'name':'main','ext':'png'},{'type':'emotion','uri':'embeded://'+Q,'name':'happy','ext':'webp'}]
    return c,{P:b'portrait bytes',Q:b'expression bytes'}
def approved(c,assets):
    p=plan_charx(c,assets)
    return {'card':c,'plan_sha256':p['plan_sha256'],'reviewed':True,'classification_reviewed':True,'assets_reviewed':True}
class CharxBuild(unittest.TestCase):
    def test_roundtrip(self):
        c,a=fixture();p=plan_charx(c,a);out=build_charx(approved(c,a),a)
        self.assertEqual(extract_charx_card(out),c);self.assertEqual(inspect_charx(out)['missing_embedded_assets'],[])
        self.assertEqual(verify_charx(out)['files'][P]['sha256'],hashlib.sha256(a[P]).hexdigest())
        self.assertEqual(extract_asset(out,Q),a[Q]);self.assertEqual(len(out),p['archive_bytes']);self.assertEqual(hashlib.sha256(out).hexdigest(),p['archive_sha256'])
    def test_deterministic(self):
        c,a=fixture();r=approved(c,a);self.assertEqual(build_charx(r,a),build_charx(r,dict(reversed(list(a.items())))))
    def test_missing_extra_and_empty(self):
        c,a=fixture()
        for bad in ({P:a[P]},dict(a,extra=b'x'),dict(a,**{P:b''})):self.assertRaises(ValueError,plan_charx,c,bad)
    def test_review_and_mutation(self):
        c,a=fixture();r=approved(c,a)
        for k in ('reviewed','classification_reviewed','assets_reviewed','plan_sha256'):self.assertRaises(ValueError,build_charx,dict(r,**{k:False}),a)
        self.assertRaises(ValueError,build_charx,r,dict(a,**{P:b'changed'}));c['data']['name']='changed';self.assertRaises(ValueError,build_charx,r,a)
    def test_unsafe_uri(self):
        for path in ('../escape.png','assets/CON.png','assets/a./x.png','assets/a\\x.png','assets/a%2fx.png','assets/é.png','card.json'):
            c,a=fixture();c['data']['assets'][0]['uri']='embeded://'+path;self.assertRaises(ValueError,plan_charx,c,{path:b'x',Q:b'y'})
    def test_case_collision_and_ext(self):
        c,a=fixture();c['data']['assets'][1]['uri']='embeded://'+P.upper();c['data']['assets'][1]['ext']='png';self.assertRaises(ValueError,plan_charx,c,{P:b'x',P.upper():b'y'})
        c,a=fixture();c['data']['assets'][0]['ext']='jpg';self.assertRaises(ValueError,plan_charx,c,a)
    def test_external_and_extensions_blocked(self):
        c,a=fixture();c['data']['assets'][0]['uri']='https://example.invalid/x.png';self.assertRaises(ValueError,plan_charx,c,{Q:a[Q]})
        c,a=fixture();c['data']['extensions']={'vendor':{'x':1}};self.assertRaises(ValueError,plan_charx,c,a)
    def test_explicit_default(self):
        c=v3();p=plan_charx(c,{});self.assertTrue(p['warnings']);self.assertEqual(extract_charx_card(build_charx(approved(c,{}),{})),c)
    def test_verify_crc_all_files(self):
        c,a=fixture();out=bytearray(build_charx(approved(c,a),a));pos=out.index(a[P]);out[pos]^=1
        self.assertRaises(ValueError,verify_charx,bytes(out));self.assertRaises(ValueError,extract_asset,bytes(out),Q)
    def test_verify_unreferenced(self):
        raw=archive([('assets/icon/images/a.png',b'x'),('custom.json',b'{}')]);p=verify_charx(raw);self.assertIn('custom.json',p['unreferenced_files']);self.assertTrue(p['asset_crc_verified']);self.assertRaises(ValueError,extract_asset,raw,'card.json')
    def test_load_no_symlinks(self):
        c,a=fixture()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'root';root.mkdir();outside=Path(t)/'outside';outside.write_bytes(b'outside')
            for k,v in a.items():f=root/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
            self.assertEqual(load_assets(c,root),a);(root/P).unlink();(root/P).symlink_to(outside);self.assertRaises(ValueError,load_assets,c,root)
    def test_cli_pipeline(self):
        c,a=fixture();bridge=Path(__file__).resolve().parents[1]/'bridge.py'
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);assets=root/'assetsroot';assets.mkdir()
            for k,v in a.items():f=assets/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
            inp=root/'card.json';inp.write_text(json.dumps(c));plan=root/'plan.json';req=root/'request.json';out=root/'out.charx';ex=root/'asset.png'
            def run(*args,ok=True):
                r=subprocess.run([sys.executable,str(bridge),*map(str,args)],capture_output=True,text=True);self.assertEqual(r.returncode==0,ok,r.stdout+r.stderr);return r
            run('plan-charx',inp,'--assets-dir',assets,'--output',plan);p=json.loads(plan.read_text());req.write_text(json.dumps(dict(approved(c,a),plan_sha256=p['plan_sha256'])))
            run('build-charx',req,'--assets-dir',assets,'--output',out);run('verify-charx',out);run('extract-charx-asset',out,'--asset',P,'--output',ex);self.assertEqual(ex.read_bytes(),a[P]);run('build-charx',req,'--assets-dir',assets,'--output',out,ok=False)
