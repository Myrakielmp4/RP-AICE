import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_shared_resources import roster,row
from test_embedded_lore import fixture
from bridge_core.reverse import digest
from bridge_core.shared_resources import plan_shared_export,build_shared_export


def request(target='vflip',mode='independent',inventory=None,consumers=None):
    return dict(inventory=roster() if inventory is None else inventory,book_id='harbor',carrier_id='harbor',target=target,mode=mode,consumers=['a','b'] if consumers is None else consumers)


def reviewed(r,review=None):
    p=plan_shared_export(r)
    return dict(request=r,plan_sha256=p['plan_sha256'],reviewed=True,classification_reviewed=True,association_reviews={a:'Synthetic review; no actual native verification.' for a in r['consumers']},review={} if review is None else review)


def adapter_review(p):
    if 'losses' in p:return {'accepted_losses':[x['path'] for x in p['losses']]}
    review={'reviewed_draft_sha256':p['draft_sha256'],'resolutions':{x['path']:'Synthetic test acceptance only.' for x in p['review']}}
    return review

class SharedExports(unittest.TestCase):
    def test_independent_one_book_two_associations(self):
        r=request();p=plan_shared_export(r);self.assertEqual(p['consumers'],['a','b']);self.assertEqual(p['unselected_consumers'],[])
        q=p['conversion']['plan'];a=adapter_review(q);a['lorebook']=q['draft'];b=build_shared_export(reviewed(r,a));self.assertEqual(len(b['artifacts']),1);self.assertEqual(b['artifacts'][0]['payload'],q['draft']);self.assertEqual([x['consumer'] for x in b['associations']],['a','b']);self.assertTrue(all(not x['attached'] for x in b['associations']));self.assertEqual(b['free_release_status'],'PROVISIONAL');self.assertFalse(b['native_verified'])
    def test_strict_routes_delegate(self):
        for target in ('sillytavern','risu','agnai'):
            with self.subTest(target=target):
                r=request(target);p=plan_shared_export(r)['conversion']['plan'];b=build_shared_export(reviewed(r,adapter_review(p)));self.assertEqual(b['artifacts'][0]['payload'],p['candidate'])
                if p['losses']:
                    with self.assertRaises(ValueError):build_shared_export(reviewed(r,{'accepted_losses':[]}))
    def test_saucepan_build_once(self):
        r=request('saucepan');p=plan_shared_export(r)['conversion']['plan'];a=adapter_review(p);a.update(draft=p['draft'],metadata={'short_description':'Coast','nsfw':False,'very_nsfw':False,'tags':[],'fandom_tags':[]});b=build_shared_export(reviewed(r,a));self.assertEqual(len(b['artifacts']),1);self.assertEqual(len(b['artifacts'][0]['payload']['content']),1);self.assertEqual(len(b['associations']),2)
    def test_janitor_partition_reuse(self):
        r=request('janitor');p=plan_shared_export(r)['conversion']['plan'];a=adapter_review(p);a.update(entries=p['draft']['entries'],max_bytes=400000);b=build_shared_export(reviewed(r,a));self.assertEqual(len(b['artifacts']),1);self.assertTrue(b['artifacts'][0]['payload']['entries']['0']['disable']);self.assertEqual(b['associations'][0]['artifacts'],b['associations'][1]['artifacts'])
    def test_embedded_same_edition_retains_all_fields(self):
        inv=roster();a=inv['resources'][0];a['source']['data']['extensions']['local']={'keep':True};a['source']['name']=a['source']['data']['name'];del a['source']['data']['character_book'];del a['embedded_book_id'];del a['embedded_book_scope'];a['depends_on']=['harbor'];before=copy.deepcopy(inv)
        r=request('tavern-card','embedded',inv);p=plan_shared_export(r);self.assertEqual([x['action'] for x in p['projections']],['embed','retain']);b=build_shared_export(reviewed(r));self.assertEqual(inv,before);self.assertEqual(len(b['artifacts']),2);by={x['id']:x['payload'] for x in b['artifacts']};expect=copy.deepcopy(a['source']);expect['data']['character_book']=inv['resources'][2]['source'];self.assertEqual(by['a'],expect);self.assertEqual(by['b'],inv['resources'][1]['source']);self.assertTrue(all(not x['attached'] for x in b['associations']))
    def test_cannot_overwrite_different_embedded_book(self):
        inv=roster();a=inv['resources'][0];a['embedded_book_id']='private';a['embedded_book_scope']='character:a';a['depends_on']=['harbor'];self.assertRaises(ValueError,plan_shared_export,request('tavern-card','embedded',inv))
    def test_edition_mismatch(self):
        inv=roster();a=inv['resources'][0];a['source']=fixture(2);del a['source']['data']['character_book'];a['format']='ccv2-card';del a['embedded_book_id'];del a['embedded_book_scope'];a['depends_on']=['harbor'];self.assertRaises(ValueError,plan_shared_export,request('tavern-card','embedded',inv))
    def test_missing_associations_and_duplicate_consumers(self):
        for ids in ([],['a','a'],['a','world'],['unknown']):self.assertRaises(ValueError,plan_shared_export,request(consumers=ids))
        p=plan_shared_export(request(consumers=['a']));self.assertEqual(p['unselected_consumers'],['b'])
    def test_binding_review_and_stale_plan_required(self):
        r=request('tavern-card','embedded');a=reviewed(r);del a['association_reviews']['b'];self.assertRaises(ValueError,build_shared_export,a)
        a=reviewed(r);r['inventory']['resources'][0]['source']['data']['scenario']='changed';self.assertRaises(ValueError,build_shared_export,a)
    def test_source_override_rejected(self):
        r=request();p=plan_shared_export(r)['conversion']['plan'];a=adapter_review(p);a.update(lorebook=p['draft'],source={});self.assertRaises(ValueError,build_shared_export,reviewed(r,a))
    def test_invalid_draft_does_not_release_payload(self):
        r=request();p=plan_shared_export(r)['conversion']['plan'];a=adapter_review(p);a['lorebook']=copy.deepcopy(p['draft']);a['lorebook']['entries'][0]['enabled']=True;a['reviewed_draft_sha256']=digest(a['lorebook']);self.assertRaises(ValueError,build_shared_export,reviewed(r,a))
    def test_direct_world_info_reuse(self):
        w={'entries':{'7':{'uid':7,'key':['pier'],'content':'At dawn.','order':10,'position':1}}};inv=roster();inv['resources']=[row('harbor','lorebook',w,'st-world-info'),row('a','character',{'name':'Ada'},scope='character:a',deps=['harbor'])];r=request('sillytavern',inventory=inv,consumers=['a']);b=build_shared_export(reviewed(r));self.assertEqual(b['artifacts'][0]['payload'],w);self.assertFalse(b['native_verified'])
    def test_cli_no_overwrite(self):
        r=request('tavern-card','embedded');a=reviewed(r)
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input.json';out=Path(d)/'out.json';src.write_text(json.dumps(a));cmd=[sys.executable,'bridge.py','build-shared-export',str(src),'--output',str(out)];p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(len(json.loads(out.read_text())['artifacts']),2);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
    def test_plan_exposes_stable_review_digest(self):
        r=request();p=plan_shared_export(r);self.assertEqual(p['plan_sha256'],digest({k:v for k,v in p.items() if k!='plan_sha256'}));self.assertEqual(plan_shared_export(r),p)
    def test_embedded_v2_from_book_carrier(self):
        a=fixture(2);book=copy.deepcopy(a['data']['character_book']);del a['data']['character_book'];inv={'coverage':'complete','resources':[row('a','character',a,'ccv2-card','character:a',deps=['harbor']),row('harbor','lorebook',book,'ccv2-book')]};r=request('tavern-card','embedded',inv,['a']);b=build_shared_export(reviewed(r));self.assertEqual(b['artifacts'][0]['payload']['data']['character_book'],book)
    def test_cross_scope_association_refused(self):
        inv=roster();inv['resources'][1]['branch']='other';self.assertRaises(ValueError,plan_shared_export,request(inventory=inv))
    def test_janitor_project_budget_ceiling(self):
        r=request('janitor');p=plan_shared_export(r)['conversion']['plan'];a=adapter_review(p);a.update(entries=p['draft']['entries'],max_bytes=400001);self.assertRaises(ValueError,build_shared_export,reviewed(r,a))
    def test_multiple_parts_shared_without_copying(self):
        inv=roster()
        for row_ in inv['resources'][:3]:
            book=row_['source']['data']['character_book'] if row_['kind']=='character' else row_['source'];book['entries'].append(dict(book['entries'][0],id=8,content='Second location.'))
        r=request('janitor',inventory=inv);p=plan_shared_export(r)['conversion']['plan'];a=adapter_review(p);a.update(entries=p['draft']['entries'],max_bytes=600);b=build_shared_export(reviewed(r,a));self.assertEqual(len(b['artifacts']),2);self.assertEqual(b['associations'][0]['artifacts'],b['associations'][1]['artifacts']);self.assertTrue(all(x['sha256']==digest(x['payload']) for x in b['artifacts']))
    def test_cli_writes_only_native_payloads(self):
        r=request('tavern-card','embedded');a=reviewed(r)
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input.json';out=Path(d)/'exports';src.write_text(json.dumps(a));cmd=[sys.executable,'bridge.py','build-shared-export',str(src),'--artifacts-dir',str(out)];p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);result=json.loads(p.stdout);self.assertEqual(sorted(x.name for x in out.iterdir()),['artifact-001.json','artifact-002.json']);self.assertEqual([json.loads((out/x['filename']).read_text()) for x in result['artifacts']],[x['payload'] for x in result['artifacts']]);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
    def test_cli_failed_review_writes_nothing(self):
        r=request('tavern-card','embedded');a=reviewed(r);del a['association_reviews']['b']
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input.json';out=Path(d)/'exports';src.write_text(json.dumps(a));p=subprocess.run([sys.executable,'bridge.py','build-shared-export',str(src),'--artifacts-dir',str(out)],capture_output=True,text=True);self.assertNotEqual(p.returncode,0);self.assertFalse(out.exists())
    def test_janitor_preserves_part_source_mapping(self):
        r=request('janitor');p=plan_shared_export(r);q=p['conversion']['plan'];a=adapter_review(q);a.update(entries=q['draft']['entries'],max_bytes=400000);b=build_shared_export(reviewed(r,a));self.assertEqual(b['book_sha256'],p['book_sha256']);self.assertEqual(b['artifacts'][0]['mapping'],{'/entries/0':'0'});self.assertEqual(b['carrier_id'],'harbor');self.assertEqual(b['source_path'],'');self.assertEqual(b['target'],'janitor')
    def test_embedded_projection_keeps_provenance(self):
        r=request('tavern-card','embedded');p=plan_shared_export(r);b=build_shared_export(reviewed(r));self.assertEqual(b['book_sha256'],p['book_sha256']);self.assertEqual(b['artifacts'][0]['mapping'],[{'source':'','target':'/data/character_book'}]);self.assertEqual(b['mode'],'embedded')
