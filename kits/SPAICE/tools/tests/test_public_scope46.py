import unittest,hashlib,json
from pathlib import Path
from tools.release_scope import verify_members
from SPAICE_CORE.catalog_engine import Catalog
from SPAICE_CORE.catalog_rate_review import validate_balanced
from SPAICE_CORE.catalog_reward_review import validate_rewards
class PublicScopeTests(unittest.TestCase):
 def test_unreviewed_content_rejected(self):
  files={'tool.py':b'engine'};approved={k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
  self.assertEqual(verify_members(files,approved),1)
  for bad in ({**files,'personal.json':b'private'}, {'tool.py':b'changed'}, {}):
   with self.assertRaises(ValueError):verify_members(bad,approved)
 def test_traversal_rejected(self):
  with self.assertRaises(ValueError):verify_members({'../secret':b'private'},{'../secret':hashlib.sha256(b'private').hexdigest()})
 def test_generic_rate_and_reward_review(self):
  spec=json.loads((Path(__file__).resolve().parents[2]/'templates/catalogs/generic-workshop.request.json').read_text())['catalog'];spec['items'][0]['kind']='reward';c=Catalog(spec)
  rates={'base_hash':c.hash,'status':'provisional','classes':[{'name':'test','ids':c.ids,'income':1,'upkeep':0,'rationale':'Synthetic'}]}
  self.assertEqual(set(validate_balanced(spec,rates)['rates']),set(map(str,c.ids)))
  reward={'base_hash':c.hash,'status':'provisional','rewards':[{'id':i,'name':c.items[i]['name'],'class':'protective','rationale':'Synthetic','equipment':{'protection':1,'durability':2,'repair_supply':1}} for i in c.ids if c.items[i]['kind']=='reward']}
  self.assertIn('1',validate_rewards(spec,reward));reward['rewards']=[]
  with self.assertRaises(ValueError):validate_rewards(spec,reward)
