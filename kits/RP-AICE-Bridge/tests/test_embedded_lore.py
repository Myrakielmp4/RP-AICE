"""Synthetic cross-resource witnesses for explicit embedded book selection."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from bridge_core.portable_contract import create
from bridge_core.reverse import digest, plan_janitor_lore, partition_lore
from bridge_core.static_targets import plan_vflip_lore, build_vflip_lore
from bridge_core.conversion import convert, build
from bridge_core.vflip_target import plan_vflip
from bridge_core.lore_profiles import plan_lore_profile, build_lore_profile
from bridge_core.agnai_memory import plan_agnai, build_agnai
from bridge_core.risu_lore import plan_risu, build_risu


def fixture(v=3):
    s=create({'name':'Ada','description':'Archivist at the coast.','first_mes':'A bell rings.',
              'alternate_greetings':['The door opens.'],'creator_notes':'Private editorial notes.'})
    s['data']['character_book']={'name':'Harbor','extensions':{},'entries':[
        {'id':7,'name':'Pier','keys':['pier'],'content':'The pier opens at dawn.',
         'enabled':True,'insertion_order':10,'extensions':{},'position':'after_char'}]}
    if v==3:
        s.update(spec='chara_card_v3',spec_version='3.0')
        s['data'].update(group_only_greetings=['A group arrives.'],nickname='Archivist')
        s['data']['character_book']['entries'][0]['use_regex']=False
    return s


def req(s,v):
    return {'source':s,'source_format':f'ccv{v}-embedded','target_format':'st-world-info','target_profile':'sillytavern'}


def accept(p):
    return {'reviewed':True,'classification_reviewed':True,'source_sha256':p['source_sha256'],
            'candidate_sha256':p['candidate_sha256'],'accepted_losses':[x['path'] for x in p['losses']]}


def review(s,p,fmt):
    return {'source':s,'source_format':fmt,'reviewed':True,'classification_reviewed':True,
            'source_sha256':p['source_sha256'],'reviewed_draft_sha256':p['draft_sha256'],
            'resolutions':{x['path']:'Synthetic test acceptance only; retain source.' for x in p['review']}}


class EmbeddedLore(unittest.TestCase):
    def test_strict_adapters_same_payload_full_source(self):
        for v in (2,3):
            for plan,builder in ((plan_lore_profile,build_lore_profile),(plan_risu,build_risu),(plan_agnai,build_agnai)):
                with self.subTest(v=v,route=plan.__name__):
                    s=fixture(v);old=copy.deepcopy(s);r=req(s,v);p=plan(r)
                    raw=plan(dict(r,source=s['data']['character_book'],source_format=f'ccv{v}-book'))
                    self.assertEqual(p['candidate'],raw['candidate']);self.assertEqual(p['source_sha256'],digest(s))
                    self.assertEqual(p['mapping'][0]['source'],'/data/character_book/entries/0')
                    self.assertIn('@binding',{x['path'] for x in p['losses']})
                    self.assertTrue(all(x['path'].startswith(('/data/character_book/','@')) for x in p['losses']))
                    self.assertEqual(builder(dict(r,**accept(p)))['payload'],p['candidate']);self.assertEqual(s,old)
                    changed=copy.deepcopy(s);changed['data']['scenario']='Different branch.'
                    with self.assertRaises(ValueError):builder(dict(dict(r,**accept(p)),source=changed))
    def test_static_routes_explicit_selection(self):
        for v in (2,3):
            s=fixture(v);fmt=f'ccv{v}-embedded';old=copy.deepcopy(s)
            for planner in (convert,plan_vflip_lore,plan_janitor_lore):
                with self.subTest(v=v,route=planner.__name__):
                    p=planner(s,source_format=fmt);self.assertEqual(p['source_sha256'],digest(s));self.assertEqual(p['source_format'],fmt)
                    self.assertEqual(p['mapping'][0]['source'],'/data/character_book/entries/0')
                    self.assertIn('@binding',{x['path'] for x in p['review']});self.assertNotIn('Private editorial notes.',str(p['draft']))
                    self.assertEqual(s,old)
    def test_raw_book_explicit(self):
        for v in (2,3):
            b=fixture(v)['data']['character_book']
            for planner in (convert,plan_vflip_lore,plan_janitor_lore):
                p=planner(b,source_format=f'ccv{v}-book');self.assertEqual(p['mapping'][0]['source'],'/entries/0')
                self.assertEqual(p['source_sha256'],digest(b))
                with self.assertRaises(ValueError):planner(b)
    def test_vflip_and_janitor_source_bound_builds(self):
        s=fixture();fmt='ccv3-embedded';p=plan_vflip_lore(s,source_format=fmt);r=dict(review(s,p,fmt),lorebook=p['draft'])
        self.assertTrue(build_vflip_lore(r)['ready']);bad=dict(r);del bad['reviewed_draft_sha256'];self.assertFalse(build_vflip_lore(bad)['ready'])
        p=plan_janitor_lore(s,source_format=fmt);r=dict(review(s,p,fmt),**p['draft'],max_bytes=400000)
        self.assertTrue(partition_lore(r)['ready']);self.assertEqual(partition_lore(r)['parts'][0]['mapping'],{'/data/character_book/entries/0':'0'})
        changed=copy.deepcopy(s);changed['data']['name']='Different'
        self.assertFalse(partition_lore(dict(r,source=changed))['ready'])
    def test_saucepan_bound_build_and_disabled(self):
        s=fixture();b=s['data']['character_book'];b['entries'].append(dict(b['entries'][0],id=8,enabled=False,content='Hidden vault.'))
        p=convert(s,source_format='ccv3-embedded');self.assertNotIn('Hidden vault.',str(p['draft']));self.assertIn('/data/character_book/entries/1',{x['path'] for x in p['review']})
        r=dict(review(s,p,'ccv3-embedded'),draft=p['draft'],metadata={'short_description':'Coast','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]})
        self.assertTrue(build(r)['ready']);self.assertFalse(build(dict(r,source_format='ccv2-embedded'))['ready'])
        changed=copy.deepcopy(s);changed['data']['first_mes']='New opening.';self.assertFalse(build(dict(r,source=changed))['ready'])
    def test_legacy_mirrors_exact(self):
        s=fixture(2);s['name']=s['data']['name'];p=plan_vflip_lore(s,source_format='ccv2-embedded');self.assertEqual(p['source_sha256'],digest(s))
        s['name']='Conflicting';self.assertRaises(ValueError,plan_vflip_lore,s,source_format='ccv2-embedded')
    def test_bad_selectors_and_shapes(self):
        for change in ('missing','mismatch','unknown','duplicate','badversion'):
            s=fixture();b=s['data']['character_book']
            fmt='ccv3-embedded'
            if change=='missing':del s['data']['character_book']
            elif change=='mismatch':fmt='ccv2-embedded'
            elif change=='unknown':s['unknown_envelope']=True
            elif change=='duplicate':b['entries'].append(copy.deepcopy(b['entries'][0]))
            else:s['spec_version']='2.0'
            with self.subTest(change=change),self.assertRaises(ValueError):plan_vflip_lore(s,source_format=fmt)
    def test_script_and_regex_stay_out_of_literal_keys(self):
        s=fixture();e=s['data']['character_book']['entries'][0];e['use_regex']=True;e['keys']=['pier.*']
        self.assertEqual(plan_vflip_lore(s,source_format='ccv3-embedded')['draft']['entries'][0]['keys'],[])
        self.assertNotIn('Semantic cues:',convert(s,source_format='ccv3-embedded')['draft']['content'][0]['text'])
        e['extensions']['script']='opaque source';self.assertEqual(plan_janitor_lore(s,source_format='ccv3-embedded')['draft']['entries'],[])
    def test_card_vs_book_explicit(self):
        for v in (2,3):
            s=fixture(v);self.assertEqual(convert(s)['target_kind'],'companion');self.assertEqual(plan_vflip(s)['source_sha256'],digest(s))
            self.assertNotIn('The pier opens at dawn.',convert(s)['draft']['card'])
            self.assertEqual(convert(s,source_format=f'ccv{v}-embedded')['target_kind'],'lorebook')
    def test_pair_plan(self):
        from bridge_core.conversion import plan_card_resources
        for v in (2,3):
            for target in ('saucepan','vflip'):
                s=fixture(v);p=plan_card_resources({'source':s,'source_format':f'ccv{v}-embedded','target':target})
                self.assertEqual(p['character']['source_sha256'],p['lorebook']['source_sha256']);self.assertEqual(p['source_sha256'],digest(s))
                self.assertEqual(p['binding']['source'],'/data/character_book');self.assertFalse(p['binding']['attached']);self.assertFalse(p['native_verified']);self.assertEqual(p['free_release_status'],'PROVISIONAL')
    def test_cli_explicit_and_pair(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'source.json';f.write_text(json.dumps(fixture()))
            root=Path(__file__).resolve().parents[1]/'bridge.py'
            p=subprocess.run([sys.executable,str(root),'convert',str(f),'--source-format','ccv3-embedded'],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(json.loads(p.stdout)['target_kind'],'lorebook')
            f.write_text(json.dumps({'source':fixture(),'source_format':'ccv3-embedded','target':'vflip'}))
            p=subprocess.run([sys.executable,str(root),'plan-card-resources',str(f)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertFalse(json.loads(p.stdout)['binding']['attached'])

    def test_selected_source_cannot_be_omitted_at_build(self):
        s=fixture();p=convert(s,source_format='ccv3-embedded');r=dict(review(s,p,'ccv3-embedded'),draft=p['draft'],metadata={'short_description':'Coast','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]})
        del r['source'];self.assertFalse(build(r)['ready'])
        p=plan_janitor_lore(s,source_format='ccv3-embedded');r=dict(review(s,p,'ccv3-embedded'),**p['draft'],max_bytes=400000)
        del r['source'];self.assertFalse(partition_lore(r)['ready'])

    def test_pair_companion_source_bound_and_no_implicit_group_opening(self):
        from bridge_core.conversion import plan_card_resources
        s=fixture();p=plan_card_resources({'source':s,'source_format':'ccv3-embedded','target':'saucepan'})['character']
        self.assertIn('data.group_only_greetings',{x['path'] for x in p['review']})
        self.assertEqual(len(p['draft']['starting_scenarios']),2)
        r={'source':s,'draft':p['draft'],'reviewed':True,'classification_reviewed':True,'source_sha256':p['source_sha256'],'reviewed_draft_sha256':p['draft_sha256'],
           'resolutions':{x['path']:'Synthetic test acceptance only.' for x in p['review']},'metadata':{'short_description':'Coast','full_description':'A coastal archive mystery.','sus':False,'very_sus':False,'tags':[],'fandom_tags':[]}}
        self.assertTrue(build(r)['ready']);changed=copy.deepcopy(s);changed['data']['character_book']['entries'][0]['content']='Changed.'
        self.assertFalse(build(dict(r,source=changed))['ready']);self.assertFalse(build(dict(r,resolutions={}))['ready'])

    def test_explicit_raw_paths_for_omitted_controls(self):
        b=fixture(2)['data']['character_book'];b['entries'][0]['extensions']={'sticky':2};b['entries'][0]['keys']=['{{user}}']
        p=convert(b,source_format='ccv2-book');self.assertIn('/entries/0/extensions/sticky',{x['path'] for x in p['review']});self.assertIn('/entries/0/keys',{x['path'] for x in p['review']})
