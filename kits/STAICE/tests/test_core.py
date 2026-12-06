import unittest,struct,zlib,copy,json,tempfile,subprocess,sys
from pathlib import Path
from STAICE_CORE.native import card,world,inspect,migrate_v1,load_json
from STAICE_CORE.pngcard import SIG,embed,extract,chunks
from STAICE_CORE.review_metrics import scorecard,context_budget
from STAICE_CORE.narrative_semantics import detect_player_agency
from STAICE_CORE.trace_audit import audit_trace

def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
def png():return SIG+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'tEXt',b'other\0value')+chunk(b'IDAT',zlib.compress(b'\0\0\0\0'))+chunk(b'IEND',b'')
class Core(unittest.TestCase):
 def test_card(self): self.assertTrue(inspect(card({'name':'é','extensions':{'x':1}}))['valid'])
 def test_card_invalid(self):
  for x in ({'name':''},{'name':2},{'name':'x','tags':[2]},{'name':'x','extensions':[]}):
   with self.subTest(x=x),self.assertRaises(ValueError):card(x)
 def test_json_duplicate(self):
  with self.assertRaises(ValueError):load_json('{"a":1,"a":2}')
 def test_json_nan(self):
  with self.assertRaises(ValueError):load_json('{"a":NaN}')
 def test_world(self):self.assertTrue(inspect(world([{'key':['x'],'content':'y'},{'constant':True,'content':'z'}]))['valid'])
 def test_world_duplicate(self):
  with self.assertRaises(ValueError):world([{'uid':5},{'uid':5}])
 def test_world_bad_position(self):
  with self.assertRaises(ValueError):world([{'position':8}])
 def test_world_bad_probability(self):
  with self.assertRaises(ValueError):world([{'probability':101}])
 def test_world_uid_mismatch(self):
  x=world([{}]);x['entries']['0']['uid']=7;self.assertFalse(inspect(x)['valid'])
 def test_world_warning(self):self.assertTrue(any(f['level']=='warning' for f in inspect(world([{}]))['findings']))
 def test_embedded(self):
  x=card({'name':'x','character_book':{'extensions':{},'entries':[{'keys':['a'],'content':'b','enabled':True,'insertion_order':1,'extensions':{}}]}});self.assertTrue(inspect(x)['valid'])
 def test_embedded_duplicate(self):
  e={'id':1,'keys':['a'],'content':'b','enabled':True,'insertion_order':1,'extensions':{}}
  with self.assertRaises(ValueError):card({'name':'x','character_book':{'extensions':{},'entries':[e,e]}})
 def test_v1(self):
  x=dict(name='x',description='d',personality='p',scenario='s',first_mes='f',mes_example='m',custom={'a':1});r=migrate_v1(x);self.assertEqual(r['data']['extensions']['staice_v1_source_extra'],{'custom':{'a':1}});self.assertEqual(x['custom'],{'a':1})
 def test_v3(self):self.assertEqual(inspect({'spec':'chara_card_v3'})['kind'],'card-v3')
 def test_unknown(self):self.assertFalse(inspect({'foo':1})['valid'])
 def test_png_roundtrip(self):
  x=card({'name':'é ☃'});r=embed(png(),x);self.assertEqual(extract(r),x);self.assertEqual([c for c in chunks(r) if not(c[0]==b'tEXt' and c[1].startswith(b'chara\0'))],chunks(png()))
 def test_png_replace(self):self.assertEqual(extract(embed(embed(png(),card({'name':'a'})),card({'name':'b'})))['data']['name'],'b')
 def test_png_crc(self):
  x=bytearray(png());x[20]^=1
  with self.assertRaises(ValueError):chunks(bytes(x))
 def test_png_v3_refusal(self):
  x=png()[:-12]+chunk(b'tEXt',b'ccv3\0x')+chunk(b'IEND',b'')
  with self.assertRaises(ValueError):embed(x,card({'name':'a'}))
 def test_agency(self):self.assertTrue(detect_player_agency('You decide to leave.','first_mes'))
 def test_score(self):self.assertEqual(scorecard('bot',{'compliance':'full'},[])['rubric'],'STAICE.scorecard.1')
 def test_templates(self):
  for p in Path('templates').rglob('*.json'):
   with self.subTest(p=p):self.assertTrue(inspect(load_json(p.read_text()))['valid'])
 def test_cli_no_overwrite(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'fields.json';p.write_text('{"name":"x"}');o=Path(d)/'out.json';o.write_text('keep');r=subprocess.run([sys.executable,'staice.py','build-card',str(p),str(o)],capture_output=True);self.assertEqual(r.returncode,2);self.assertEqual(o.read_text(),'keep')
if __name__=='__main__':unittest.main()
