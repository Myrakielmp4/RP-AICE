"""Synthetic local route regressions, not native import observations."""
import json,copy,unittest
from tavern_interchange import inspect_json, compare_readback, plan_reuse, revise_text
from test_tavern_interchange import card,book,raw
TARGET='WYAICE'
RISK='character_book/entries/0/enabled'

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
