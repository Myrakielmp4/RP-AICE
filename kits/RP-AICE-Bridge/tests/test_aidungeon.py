import unittest, copy, tempfile, subprocess, sys, json
from pathlib import Path
from bridge_core.aidungeon import plan_aid_cards, build_aid_cards
from bridge_core.aid_contract import validate_cards
from bridge_core.portable_targets import plan_portable, build_portable
import test_portable_targets

class AidCards(unittest.TestCase):
 def source(self):
  return {'entries':{'0':{'key':['Lantern Archive','Archivist'],'content':'The Lantern Archive stores weather journals.','comment':'Lantern Archive','constant':False,'disable':False}}}
 def request(self,s):
  p=plan_aid_cards({'source':s});return dict(source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},cards=p['draft'],replacement_acknowledged=True)
 def test_relay_exact_and_source_immutable(self):
  s=[{'keys':'Archive','value':'The Archive closes at dusk.','type':'location','useForCharacterCreation':False}];r=self.request(s);b=build_aid_cards(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload'],s);self.assertFalse(b['native_verified'])
 def test_world_info_simple_mapping(self):
  s=self.source();old=copy.deepcopy(s);r=self.request(s);b=build_aid_cards(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload'][0]['keys'],'Lantern Archive,Archivist');self.assertEqual(b['payload'][0]['value'],s['entries']['0']['content']);self.assertEqual(s,old)
 def test_native_spaces_preserved(self):
  source=[{'keys':'Archive, Archivist ','value':'Lore'}];self.assertEqual(build_aid_cards(self.request(source))['payload'],source)
 def test_no_separator_space_in_conversion(self):
  source=self.source();source['entries']['0']['key']=['Archive','Archivist'];draft=plan_aid_cards({'source':source})['draft'];self.assertIn('Archivist',draft[0]['keys'].split(','));self.assertNotIn(' Archivist',draft[0]['keys'].split(','))
 def test_no_loss_of_runtime_controls(self):
  for extra in ({'constant':True},{'disable':True},{'keysecondary':['other']},{'probability':30},{'script':'text'},{'key':['a,b']},{'selective':True}):
   s=self.source();s['entries']['0'].update(extra)
   with self.assertRaises(ValueError):plan_aid_cards({'source':s})
 def test_empty_unknown_and_duplicate_rejected(self):
  c={'keys':'Archive','value':'Text'}
  for cards in ([],[c,c],[dict(c,unknown=True)],[dict(c,useForCharacterCreation=1)],[dict(c,keys='Archive,')]):
   with self.assertRaises(ValueError):validate_cards(cards)
 def test_story_card_capacity_boundary(self):
  cards=[{'keys':f'Archive {i}','value':f'Lore {i}'} for i in range(5001)]
  self.assertEqual(validate_cards(cards[:5000]),cards[:5000])
  with self.assertRaisesRegex(ValueError,'5000'):
   validate_cards(cards)
  with self.assertRaisesRegex(ValueError,'5000'):
   plan_aid_cards({'source':cards})
  self.assertEqual(len(cards),5001)
 def test_world_info_capacity(self):
  source={'entries':{str(i):{'key':[f'Archive {i}'],'content':f'Lore {i}'} for i in range(5001)}}
  with self.assertRaisesRegex(ValueError,'5000'):
   plan_aid_cards({'source':source})
  self.assertEqual(len(source['entries']),5001)
 def test_world_info_regex_or_macro_refused(self):
  for key in ('/Archive/i','{{char}}'):
   with self.subTest(key=key):
    s=self.source();s['entries']['0']['key']=[key]
    with self.assertRaises(ValueError):plan_aid_cards({'source':s})
 def test_review_and_replace_required(self):
  r=self.request(self.source());r['replacement_acknowledged']=False;self.assertFalse(build_aid_cards(r)['ready']);r=self.request(self.source());r['source']['entries']['0']['content']='Changed';self.assertFalse(build_aid_cards(r)['ready']);r=self.request(self.source());r['resolutions']={};self.assertFalse(build_aid_cards(r)['ready'])
 def test_build_no_silent_edit(self):
  r=self.request(self.source());r['cards'][0]['value']='Changed';self.assertFalse(build_aid_cards(r)['ready'])
 def test_cli_writes_array_not_envelope(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'request.json';o=Path(d)/'cards.json';r=self.request(self.source());p.write_text(json.dumps(r));cmd=[sys.executable,'bridge.py','build-aidungeon-story-cards',str(p),'--output',str(o)];a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertEqual(json.loads(o.read_text()),r['cards']);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

class ExtraPortable(unittest.TestCase):
 def test_new_targets(self):
  for target in ('hammerai','character_tavern'):
   r=test_portable_targets.PortableTargets().request(target);b=build_portable(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload'],r['source']);self.assertFalse(b['native_verified'])
