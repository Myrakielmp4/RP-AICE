import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from bridge_core.lore_profiles import plan_lore_profile,build_lore_profile


def world():
    return {'entries':{'7':{'uid':7,'key':['café'],'keysecondary':['night','rain'],'comment':'Place','content':'A quiet café.','constant':False,'selective':True,'order':30,'position':4,'disable':False,'selectiveLogic':3,'probability':40,'useProbability':True,'depth':3,'role':1,'scanDepth':6,'caseSensitive':False,'matchWholeWords':True,'group':'places','groupWeight':60,'groupOverride':True,'excludeRecursion':True,'preventRecursion':False,'delayUntilRecursion':2,'sticky':3,'cooldown':4,'delay':1},'9':{'uid':9,'key':[],'keysecondary':[],'comment':'Rule','content':'Doors remain locked.','constant':True,'selective':False,'order':80,'position':0,'disable':True}}}

def req(source,src='st-world-info',target='ccv2-book'):
    return {'source':source,'source_format':src,'target_format':target,'target_profile':'sillytavern'}

def approve(r):
    p=plan_lore_profile(r)
    return dict(r,source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],reviewed=True,classification_reviewed=True,accepted_losses=[x['path'] for x in p['losses']])

class LoreProfiles(unittest.TestCase):
    def test_world_info_cannot_claim_embedded_card_output(self):
        for target in ('ccv2-embedded', 'ccv3-embedded'):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    plan_lore_profile(req(world(), target=target))

    def test_world_info_standalone_targets_remain_supported(self):
        for target in ('ccv2-book', 'ccv3-book', 'lorebook-v3'):
            with self.subTest(target=target):
                p=plan_lore_profile(req(world(), target=target))
                candidate=p['candidate']
                book=candidate['data'] if target=='lorebook-v3' else candidate
                self.assertEqual(len(book['entries']), 2)
                self.assertEqual('use_regex' in book['entries'][0], target!='ccv2-book')

    def test_roundtrip_advanced(self):
        w=world();b=build_lore_profile(approve(req(w)))['payload'];e=b['entries'][0]
        self.assertEqual(e['extensions']['selectiveLogic'],3)
        self.assertEqual(e['extensions']['delay_until_recursion'],2)
        self.assertEqual(e['extensions']['position'],4)
        self.assertFalse(b['entries'][1]['enabled'])
        back=build_lore_profile(approve(req(b,'ccv2-book','st-world-info')))['payload']
        for uid,e in w['entries'].items():
            for k,v in e.items():self.assertEqual(back['entries'][uid][k],v,(uid,k))
    def test_v3_literal_roundtrip(self):
        b=build_lore_profile(approve(req(world(),target='ccv3-book')))['payload']
        self.assertTrue(all(x['use_regex'] is False for x in b['entries']))
        self.assertEqual(build_lore_profile(approve(req(b,'ccv3-book','st-world-info')))['payload']['entries']['7']['key'],['café'])
        b['entries'][0]['use_regex']=True
        with self.assertRaises(ValueError):plan_lore_profile(req(b,'ccv3-book','st-world-info'))
    def test_four_secondary_modes(self):
        for mode in range(4):
            w=world();w['entries']['7']['selectiveLogic']=mode
            b=plan_lore_profile(req(w))['candidate'];self.assertEqual(b['entries'][0]['extensions']['selectiveLogic'],mode)
            self.assertEqual(plan_lore_profile(req(b,'ccv2-book','st-world-info'))['candidate']['entries']['7']['selectiveLogic'],mode)
    def test_missing_and_duplicate_identity(self):
        w=world();w['entries']['9']['uid']=7
        with self.assertRaises(ValueError):plan_lore_profile(req(w))
        b=plan_lore_profile(req(world()))['candidate'];del b['entries'][0]['id'];b['entries'][1]['id']=0
        p=plan_lore_profile(req(b,'ccv2-book','st-world-info'));self.assertEqual(set(p['candidate']['entries']),{'0','1'})
        b['entries'][0]['id']=0
        with self.assertRaises(ValueError):plan_lore_profile(req(b,'ccv2-book','st-world-info'))
    def test_unknown_controls_and_active_automation_refused(self):
        for k,v in [('unknown',1),('automationId','run'),('vectorized',True),('triggers',['normal']),('ignoreBudget',True)]:
            w=world();w['entries']['7'][k]=v
            with self.assertRaises(ValueError):plan_lore_profile(req(w))
        b=plan_lore_profile(req(world()))['candidate'];b['entries'][0]['extensions']['vendor']=1
        with self.assertRaises(ValueError):plan_lore_profile(req(b,'ccv2-book','st-world-info'))
    def test_invalid_activation_rejected(self):
        for k,v in [('probability',101),('selectiveLogic',4),('depth',True),('key',['/a/i']),('key',['{{user}}']),('content','@@activate\nText'),('keysecondary',[]),('position',7)]:
            w=world();w['entries']['7'][k]=v
            with self.assertRaises(ValueError):plan_lore_profile(req(w))
    def test_book_global_settings_review(self):
        b=plan_lore_profile(req(world()))['candidate'];b.update(name='Book',token_budget=500,scan_depth=4,recursive_scanning=True)
        r=req(b,'ccv2-book','st-world-info');p=plan_lore_profile(r)
        self.assertEqual({x['path'] for x in p['losses']},{'/name','/token_budget','/scan_depth','/recursive_scanning'})
        a=approve(r);self.assertTrue(build_lore_profile(a)['ready'])
        with self.assertRaises(ValueError):build_lore_profile(dict(a,accepted_losses=[]))
        b['entries'][0]['priority']=9
        with self.assertRaises(ValueError):plan_lore_profile(r)
    def test_conflicting_extensions(self):
        b=plan_lore_profile(req(world()))['candidate'];b['entries'][0]['case_sensitive']=True
        with self.assertRaises(ValueError):plan_lore_profile(req(b,'ccv2-book','st-world-info'))
        del b['entries'][0]['case_sensitive'];b['entries'][0]['position']='before_char'
        with self.assertRaises(ValueError):plan_lore_profile(req(b,'ccv2-book','st-world-info'))
    def test_no_mutation_and_review_binding(self):
        w=world();r=req(w);before=copy.deepcopy(r);p=plan_lore_profile(r);p['candidate']['entries'][0]['keys'].append('other');self.assertEqual(r,before)
        a=approve(r)
        for k in ('reviewed','classification_reviewed','source_sha256','candidate_sha256','target_profile'):
            with self.assertRaises(ValueError):build_lore_profile(dict(a,**{k:False}))
        a['source']['entries']['7']['content']='Changed'
        with self.assertRaises(ValueError):build_lore_profile(a)
    def test_st_export_hybrid_book_requires_explicit_source(self):
        b=plan_lore_profile(req(world()))['candidate'];del b['extensions']
        for e in b['entries']:e['use_regex']=True
        with self.assertRaises(ValueError):plan_lore_profile(req(b,'ccv2-book','st-world-info'))
        r=req(b,'st-character-book','st-world-info');p=plan_lore_profile(r)
        self.assertEqual({x['path'] for x in p['losses']},{'/entries/0/use_regex','/entries/1/use_regex'})
        self.assertEqual(build_lore_profile(approve(r))['payload']['entries']['7']['key'],['café'])
        b['entries'][0]['keys']=['/actual regex/i']
        with self.assertRaises(ValueError):plan_lore_profile(r)
    def test_verified_mirror_and_scan_sources(self):
        w=world();e=w['entries']['7'];e.update(matchPersonaDescription=True,matchScenario=True,matchCreatorNotes=False,extensions={'probability':40,'match_persona_description':True})
        b=plan_lore_profile(req(w))['candidate'];self.assertTrue(b['entries'][0]['extensions']['match_persona_description'])
        self.assertTrue(plan_lore_profile(req(b,'ccv2-book','st-world-info'))['candidate']['entries']['7']['matchScenario'])
        for ext in ({'probability':50},{'vendor':1},{'sticky':False},{'match_character_personality':True}):
            e['extensions']=ext
            with self.assertRaises(ValueError):plan_lore_profile(req(w))
    def test_null_probability_requires_explicit_disabled_roll(self):
        w=world();e=w['entries']['7'];e['probability']=None;del e['useProbability']
        with self.assertRaises(ValueError):plan_lore_profile(req(w))
        e['useProbability']=False
        self.assertIsNone(plan_lore_profile(req(w))['candidate']['entries'][0]['extensions']['probability'])
    def test_reject_original_data_and_empty_books(self):
        w=world();w['originalData']={}
        with self.assertRaises(ValueError):plan_lore_profile(req(w))
        with self.assertRaises(ValueError):plan_lore_profile(req({'entries':{}}))
    def test_cli_no_overwrite(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);f=t/'request.json';o=t/'output.json';f.write_text(json.dumps(approve(req(world()))))
            def run(*a):return subprocess.run([sys.executable,str(root/'bridge.py'),*map(str,a)],capture_output=True,text=True)
            a=run('plan-lore-profile',f);self.assertEqual(a.returncode,0,a.stdout+a.stderr)
            a=run('build-lore-profile',f,'--output',o);self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertEqual(json.loads(o.read_text())['entries'][0]['id'],7)
            self.assertNotEqual(run('build-lore-profile',f,'--output',o).returncode,0)


class CommunityStaticRouteTests(unittest.TestCase):
    def test_hybrid_conflict_blocks_static_source_and_conversion(self):
        from bridge_core.lore_profiles import static_lore_source
        from bridge_core.conversion import convert
        w=world();e=w['entries']['7'];e.update(id=7,keys=['café'],secondary_keys=['night','rain'],enabled=True)
        self.assertEqual(len(static_lore_source(w)[4]),2)
        for field,value in [('id',8),('keys',['other']),('secondary_keys',[]),('enabled',False)]:
            with self.subTest(field=field):
                bad=copy.deepcopy(w);bad['entries']['7'][field]=value
                with self.assertRaises(ValueError):static_lore_source(bad)
                with self.assertRaises(ValueError):convert(bad,name='Harbor')
