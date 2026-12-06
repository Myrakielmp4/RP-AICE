"""Synthetic local route regressions, not native import observations."""
import json,copy,unittest
from tavern_interchange import inspect_json, compare_readback, plan_reuse, revise_text
from test_tavern_interchange import card,book,raw
TARGET='SCYAICE'
RISK='extensions'

def source():
    c=card();d=c['data'];d['character_book']=book();d['character_book']['entries'][0]['enabled']=False
    d['extensions']={'local_unknown':{'opaque':True}};d['system_prompt']='Private guidance';d['mes_example']='Mara: Welcome.';d['creator_notes']='Separate notes'
    return c

class TestLocalTavernRoute(unittest.TestCase):
    def test_exact_source_not_native_approval(self):
        c=source();r=plan_reuse(raw(c),TARGET,'2026-11-29',None)
        self.assertEqual(r['status'],'review_required');self.assertFalse(r['native_verified']);self.assertEqual(r['free_release_status'],'PROVISIONAL')
    def test_readback_detects_route_specific_loss(self):
        c=source();b=copy.deepcopy(c);d=b['data'];parts=RISK.split('/')
        for k in parts[:-1]:d=d[int(k)] if isinstance(d,list) else d[k]
        if parts[-1]=='enabled':
            d['enabled']=True;kind='changed'
        else:
            del d[parts[-1]];kind='removed'
        r=compare_readback(raw(c),raw(b));self.assertIn({'path':'/data/'+RISK,'kind':kind},r['changes']);self.assertFalse(r['semantic_equivalence'])
    def test_revision_preserves_conditionals_and_private_data(self):
        c=source();b=raw(c);r=inspect_json(b);self.assertFalse(r['errors'])
        after=revise_text(b,r['raw_sha256'],{'description':'Harbor keeper.'})
        self.assertEqual(compare_readback(b,after)['changes'],[{'path':'/data/description','kind':'changed'}]);self.assertEqual(json.loads(after)['data']['character_book'],c['data']['character_book'])
    def test_revision_does_not_erase_populated_name(self):
        b=raw(source())
        with self.assertRaisesRegex(ValueError,'name'):
            revise_text(b,inspect_json(b)['raw_sha256'],{'name':'  '})
    def test_revision_does_not_erase_populated_opening(self):
        b=raw(source())
        with self.assertRaisesRegex(ValueError,'first_mes'):
            revise_text(b,inspect_json(b)['raw_sha256'],{'first_mes':'\n'})
    def test_revision_does_not_erase_entire_core(self):
        c=source();c['data']['personality']='Reserved but loyal.';b=raw(c)
        with self.assertRaisesRegex(ValueError,'core'):
            revise_text(b,inspect_json(b)['raw_sha256'],{'description':'','personality':' '})
    def test_revision_moves_core_without_touching_lore(self):
        c=source();b=raw(c)
        a=json.loads(revise_text(b,inspect_json(b)['raw_sha256'],{'description':'','personality':c['data']['description']}))
        expected=copy.deepcopy(c);expected['data']['description']='';expected['data']['personality']=c['data']['description']
        self.assertEqual(a,expected)
    def test_incomplete_card_remains_editable(self):
        c=card(3);c['data'].update(description='',first_mes='');b=raw(c)
        a=json.loads(revise_text(b,inspect_json(b)['raw_sha256'],{'description':'Cartographer'}))
        self.assertEqual(a['data']['description'],'Cartographer');self.assertEqual(a['data']['first_mes'],'')
    def test_v1_revision_cannot_erase_identity(self):
        c={k:card()['data'][k] for k in ('name','description','personality','scenario','first_mes','mes_example')};b=raw(c)
        with self.assertRaisesRegex(ValueError,'name'):
            revise_text(b,inspect_json(b)['raw_sha256'],{'name':''})
