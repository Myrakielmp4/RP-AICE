import subprocess, sys, unittest
from pathlib import Path
from SPAICE_CORE.native import audit
ROOT=Path(__file__).resolve().parents[2]
class Scope(unittest.TestCase):
 def test_only_saucepan_cli(self):
  r=subprocess.run([sys.executable,str(ROOT/'spaice.py'),'--help'],capture_output=True,text=True,check=True)
  self.assertNotIn('inspect-external',r.stdout)
  self.assertNotIn('convert,',r.stdout)
  self.assertIn('build-saucepan',r.stdout)
 def test_non_native_rejected(self):
  for d in ({'spec':'chara_card_v2','data':{}},{'schema':'vflip_character_v1','avatar':{}},{'entries':{}}):
   self.assertFalse(audit(d)['structure_ok'])
 def test_no_foreign_adapter_in_release(self):
  self.assertFalse((ROOT/'SPAICE_CORE/conversion.py').exists())
  self.assertFalse((ROOT/'references/MIGRATION.md').exists())
