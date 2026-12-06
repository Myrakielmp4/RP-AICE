"""Synthetic source-preservation regression, not a native import test."""
import copy,json,unittest
from tavern_interchange import inspect_json, compare_readback, plan_reuse, revise_text
from test_tavern_interchange import card,book,raw
class TestLocalTavernRoute(unittest.TestCase):
    def test_exact_source_not_native_approval(self):
        source=card() if 'card'=='card' else {'entries':{'7':{'uid':7,'key':['dock'],'keysecondary':['storm'],'probability':30,'content':'Dock','disable':False,'order':10,'position':1}}}
        if 'card'=='card':
            source['data']['character_book']=book();source['data']['extensions']={'local_unknown':{'preserve':True}}
        report=plan_reuse(raw(source),'ACCAICE','2026-11-29',None)
        self.assertEqual(report['status'],'review_required')
        self.assertFalse(report['native_verified']);self.assertEqual(report['free_release_status'],'PROVISIONAL')
    def test_readback_detects_route_specific_loss(self):
        source=card() if 'card'=='card' else {'entries':{'7':{'uid':7,'key':['dock'],'keysecondary':['storm'],'probability':30,'content':'Dock','disable':False,'order':10,'position':1}}}
        if 'card'=='card':
            source['data']['character_book']=book();source['data']['extensions']={'local_unknown':{'preserve':True}};source['data']['system_prompt']='Private guidance';source['data']['creator_notes']='Separate notes'
            data=source['data'];path='/data/'+'creator_notes'
        else:
            data=source['entries']['7'];path='/entries/7/'+'creator_notes'
        before=raw(source);del data['creator_notes'];report=compare_readback(before,raw(source))
        self.assertIn({'path':path,'kind':'removed'},report['changes']);self.assertFalse(report['semantic_equivalence'])

    def test_revision_cannot_erase_existing_name(self):
        c=card();c['name']='Mara';b=raw(c)
        with self.assertRaisesRegex(ValueError,'name'):revise_text(b,inspect_json(b)['raw_sha256'],{'name':'   '})
    def test_revision_cannot_erase_all_existing_definition(self):
        c=card(3);c['data']['character_book']=book();c['data']['character_book']['entries'][0]['use_regex']=False;b=raw(c)
        with self.assertRaisesRegex(ValueError,'definition'):revise_text(b,inspect_json(b)['raw_sha256'],{'description':''})
    def test_revision_cannot_erase_existing_opening(self):
        c=card();b=raw(c)
        with self.assertRaisesRegex(ValueError,'first_mes'):revise_text(b,inspect_json(b)['raw_sha256'],{'first_mes':' '})
    def test_revision_allows_reallocation_and_conserves_opaque_values(self):
        c=card();c['description']='Keeper';c['data']['character_book']=book();c['data']['extensions']={'unknown':{'preserve':True}};b=raw(c)
        revised=json.loads(revise_text(b,inspect_json(b)['raw_sha256'],{'description':'','personality':'Keeper; precise and cautious.'}))
        expected=copy.deepcopy(c);expected['description']='';expected['data']['description']='';expected['data']['personality']='Keeper; precise and cautious.'
        self.assertEqual(revised,expected)
    def test_revision_keeps_preexisting_empty_optional_fields(self):
        c=card();c['data']['first_mes']='';b=raw(c)
        revised=json.loads(revise_text(b,inspect_json(b)['raw_sha256'],{'description':'Harbor keeper.'}))
        self.assertEqual(revised['data']['first_mes'],'')
