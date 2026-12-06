import unittest, copy
from layout_catalog import compose, transfer, ROUTES, KINDS
from route_catalog_profile import PLATFORM, LOCAL_ROUTES, ALL_SECONDARY_ROUTES
D='2026-11-29'
def fixture(kind):
 roles={'character':['identity','premise'],'group':['cast','cast'],'world':['universe','player_role'],'scenario':['stakes','scenario'],'collection':['items'],'post':['updates']}[kind]
 return dict(kind=kind,title='Beacon',hook='A missing light.',blocks=[dict(id=str(i),role=r,heading=r,text='Shared text.') for i,r in enumerate(roles+['warnings','credits'])])
def witness(p,f,m,**kw):
 return [dict(platform=p,field=f,mode=m,date=D,free=True,source='synthetic local fixture',subset={'html':'passive-inline-v1','markdown':'headings-v1'}[m],**kw)]
class SecondaryRoutes(unittest.TestCase):
 def test_complete_matrix(self):
  self.assertEqual(len({p for p,f in ALL_SECONDARY_ROUTES}),32)
  for key,val in ALL_SECONDARY_ROUTES.items():self.assertEqual(ROUTES[key],val)
 def test_every_local_kind_preserved(self):
  for p,f in LOCAL_ROUTES:
   for k in ROUTES[p,f][0]:
    with self.subTest(p=p,f=f,k=k):
     d=fixture(k); r=compose(d,platform=p,field=f,as_of=D,requested='html');self.assertEqual(r['mode'],'text');self.assertEqual(r['block_ids'],[b['id'] for b in d['blocks']]);self.assertEqual(r['output'].count('Shared text.'),len(d['blocks']));self.assertFalse(r['native_verified']);self.assertFalse(r['free_release_certified'])
 def test_exact_field_markup_gate(self):
  for p,f in LOCAL_ROUTES:
   ks,modes=ROUTES[p,f];d=fixture(ks[0])
   for m in ['html','markdown']:
    with self.subTest(p=p,f=f,m=m):
     r=compose(d,platform=p,field=f,as_of=D,requested=m,evidence=witness(p,f,m));self.assertEqual(r['mode'],m if m in modes else 'text')
     self.assertEqual(compose(d,platform=p,field=f,as_of=D,requested=m,evidence=witness(p,'not-that-field',m))['mode'],'text')
 def test_incompatible_kinds(self):
  for p,f in LOCAL_ROUTES:
   for k in set(KINDS)-set(ROUTES[p,f][0]):
    with self.subTest(p=p,f=f,k=k),self.assertRaises(ValueError):compose(fixture(k),platform=p,field=f,as_of=D)
 def test_transfer_and_overflow(self):
  for p,f in LOCAL_ROUTES:
   d=fixture(ROUTES[p,f][0][0]);old=copy.deepcopy(d);r=transfer(d,source_mode='html',source_theme='fantasy',platform=p,field=f,as_of=D,requested='html',limit=1)
   self.assertEqual(d,old);self.assertEqual(r['source'],old);self.assertEqual(r['status'],'BLOCKED_LENGTH');self.assertIn('format',r['visual_losses']);self.assertIn('warnings',r['candidate']['output']);self.assertTrue(r['destination_review_required'])
