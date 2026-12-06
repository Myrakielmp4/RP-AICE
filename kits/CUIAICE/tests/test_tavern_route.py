"""Synthetic source-preservation regression, not a native import test."""
import copy,json,unittest
from tavern_interchange import inspect_json, compare_readback, plan_reuse, revise_text
from test_tavern_interchange import card,book,raw
class TestLocalTavernRoute(unittest.TestCase):
    def test_exact_source_not_native_approval(self):
        source=card() if 'card'=='card' else {'entries':{'7':{'uid':7,'key':['dock'],'keysecondary':['storm'],'probability':30,'content':'Dock','disable':False,'order':10,'position':1}}}
        if 'card'=='card':
            source['data']['character_book']=book();source['data']['extensions']={'local_unknown':{'preserve':True}}
        report=plan_reuse(raw(source),'CUIAICE','2026-11-29',None)
        self.assertEqual(report['status'],'review_required')
        self.assertFalse(report['native_verified']);self.assertEqual(report['free_release_status'],'PROVISIONAL')
    def test_readback_detects_route_specific_loss(self):
        source=card() if 'card'=='card' else {'entries':{'7':{'uid':7,'key':['dock'],'keysecondary':['storm'],'probability':30,'content':'Dock','disable':False,'order':10,'position':1}}}
        if 'card'=='card':
            source['data']['character_book']=book();source['data']['extensions']={'local_unknown':{'preserve':True}};source['data']['system_prompt']='Private guidance';source['data']['creator_notes']='Separate notes'
            data=source['data'];path='/data/'+'alternate_greetings'
        else:
            data=source['entries']['7'];path='/entries/7/'+'alternate_greetings'
        before=raw(source);del data['alternate_greetings'];report=compare_readback(before,raw(source))
        self.assertIn({'path':path,'kind':'removed'},report['changes']);self.assertFalse(report['semantic_equivalence'])
