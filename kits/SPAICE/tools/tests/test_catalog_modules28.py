import copy, json, unittest
from pathlib import Path
from SPAICE_CORE.catalog_engine import Catalog
from SPAICE_CORE.catalog_modules import select_modules
ROOT=Path(__file__).resolve().parents[2]
SPEC=json.loads((ROOT/'templates/catalogs/generic-workshop.request.json').read_text())
CAT=SPEC.get('catalog',SPEC)
class ModuleTests(unittest.TestCase):
 def setUp(self):
  self.c=copy.deepcopy(CAT);self.ids=[e['id'] for e in self.c['items']];self.a,self.b,self.d=self.ids[:3]
  for e in self.c['items']:e.update(requires=[],groups=[],review_required=False)
  self.c['items'][1]['requires']=[self.a]
  self.gates={'modules':['expansion','scale'],'requires':{str(self.a):['expansion'],str(self.d):['expansion','scale']}}
 def select(self,enabled=()):return select_modules(self.c,self.gates,list(enabled))
 def test_default_blocks_gated_and_dependent_even_in_reserve(self):
  r=self.select();c=Catalog(r['catalog']);self.assertEqual(r['blocked_ids'],sorted([self.a,self.b,self.d]));s=c.initial('maker')
  for i in r['blocked_ids']:self.assertEqual(c.step('maker',s,f'/dc 1 reserve {i}'),s)
 def test_explicit_modules_all_required(self):
  c=Catalog(self.select(['expansion'])['catalog']);self.assertFalse(c.items[self.a]['review_required']);self.assertFalse(c.items[self.b]['review_required']);self.assertTrue(c.items[self.d]['review_required'])
  c=Catalog(self.select(['scale','expansion'])['catalog']);self.assertFalse(c.items[self.d]['review_required'])
 def test_canonical_selection_and_original_unchanged(self):
  old=copy.deepcopy(self.c);x=self.select(['scale','expansion']);y=self.select(['expansion','scale']);self.assertEqual(x,y);self.assertEqual(self.c,old);self.assertEqual(Catalog(x['catalog']).ids,Catalog(old).ids)
 def test_profile_and_blueprint_separation(self):
  a=Catalog(self.select()['catalog']);b=Catalog(self.select(['expansion'])['catalog']);self.assertNotEqual(a.hash,b.hash)
  with self.assertRaises(ValueError):b.decode_blueprint(a.blueprint(a.initial('maker')))
  with self.assertRaises(ValueError):b.load('maker',a.save('maker',a.initial('maker'),'demo'))
 def test_review_block_not_bypassed(self):
  self.c['items'][0]['review_required']=True;c=Catalog(self.select(['expansion','scale'])['catalog']);self.assertTrue(c.items[self.a]['review_required']);self.assertTrue(c.items[self.b]['review_required'])
 def test_bad_manifest_rejected(self):
  for g,enabled in [(self.gates,['unknown']),(self.gates,['scale','scale']),({'modules':['scale'],'requires':{'999999':['scale']}},[]),({'modules':['scale'],'requires':{str(self.a):['unknown']}},[]),({'modules':['scale'],'requires':{str(self.a):[]}},[]),({'modules':['scale','scale'],'requires':{}},[])]:
   with self.assertRaises(ValueError):select_modules(self.c,g,enabled)
 def test_threshold_group_stays_available_if_alternative(self):
  self.c['items'][1]['requires']=[];self.c['items'][1]['groups']=[{'ids':[self.a,self.d,self.ids[3]],'min':1}];self.assertNotIn(self.b,self.select()['blocked_ids'])
