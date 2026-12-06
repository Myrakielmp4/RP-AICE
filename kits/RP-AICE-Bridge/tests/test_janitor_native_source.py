import copy, unittest
from bridge_core.lore_profiles import static_lore_source

def entry(**kw):
    return dict(category='general',content='The pier opens at dawn.',enabled=True,id='native-a',key=['pier'],keysRaw='pier',minMessages=0,priority=1,probability=100,insertion_order=10,keywordsRaw='') | kw

class NativeArrayInventory(unittest.TestCase):
    def test_exact_native_array(self):
        data=[entry(comment='Harbor',content='Café\r\nPier. '),entry(id='native-b',enabled=False)]
        old=copy.deepcopy(data);kind,root,prefix,field,rows=static_lore_source(data)
        self.assertEqual(kind,'janitor_native_lorebook')
        self.assertEqual((prefix,field),('','entries'))
        self.assertEqual([x['path'] for x in rows],['/0','/1'])
        self.assertEqual([x['legacy_path'] for x in rows],['/0','/1'])
        self.assertEqual(rows[0]['body'],'Café\r\nPier. ')
        self.assertEqual(rows[0]['title'],'Harbor')
        self.assertEqual(rows[1]['title'],'Entry 1')
        self.assertEqual(rows[0]['keys'],['pier']);self.assertTrue(rows[1]['disabled'])
        self.assertEqual(root['entries'],data);self.assertEqual(data,old)
    def test_explicit_and_absent_constant_not_normalized(self):
        data=[entry(constant=True),entry(id='b',constant=False),entry(id='c')]
        rows=static_lore_source(data)[-1]
        self.assertIs(rows[0]['entry']['constant'],True);self.assertIs(rows[1]['entry']['constant'],False)
        self.assertNotIn('constant',rows[2]['entry'])
    def test_special_keys_and_dynamic_content(self):
        data=[entry(key=['{{user}}']),entry(id='b',useRegex=True),entry(id='c',scriptSource='return {}'),entry(id='d',content='@@depth 1\nText')]
        rows=static_lore_source(data)[-1]
        self.assertTrue(rows[0]['unsafe_keys']);self.assertTrue(rows[1]['unsafe_keys'])
        self.assertEqual(rows[0]['keys'],[]);self.assertTrue(rows[2]['dynamic']);self.assertTrue(rows[3]['dynamic'])
    def test_invalid_shapes_rejected(self):
        for data in ([],[{}],[1],[entry(id=1)],[entry(enabled=1)],[entry(probability=101)],[entry(minMessages=-1)],[entry(category='')],[entry(keysRaw=[])],[entry(key=[1])],[entry(content=' ')],[entry(constant=1)],[entry(uid='1')]):
            with self.subTest(data=data),self.assertRaises(ValueError):static_lore_source(data)
    def test_casefold_duplicate_and_alias_conflicts(self):
        for data in ([entry(id='a'),entry(id='A')],[entry(disable=True)],[entry(keys=['other'])]):
            with self.subTest(data=data),self.assertRaises(ValueError):static_lore_source(data)
    def test_legacy_explicit_standard_format_not_reinterpreted(self):
        with self.assertRaises(ValueError):static_lore_source([entry()], 'ccv2-book')


from bridge_core.conversion import convert, build
from bridge_core.static_targets import plan_vflip_lore, build_vflip_lore
from bridge_core.reverse import digest, plan_janitor_lore
from bridge_core.import_formats import inspect_external
from test_primary_lore_routes import approved


class NativeArrayRoutes(unittest.TestCase):
    def sample(self):
        return [entry(comment='Pier',content='Café at dawn. ',constant=True),
                entry(id='b',content='Private vault.',enabled=False),
                entry(id='c',content='A smith repairs tools.',key=['smith']),
                entry(id='d',content='A signal.',key=['{{user}}']),
                entry(id='e',content='Code-only entry.',scriptSource='return {}')]
    def test_inspection_requires_native_baseline(self):
        self.assertTrue(inspect_external([entry()])['shape_ok'])
        self.assertEqual(inspect_external([entry()])['kind'],'janitor_native_lorebook')
        self.assertFalse(inspect_external([{'key':['pier'],'content':'text'}])['shape_ok'])
        self.assertFalse(inspect_external([entry(enabled=1)])['shape_ok'])
    def test_source_names_and_same_format(self):
        for route in (convert,plan_vflip_lore):
            with self.subTest(route=route.__name__),self.assertRaises(ValueError):route([entry()])
        with self.assertRaises(ValueError):plan_janitor_lore([entry()],'Harbor')
    def test_vflip_static_draft_and_controls(self):
        source=self.sample();old=copy.deepcopy(source);p=plan_vflip_lore(source,'Harbor')
        self.assertEqual(p['source_sha256'],digest(source));self.assertEqual(source,old)
        self.assertEqual([x['source'] for x in p['mapping']],['/0','/1','/2','/3'])
        self.assertEqual([x['content'] for x in p['draft']['entries']],[e['content'] for e in source[:4]])
        self.assertTrue(all(not e['enabled'] for e in p['draft']['entries']))
        self.assertEqual(p['draft']['entries'][3]['keys'],[])
        paths={x['path']:x['reason'] for x in p['review']}
        self.assertIn('always-on',paths['/0/constant'])
        self.assertIn('absent',paths['/2'])
        for path in ('/0/id','/0/priority','/0/keysRaw','/0/keywordsRaw','/3/key','/4'):
            self.assertIn(path,paths)
        self.assertFalse(p['native_verified'])
    def test_saucepan_withholds_disabled_and_dynamic(self):
        source=self.sample();p=convert(source,'Harbor')
        self.assertEqual(p['source_sha256'],digest(source))
        self.assertEqual([x['source'] for x in p['mapping']],['/0','/2','/3'])
        self.assertEqual([x['text'] for x in p['draft']['content']],['Semantic cues: pier\n'+source[0]['content'],'Semantic cues: smith\n'+source[2]['content'],source[3]['content']])
        paths={x['path']:x['reason'] for x in p['review']}
        self.assertIn('always-on',paths['/0/constant']);self.assertIn('absent',paths['/2'])
        for path in ('/1','/3/key','/4','/0/keysRaw','/0/id','/0/insertion_order'):
            self.assertIn(path,paths)
        self.assertFalse(p['replacement_allowed'])
    def test_source_bound_builds(self):
        source=[entry(comment='Pier',constant=False)]
        p=plan_vflip_lore(source,'Harbor');r=approved(source,p,'lorebook');r['name']='Harbor'
        self.assertTrue(build_vflip_lore(r)['ready'],build_vflip_lore(r)['errors'])
        nohash=copy.deepcopy(r);del nohash['reviewed_draft_sha256'];self.assertFalse(build_vflip_lore(nohash)['ready'])
        bad=copy.deepcopy(r);bad['source'][0]['priority']=2;self.assertFalse(build_vflip_lore(bad)['ready'])
        p=convert(source,'Harbor');r=approved(source,p);r['name']='Harbor'
        r['metadata']={'short_description':'Coast','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]}
        built=build(r);self.assertTrue(built['ready'],built['errors']);self.assertEqual(built['payload']['access_level'],'private')
        bad=copy.deepcopy(r);del bad['resolutions']['/0/priority'];self.assertFalse(build(bad)['ready'])
    def test_cli_native_source(self):
        import json,subprocess,sys,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'source.json';src.write_text(json.dumps([entry()]))
            root=Path(__file__).resolve().parents[1]
            for command,args in [('inspect-source',[]),('convert',['--name','Harbor']),('plan-vflip-lorebook',['--name','Harbor'])]:
                result=subprocess.run([sys.executable,str(root/'bridge.py'),command,str(src),*args],capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                v=json.loads(result.stdout);self.assertEqual(v.get('source_kind',v.get('kind')),'janitor_native_lorebook')
