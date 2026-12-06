import json,shutil,subprocess,unittest
from test_dynamic_state import plan,action,run
from dynamic_native import preview
class NativeTests(unittest.TestCase):
    def test_public_and_disabled(self):
        p=plan(); r=preview(p,'hero',6)['entries'][0]; self.assertFalse(r['enabled']); self.assertNotIn('merchant',r['scriptSource']); self.assertNotIn('strength',r['scriptSource'])
    def test_private_dependency(self):
        p=plan();p['dynamics']['recurring']['hunger']['when']={'resource':'strength','minimum':6};self.assertRaises(ValueError,preview,p,'hero',6)
    def test_no_stale_journal(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=1));run(p,'wait');self.assertRaises(ValueError,preview,p,'hero',6)
    @unittest.skipUnless(shutil.which('node'),'Node not installed')
    def test_node_parity(self):
        p=plan();p['dynamics']['recurring']['recovery']=dict(first=2,interval=2,last=6,resource='food',delta=2,policy='clamp');s=preview(p,'hero',6)['entries'][0]['scriptSource'];p['actions']['wait']=action(dict(op='advance',minutes=6));expected=run(p,'wait')['snapshot']['resources']['food']['value'];out=subprocess.check_output(['node','-e',s+'\nconsole.log(JSON.stringify(run({state:{counter:7}})));'],text=True,timeout=5);out=json.loads(out);self.assertEqual(out['state'],{'counter':7});self.assertIn('food='+str(expected),out['text'])
