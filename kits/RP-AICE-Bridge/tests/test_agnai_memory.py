import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from bridge_core.agnai_memory import plan_agnai,build_agnai
from bridge_core.portable_contract import create
ROOT=Path(__file__).resolve().parents[1]
def book():return {'name':'Port','extensions':{},'entries':[dict(id=1,name='Harbor',keys=['port'],content='Harbor facts.',extensions={},enabled=False,priority=5,insertion_order=20,position='before_char')]}
def req():return {'source_format':'ccv2-book','source':book()}
def approve(r):
 p=plan_agnai(r);return dict(r,reviewed=True,classification_reviewed=True,source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],accepted_losses=[x['path'] for x in p['losses']])
class AgnaiMemoryTests(unittest.TestCase):
 def test_mapping(self):
  p=plan_agnai(req());e=p['candidate']['entries'][0];self.assertEqual((e['keywords'],e['entry'],e['priority'],e['weight'],e['enabled']),(['port'],'Harbor facts.',5,20,False));self.assertEqual({x['path'] for x in p['losses']},{'@runtime','/entries/0/id','/entries/0/position'});self.assertEqual(build_agnai(approve(req()))['payload'],p['candidate']);self.assertFalse(p['native_verified'])
 def test_v3(self):
  r=req();r['source_format']='ccv3-book';r['source']['entries'][0]['use_regex']=False;self.assertTrue(build_agnai(approve(r))['ready'])
 def test_no_active_unsupported(self):
  for change in (dict(constant=True),dict(selective=True,secondary_keys=['ship']),dict(case_sensitive=True),dict(extensions={'sticky':2}),dict(keys=['a.*']),dict(content='@@activate\nText'),dict(keys=['port*'])):
   r=req();r['source']['entries'][0].update(change)
   with self.subTest(change=change),self.assertRaises(ValueError):plan_agnai(r)
 def test_book_settings(self):
  r=req();r['source'].update(scan_depth=4,token_budget=500,recursive_scanning=False);self.assertTrue({'/scan_depth','/token_budget','/recursive_scanning'}<=set(x['path'] for x in plan_agnai(r)['losses']));r['source']['recursive_scanning']=True;self.assertRaises(ValueError,plan_agnai,r)
 def test_relay(self):
  r={'source_format':'agnai-memory','source':plan_agnai(req())['candidate']};self.assertEqual(build_agnai(approve(r))['payload'],r['source'])
 def test_embedded_card(self):
  c=create(dict(name='Ada',description='Archivist',first_mes='Door opens.'));c['data']['character_book']={'name':'Port','extensions':{},'entries':[dict(keys=['port'],content='Harbor facts.',extensions={},enabled=True,insertion_order=10)]};r={'source_format':'ccv2-card','source':c};self.assertEqual(build_agnai(approve(r))['payload'],c)
 def test_review_and_tamper(self):
  a=approve(req());self.assertRaises(ValueError,build_agnai,dict(a,reviewed=False));self.assertRaises(ValueError,build_agnai,dict(a,accepted_losses=[]));self.assertRaises(ValueError,build_agnai,dict(a,candidate_sha256='wrong'));a['source']['entries'][0]['content']='Changed';self.assertRaises(ValueError,build_agnai,a)
 def test_cli(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'request.json';o=Path(d)/'out.json';r=approve(req());cmd=[sys.executable,str(ROOT/'bridge.py'),'build-agnai-memory',str(f),'--output',str(o)];f.write_text(json.dumps(dict(r,reviewed=False)));self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertFalse(o.exists());f.write_text(json.dumps(r));p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(json.loads(o.read_text()),plan_agnai(req())['candidate']);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
