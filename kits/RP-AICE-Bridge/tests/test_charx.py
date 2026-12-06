import io,json,stat,unittest,zipfile,subprocess,sys,tempfile,warnings
from pathlib import Path
from bridge_core.charx import inspect_charx,extract_charx_card

def card():return {'spec':'chara_card_v3','spec_version':'3.0','data':{'name':'Ada','assets':[{'type':'icon','uri':'embeded://assets/icon/images/a.png','name':'main','ext':'png'},{'type':'emotion','uri':'https://example.invalid/x.png','name':'happy','ext':'png'}],'extensions':{'unknown':{'preserve':True}}}}
def archive(entries=None,c=None):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('card.json',json.dumps(card() if c is None else c));
  for name,payload in (entries if entries is not None else [('assets/icon/images/a.png',b'opaque asset')]):z.writestr(name,payload)
 return b.getvalue()
class Charx(unittest.TestCase):
 def test_inventory_and_preserve_card(self):
  raw=archive();p=inspect_charx(raw);self.assertEqual(p['missing_embedded_assets'],[]);self.assertEqual(p['embedded_assets'][0]['path'],'assets/icon/images/a.png');self.assertEqual(len(p['entries']),2);self.assertEqual(extract_charx_card(raw),card());self.assertFalse(p['asset_crc_verified'])
 def test_missing_and_external(self):
  p=inspect_charx(archive([]));self.assertEqual(p['missing_embedded_assets'],['assets/icon/images/a.png']);self.assertEqual(p['external_asset_count'],1)
 def test_path_escape_and_duplicate(self):
  for name in ('../escape','/root','C:/root','a\\b','a//b','a/../b','CARD.JSON'):
   with self.subTest(name=name):self.assertRaises(ValueError,inspect_charx,archive([(name,b'x')]))
  with warnings.catch_warnings():
   warnings.simplefilter('ignore');self.assertRaises(ValueError,inspect_charx,archive([('card.json',b'x')]))
 def test_file_directory_conflict(self):
  self.assertRaises(ValueError,inspect_charx,archive([("assets",b"file"),("assets/child/",b"")]))
 def test_symlink(self):
  info=zipfile.ZipInfo('assets/link');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16;self.assertRaises(ValueError,inspect_charx,archive([(info,b'../outside')]))
 def test_wrong_spec_and_nonzip(self):
  self.assertRaises(ValueError,inspect_charx,archive(c={'spec':'chara_card_v2','spec_version':'2.0','data':{}}));self.assertRaises(ValueError,inspect_charx,b'not zip')
 def test_cli_json_only(self):
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'sample.charx';p.write_bytes(archive());out=Path(t)/'card.json';r=subprocess.run([sys.executable,str(root/'bridge.py'),'extract-card-charx',str(p),'--output',str(out)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(out.read_text()),card());self.assertEqual(set(x.name for x in Path(t).iterdir()),{'sample.charx','card.json'})
