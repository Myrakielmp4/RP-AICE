import base64, json, struct, subprocess, sys, tempfile, unittest, zlib
from pathlib import Path
from bridge_core.portable_contract import create
from bridge_core.card_png import inspect_png, extract_card, plan_png, build_png, chunks
SIG=b'\x89PNG\r\n\x1a\n'
def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
def portrait(*extra):return SIG+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\x12\x34\x56'))+b''.join(extra)+chunk(b'IEND',b'')
def card():return create({'name':'Éloïse','description':'Archivist','first_mes':'A bell rings.','alternate_greetings':['The door opens.']})
def tag(key,obj):return chunk(b'tEXt',key+b'\0'+base64.b64encode(json.dumps(obj,ensure_ascii=False).encode()))
def approved(raw,c):
 p=plan_png(raw,c);return dict(card=c,portrait_sha256=p['portrait_sha256'],card_sha256=p['card_sha256'],reviewed=True,classification_reviewed=True,metadata_reviewed=True)
class CardPNG(unittest.TestCase):
 def test_exact_v2_roundtrip_and_pixels(self):
  raw=portrait(chunk(b'tEXt',b'Author\0Example'));c=card();out=build_png(raw,approved(raw,c));self.assertEqual(extract_card(out),c);self.assertEqual([x for x in chunks(out) if not (x[0]==b'tEXt' and x[1].startswith(b'chara\0'))],chunks(raw));self.assertEqual(inspect_png(out)['versions'],['v2'])
 def test_v3_preference_preserves_both(self):
  c=card();v3={'spec':'chara_card_v3','spec_version':'3.0','data':dict(c['data'],assets=[{'uri':'https://example.invalid/a.png'}],extensions={'x':{'a':1}})};raw=portrait(tag(b'chara',c),tag(b'ccv3',v3));self.assertEqual(extract_card(raw),v3);self.assertEqual(extract_card(raw,'v2'),c);self.assertEqual(inspect_png(raw)['versions'],['v2','v3'])
 def test_embedded_book_not_discarded(self):
  c=card();c['data']['character_book']={'entries':[{'content':'Lore'}]};self.assertEqual(extract_card(portrait(tag(b'chara',c))),c);self.assertRaises(ValueError,plan_png,portrait(),c)
 def test_invalid_crc_and_trailer(self):
  raw=bytearray(portrait());raw[-1]^=1;self.assertRaises(ValueError,inspect_png,bytes(raw));self.assertRaises(ValueError,inspect_png,portrait()+b'x')
 def test_duplicate_and_unsupported_metadata(self):
  c=card();self.assertRaises(ValueError,inspect_png,portrait(tag(b'chara',c),tag(b'CHARA',c)));self.assertRaises(ValueError,inspect_png,portrait(chunk(b'zTXt',b'chara\0\0'+zlib.compress(b'x'))))
 def test_no_fallback_when_v3_invalid(self):
  self.assertRaises(ValueError,extract_card,portrait(tag(b'chara',card()),chunk(b'tEXt',b'ccv3\0!!!')))
 def test_no_overwrite_of_card(self):
  raw=portrait(tag(b'chara',card()));self.assertRaises(ValueError,plan_png,raw,card())
 def test_review_and_fingerprint(self):
  raw=portrait();c=card();r=approved(raw,c)
  for key in ('reviewed','classification_reviewed','metadata_reviewed'):
   self.assertRaises(ValueError,build_png,raw,dict(r,**{key:False}))
  self.assertRaises(ValueError,build_png,portrait(chunk(b'tEXt',b'Author\0Other')),r);self.assertRaises(ValueError,build_png,raw,dict(r,card=dict(c,data=dict(c['data'],name='Changed'))))
 def test_bad_json_and_missing_card(self):
  self.assertRaises(ValueError,extract_card,portrait());self.assertRaises(ValueError,extract_card,portrait(chunk(b'tEXt',b'chara\0'+base64.b64encode(b'{"spec":"x","spec":"y"}'))))
 def test_cli_build_and_extract_exclusive(self):
  root=Path(__file__).resolve().parents[1]
  def run(*a):return subprocess.run([sys.executable,str(root/'bridge.py'),*map(str,a)],capture_output=True,text=True)
  with tempfile.TemporaryDirectory() as t:
   t=Path(t);p=t/'portrait.png';p.write_bytes(portrait());c=t/'card.json';c.write_text(json.dumps(card()));r=t/'request.json';out=t/'candidate.png';j=t/'out.json';result=run('plan-card-png',p,'--card',c);self.assertEqual(result.returncode,0,result.stdout+result.stderr);r.write_text(json.dumps(approved(p.read_bytes(),card())));result=run('build-card-png',r,'--portrait',p,'--output',out);self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertNotEqual(run('build-card-png',r,'--portrait',p,'--output',out).returncode,0);self.assertEqual(run('extract-card-png',out,'--output',j).returncode,0);self.assertEqual(json.loads(j.read_text()),card())
