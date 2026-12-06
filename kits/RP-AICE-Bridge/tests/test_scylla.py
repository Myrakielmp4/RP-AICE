import unittest, copy
from bridge_core.scylla import plan_scylla,build_scylla
from bridge_core.portable_contract import TEXT

def world():return {'entries':{'0':dict(uid=0,key=['port'],content='Harbor',order=10,position=0,sticky=2,cooldown=1,delay=3,probability=50,useProbability=True)}}
def request(source=None,kind='world_info'):return {'kind':kind,'source':world() if source is None else source}
def approve(r,p):return dict(r,reviewed=True,classification_reviewed=True,source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],accepted_losses=[x['path'] for x in p['losses']],resolutions={x['path']:'checked' for x in p['review']})
class ScyllaTests(unittest.TestCase):
 def test_native_world_preservation(self):
  r=request();p=plan_scylla(r);self.assertEqual(p['candidate'],r['source']);self.assertEqual(build_scylla(approve(r,p))['payload'],r['source'])
 def test_reject_advanced_unknown(self):
  r=request();r['source']['entries']['0']['group']='g';self.assertRaises(ValueError,plan_scylla,r)
 def test_book_conversion(self):
  b={'name':'Port','extensions':{},'entries':[dict(id=4,keys=['port'],content='Harbor',extensions={'sticky':2,'cooldown':1,'delay':3,'probability':50,'useProbability':True},enabled=False,insertion_order=10,position='before_char',use_regex=False)]};r=request(b,'ccv3-book');p=plan_scylla(r);e=p['candidate']['entries']['4'];self.assertEqual((e['sticky'],e['cooldown'],e['delay'],e['probability'],e['disable']),(2,1,3,50,True));self.assertIn('/name',[x['path'] for x in p['losses']]);self.assertEqual(build_scylla(approve(r,p))['payload'],p['candidate'])
 def test_review_and_tamper(self):
  r=request();p=plan_scylla(r);a=approve(r,p);self.assertRaises(ValueError,build_scylla,dict(a,reviewed=False));self.assertRaises(ValueError,build_scylla,dict(a,candidate_sha256='wrong'));a['source']=copy.deepcopy(a['source']);a['source']['entries']['0']['content']='Changed';self.assertRaises(ValueError,build_scylla,a)
 def test_v3_card(self):
  d=dict.fromkeys(TEXT,'');d.update(name='Ada',description='Archivist',first_mes='Door opens.',alternate_greetings=['Bell rings.'],tags=[],extensions={},group_only_greetings=['Welcome.']);c=dict(spec='chara_card_v3',spec_version='3.0',data=d);r=request(c,'card');p=plan_scylla(r);self.assertEqual(build_scylla(approve(r,p))['payload'],c)
 def test_loss_acceptance(self):
  b={'name':'Port','extensions':{},'entries':[dict(keys=['port'],content='Harbor',extensions={},enabled=True,insertion_order=10,position='before_char')]};r=request(b,'ccv2-book');p=plan_scylla(r);a=approve(r,p);a['accepted_losses']=[];self.assertRaises(ValueError,build_scylla,a)
 def test_cli_build_and_no_overwrite(self):
  import tempfile,subprocess,sys,json
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as t:
   i=Path(t)/'in.json';p=Path(t)/'plan.json';o=Path(t)/'out.json';r=request();i.write_text(json.dumps(r));cmd=[sys.executable,str(root/'bridge.py')]
   self.assertEqual(subprocess.run(cmd+['plan-scylla',str(i),'--output',str(p)],capture_output=True).returncode,0)
   a=approve(r,json.loads(p.read_text()));i.write_text(json.dumps(dict(a,reviewed=False)));c=cmd+['build-scylla',str(i),'--output',str(o)];self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertFalse(o.exists())
   i.write_text(json.dumps(a));self.assertEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text()),r['source']);self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0)
 def test_hybrid_regex_not_silently_removed(self):
  b={'extensions':{},'entries':[dict(keys=['port.*'],content='Harbor',extensions={},enabled=True,insertion_order=10,position='before_char',use_regex=True)]};self.assertRaises(ValueError,plan_scylla,request(b,'st-character-book'))
