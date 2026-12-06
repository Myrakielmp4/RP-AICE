import unittest, json, subprocess, sys, tempfile
from pathlib import Path
from STAICE_CORE.native import load_json, inspect, migrate_v1, card
from STAICE_CORE.pngcard import SIG, chunks, extract, embed
from test_core import png, chunk

class Stabilization(unittest.TestCase):
    def test_float_overflow(self):
        for raw in ('1e999','-1e999','{"nested":[1e999]}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): load_json(raw)
    def test_finite_float(self):
        self.assertEqual(load_json('1e100'), 1e100)
    def test_unknown_spec_not_v1(self):
        obj={k:'x' for k in ('name','description','personality','scenario','first_mes','mes_example')}
        obj['spec']='foreign_card'
        self.assertFalse(inspect(obj)['valid'])
        with self.assertRaises(ValueError): migrate_v1(obj)
    def test_png_missing_separator(self):
        raw=png()[:-12]+chunk(b'tEXt',b'chara')+chunk(b'IEND',b'')
        with self.assertRaises(ValueError): extract(raw)
        with self.assertRaises(ValueError): embed(raw,card({'name':'test'}))
    def test_png_duplicate_header(self):
        raw=png(); raw=raw[:33]+raw[8:33]+raw[33:]
        with self.assertRaises(ValueError): chunks(raw)
    def test_png_wrong_header_length(self):
        raw=png(); raw=SIG+chunk(b'IHDR',b'')+raw[33:]
        with self.assertRaises(ValueError): chunks(raw)
    def test_cli_malformed_agency(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.json';p.write_text('[]')
            r=subprocess.run([sys.executable,'staice.py','agency',str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertNotIn('Traceback',r.stderr)
    def test_cli_automation_blocking(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';p.write_text('{"sets":[{}],"worlds":[]}')
            r=subprocess.run([sys.executable,'staice.py','audit-automation',str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(json.loads(r.stdout)['valid'])
    def test_templates_all_parsable(self):
        for p in Path('templates').rglob('*'):
            if p.name.endswith(('.json','.json.example')):
                with self.subTest(path=p): self.assertIsInstance(load_json(p.read_text()),dict)
