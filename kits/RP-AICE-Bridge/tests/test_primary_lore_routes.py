"""Regression witnesses for direct primary-target lore migration (no native runtime)."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from bridge_core.reverse import digest, partition_lore
from bridge_core.static_targets import plan_vflip_lore, build_vflip_lore
from bridge_core.conversion import convert, build
from bridge_core.import_formats import inspect_external


def book():
    return {'spec':'lorebook_v3','data':{'name':'Harbor','extensions':{},'entries':[
        {'id':7,'name':'Pier','keys':['pier'],'content':'The pier opens at dawn.',
         'enabled':True,'insertion_order':10,'extensions':{},'use_regex':False},
        {'id':8,'name':'Vault','keys':['vault'],'content':'A secret lock.',
         'enabled':False,'insertion_order':20,'extensions':{},'use_regex':False}]}}


def approved(source, p, field='draft'):
    return {'source':copy.deepcopy(source),'source_sha256':p['source_sha256'],
            'reviewed':True,'classification_reviewed':True,
            field:copy.deepcopy(p['draft']),
            'reviewed_draft_sha256':digest(p['draft']),
            'resolutions':{x['path']:'Retain source and manually resolve activation.' for x in p['review']}}


class PrimaryLoreRoutes(unittest.TestCase):
    def test_v3_inspection(self):
        self.assertEqual(inspect_external(book())['kind'],'lorebook_v3')
        self.assertTrue(inspect_external(book())['shape_ok'])
        s=book();s['vendor']=True
        self.assertFalse(inspect_external(s)['shape_ok'])

    def test_vflip_direct(self):
        s=book();old=copy.deepcopy(s);p=plan_vflip_lore(s)
        self.assertEqual(p['source_sha256'],digest(s));self.assertEqual(s,old);self.assertEqual(p['draft_sha256'],digest(p['draft']))
        self.assertEqual(p['mapping'][0]['source'],'/data/entries/0')
        self.assertEqual([e['enabled'] for e in p['draft']['entries']],[False,False])
        self.assertEqual(p['draft']['entries'][0]['keys'],['pier'])
        self.assertTrue(build_vflip_lore(approved(s,p,'lorebook'))['ready'])

    def test_saucepan_direct(self):
        s=book();old=copy.deepcopy(s);p=convert(s)
        self.assertEqual(p['source_sha256'],digest(s));self.assertEqual(s,old);self.assertEqual(p['draft_sha256'],digest(p['draft']))
        self.assertEqual(p['mapping'][0]['source'],'/data/entries/0')
        self.assertEqual(len(p['draft']['content']),1)
        self.assertNotIn('secret lock',str(p['draft']))
        self.assertIn('/data/entries/1',{x['path'] for x in p['review']})

    def test_saucepan_script_withheld_world_info(self):
        s={'entries':{'0':{'content':'Do not convert this.','key':['port'],'activationScript':'code'},
                      '1':{'content':'@@activate\nHidden.','key':['port']},
                      '2':{'content':'Visible.','key':['port']}}}
        p=convert(s,'Harbor');self.assertEqual(len(p['draft']['content']),1)
        self.assertEqual(p['mapping'][0]['source'],'entries.2')

    def test_dynamic_keys_never_pass_as_literal(self):
        for k in ('{{user}}','/gate/i',' gate '):
            s={'entries':{'0':{'content':'Gate.','key':[k]}}}
            p=plan_vflip_lore(s,'Harbor')
            self.assertEqual(p['draft']['entries'][0]['keys'],[])
            r=approved(s,p,'lorebook');r['name']='Harbor';r['lorebook']['entries'][0]['keys']=[k];r['reviewed_draft_sha256']=digest(r['lorebook'])
            self.assertFalse(build_vflip_lore(r)['ready'])
            self.assertNotIn('Semantic cues:',convert(s,'Harbor')['draft']['content'][0]['text'])
            req={'name':'Harbor','max_bytes':400000,'reviewed':True,'entries':[{'source_id':'1','title':'Gate','text':'Gate.','keys':[k]}]}
            with self.assertRaises(ValueError):partition_lore(req)

    def test_no_decorators_in_reviewed_vflip(self):
        s=book();p=plan_vflip_lore(s);r=approved(s,p,'lorebook')
        r['lorebook']['entries'][0]['content']='@@activate\nA.'
        r['reviewed_draft_sha256']=digest(r['lorebook'])
        self.assertFalse(build_vflip_lore(r)['ready'])

    def test_v3_regex_controls_withheld_from_keys(self):
        s=book();s['data']['entries'][0]['use_regex']=True
        self.assertEqual(plan_vflip_lore(s)['draft']['entries'][0]['keys'],[])
        self.assertNotIn('Semantic cues:',convert(s)['draft']['content'][0]['text'])

    def test_invalid_disabled_and_duplicate_id(self):
        bad=[{'entries':{'0':{'content':'A','key':['a'],'disable':'true'}}},
             {'entries':{'0':{'uid':7,'content':'A','key':['a']},'1':{'uid':7,'content':'B','key':['b']}}}]
        for s in bad:
            with self.subTest(s=s):
                for f in (convert,plan_vflip_lore):
                    with self.assertRaises(ValueError):f(s,'Harbor')

    def test_explicit_control_paths(self):
        s=book();s['data']['entries'][0].update(selective=True,secondary_keys=['rain'],extensions={'sticky':2})
        p=plan_vflip_lore(s)
        paths={x['path'] for x in p['review']}
        for k in ('selective','secondary_keys','extensions'):
            self.assertIn('/data/entries/0/'+k,paths)
        self.assertEqual(p['draft']['entries'][0]['secondary']['any'],[])

    def test_source_bound_saucepan_build(self):
        s=book();p=convert(s);r=approved(s,p)
        r['metadata']={'short_description':'Coast','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
        self.assertTrue(build(r)['ready'])
        for change in ('source','draft','resolutions','classification_reviewed'):
            bad=copy.deepcopy(r)
            if change=='source':bad['source']['data']['entries'][0]['content']='Changed.'
            elif change=='draft':bad['draft']['content'][0]['text']='Changed.'
            elif change=='resolutions':bad['resolutions'].pop(next(iter(bad['resolutions'])))
            else:bad[change]=False
            with self.subTest(change=change):self.assertFalse(build(bad)['ready'])

    def test_janitor_plan_and_partition(self):
        from bridge_core.reverse import plan_janitor_lore
        s=book();p=plan_janitor_lore(s);self.assertEqual(p['draft_sha256'],digest(p['draft']));self.assertEqual(p['draft']['entries'][0]['source_id'],'/data/entries/0')
        self.assertEqual(len(p['draft']['entries']),2)
        r=approved(s,p);r.update(p['draft'],max_bytes=400000)
        result=partition_lore(r);self.assertTrue(result['ready'],result)
        self.assertTrue(all(e['disable'] for part in result['parts'] for e in part['payload']['entries'].values()))
        self.assertEqual(result['parts'][0]['mapping'],{'/data/entries/0':'0','/data/entries/1':'1'})
        for change in ('source','entry','resolution','omit'):
            bad=copy.deepcopy(r)
            if change=='source':bad['source']['data']['entries'][0]['content']='Changed.'
            elif change=='entry':bad['entries'][0]['text']='Changed.'
            elif change=='resolution':bad['resolutions']={}
            else:
                bad['entries'].pop();bad['reviewed_draft_sha256']=digest({'name':bad['name'],'entries':bad['entries']})
            with self.subTest(change=change):self.assertFalse(partition_lore(bad)['ready'])

    def test_janitor_cli_plan(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'source.json';path.write_text(json.dumps(book()))
            cmd=[sys.executable,str(Path(__file__).resolve().parents[1]/'bridge.py'),'plan-janitor-lorebook',str(path)]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertEqual(json.loads(r.stdout)['draft']['name'],'Harbor')

    def test_distinct_memo_and_extension_paths(self):
        s=book();s['data']['entries'][0].update(comment='Different memo',extensions={'sticky':2,'vendor/key':True})
        p=plan_vflip_lore(s);paths={x['path']:x['reason'] for x in p['review']}
        self.assertIn('/data/entries/0/comment',paths)
        self.assertIn('/data/entries/0/extensions/sticky',paths)
        self.assertIn('/data/entries/0/extensions/vendor~1key',paths)
        self.assertIn('tim',paths['/data/entries/0/extensions/sticky'].lower())
        p=convert(s);self.assertIn('/data/entries/0/comment',{x['path'] for x in p['review']})

    def test_unsafe_legacy_key_path(self):
        p=convert({'entries':{'0':{'content':'Gate.','key':['{{user}}']}}},'Harbor')
        self.assertIn('entries.0.key',{x['path'] for x in p['review']})
        self.assertNotIn('entries.0.keys',{x['path'] for x in p['review']})

    def test_mixed_entry_map_keys_rejected(self):
        s={'entries':{0:{'content':'A','key':['a']},'0':{'content':'B','key':['b']}}}
        with self.assertRaises(ValueError):plan_vflip_lore(s,'Harbor')

    def test_native_source_shape_validated(self):
        s={'schema':'vflip_lorebook_v1','schema_version':1,'name':'Harbor','entries':[{'content':'A','keys':['a']}]}
        from bridge_core.reverse import plan_janitor_lore
        with self.assertRaises(ValueError):plan_janitor_lore(s)

    def test_janitor_no_decorator(self):
        req={'name':'Harbor','max_bytes':400000,'reviewed':True,'entries':[{'source_id':'1','title':'Gate','text':'@@activate\nGate.','keys':['gate']}]}
        with self.assertRaises(ValueError):partition_lore(req)
