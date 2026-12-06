import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_embedded_lore import fixture
from bridge_core.reverse import digest
from bridge_core.shared_resources import audit, impact, plan_shared_lore


def row(ident,kind,source,fmt='opaque',scope='world',deps=(),**kwargs):
    return dict(id=ident,kind=kind,source=source,format=fmt,universe='Harbor',branch='main',scope=scope,depends_on=list(deps),**kwargs)


def roster():
    a=fixture(3);b=copy.deepcopy(a);b['data']['name']='Bea'
    book=copy.deepcopy(a['data']['character_book'])
    return {'coverage':'partial','resources':[
        row('a','character',a,'ccv3-card','character:a',embedded_book_id='harbor',embedded_book_scope='world'),
        row('b','character',b,'ccv3-card','character:b',embedded_book_id='harbor',embedded_book_scope='world'),
        row('harbor','lorebook',book,'ccv3-book'),
        row('world','world',{'name':'Harbor'},deps=['a','b']),
        row('script','script',{'code':'opaque'},deps=['world']),
    ]}

class SharedResources(unittest.TestCase):
    def test_exact_shared_book(self):
        r=roster();before=copy.deepcopy(r);p=audit(r);g=p['books']['harbor']
        self.assertEqual(g['status'],'exact_declared_copies');self.assertEqual(g['carriers'],['a','b','harbor']);self.assertEqual(g['dependents'],['a','b']);self.assertEqual(r,before);self.assertFalse(p['native_verified']);self.assertFalse(p['coverage_complete'])
    def test_differing_activation_is_divergence(self):
        r=roster();r['resources'][1]['source']['data']['character_book']['entries'][0]['enabled']=False
        self.assertEqual(audit(r)['books']['harbor']['status'],'divergent_copies')
        with self.assertRaises(ValueError):plan_shared_lore({'inventory':r,'book_id':'harbor','carrier_id':'harbor','target':'vflip'})
    def test_independent_same_book_not_merged(self):
        r=roster();r['resources'][1]['embedded_book_id']='private';r['resources'][1]['embedded_book_scope']='character:b'
        p=audit(r);self.assertEqual(p['books']['private']['carriers'],['b']);self.assertEqual(p['books']['harbor']['carriers'],['a','harbor']);self.assertEqual(p['duplicate_candidates'],[])
    def test_same_scope_distinct_identity_candidate_only(self):
        r=roster();r['resources'][1]['embedded_book_id']='other';p=audit(r)
        self.assertEqual(p['duplicate_candidates'],[['harbor','other']]);self.assertEqual(p['books']['other']['carriers'],['b'])
    def test_conflicting_scope_and_branch(self):
        for field,value in [('embedded_book_scope','character:b'),('branch','alternate')]:
            r=roster();r['resources'][1][field]=value
            self.assertEqual(audit(r)['books']['harbor']['status'],'scope_conflict')
            with self.assertRaises(ValueError):plan_shared_lore({'inventory':r,'book_id':'harbor','carrier_id':'a','target':'saucepan'})
    def test_missing_dependency_partial_vs_complete(self):
        r=roster();r['resources'][0]['depends_on']=['external'];p=audit(r);self.assertEqual(p['unresolved_links'][0]['status'],'not_supplied')
        r['coverage']='complete';p=audit(r);self.assertEqual(p['unresolved_links'][0]['status'],'missing_from_declared_complete_inventory');self.assertFalse(p['coverage_complete'])
    def test_reject_duplicate_and_kind_collision(self):
        r=roster();r['resources'].append(copy.deepcopy(r['resources'][0]));self.assertRaises(ValueError,audit,r)
        r=roster();r['resources'][0]['embedded_book_id']='world';self.assertRaises(ValueError,audit,r)
    def test_explicit_book_binding_required(self):
        r=roster();del r['resources'][0]['embedded_book_id'];self.assertRaises(ValueError,audit,r)
        r=roster();del r['resources'][0]['source']['data']['character_book'];self.assertRaises(ValueError,audit,r)
    def test_cross_branch_link_flagged(self):
        r=roster();r['resources'][-1]['branch']='other';self.assertEqual(audit(r)['unresolved_links'][0]['status'],'cross_canon_review')
    def test_impact_transitive_and_removed(self):
        r=roster();s=copy.deepcopy(r);s['resources'][2]['source']['entries'][0]['content']='Pier opens at dusk.'
        p=impact({'before':r,'after':s});self.assertIn('harbor',p['changed']);self.assertEqual(p['affected'],['a','b','harbor','script','world'])
        s=copy.deepcopy(r);s['resources']=[x for x in s['resources'] if x['id']!='a'];self.assertIn('a',impact({'before':r,'after':s})['affected'])
    def test_character_edit_does_not_change_shared_book(self):
        r=roster();s=copy.deepcopy(r);s['resources'][0]['source']['data']['scenario']='Revised.'
        p=impact({'before':r,'after':s});self.assertEqual(p['changed'],['a']);self.assertEqual(p['affected'],['a','script','world'])
    def test_cycle_impact_terminates(self):
        r=roster();r['resources'][3]['depends_on'].append('script');s=copy.deepcopy(r);s['resources'][3]['source']['name']='New'
        self.assertEqual(impact({'before':r,'after':s})['affected'],['script','world'])
    def test_shared_plan_reuses_existing_route_and_preserves_bindings(self):
        r=roster();p=plan_shared_lore({'inventory':r,'book_id':'harbor','carrier_id':'harbor','target':'vflip'})
        self.assertEqual(p['plan']['source_sha256'],digest(r['resources'][2]['source']));self.assertEqual(p['association_review'],['a','b']);self.assertFalse(p['native_verified']);self.assertEqual(p['inventory_sha256'],digest(r))
        self.assertEqual(len(p['plan']['draft']['entries']),1)
    def test_all_six_targets_and_embedded_source(self):
        r=roster()
        for target in ('sillytavern','risu','agnai','saucepan','vflip','janitor'):
            with self.subTest(target=target):
                p=plan_shared_lore({'inventory':r,'book_id':'harbor','carrier_id':'a','target':target});self.assertEqual(p['plan']['source_sha256'],digest(r['resources'][0]['source']));self.assertEqual(p['source_path'],'/data/character_book')
    def test_wrong_carrier_and_target(self):
        for carrier,target in [('world','vflip'),('a','unknown')]:
            with self.assertRaises(ValueError):plan_shared_lore({'inventory':roster(),'book_id':'harbor','carrier_id':carrier,'target':target})
    def test_world_info_inventory_and_static_route(self):
        r=roster();w={'entries':{'7':{'uid':7,'key':['pier'],'content':'The pier opens at dawn.','order':10,'position':1}}}
        r['resources'].append(row('wi','lorebook',w,'st-world-info'))
        r['resources'][0]['depends_on']=['wi']
        p=audit(r);self.assertEqual(p['books']['wi']['dependents'],['a']);self.assertEqual(p['duplicate_candidates'],[])
        for target in ('vflip','saucepan','janitor'):
            p=plan_shared_lore({'inventory':r,'book_id':'wi','carrier_id':'wi','target':target,'name':'Pier notes'})
            self.assertEqual(p['plan']['source_sha256'],digest(w))
        with self.assertRaises(ValueError):plan_shared_lore({'inventory':r,'book_id':'wi','carrier_id':'wi','target':'risu'})
    def test_wrapper_same_book_edition(self):
        r=roster();b=r['resources'][2];b['source']={'spec':'lorebook_v3','data':b['source']};b['format']='lorebook-v3'
        self.assertEqual(audit(r)['books']['harbor']['status'],'exact_declared_copies')
    def test_private_cross_scope_blocks_plan(self):
        r=roster();r['resources'][1]['embedded_book_id']='private';r['resources'][1]['embedded_book_scope']='character:b';r['resources'][0]['depends_on']=['private']
        self.assertEqual(audit(r)['unresolved_links'][0]['status'],'cross_scope_review')
        with self.assertRaises(ValueError):plan_shared_lore({'inventory':r,'book_id':'private','carrier_id':'b','target':'vflip'})
    def test_association_change_recorded(self):
        r=roster();s=copy.deepcopy(r);s['resources'][0]['depends_on']=['world']
        self.assertEqual(impact({'before':r,'after':s})['association_changes'],{'added':[['a','world']],'removed':[]})
    def test_empty_inventory_after_removing_last_resource(self):
        r={'coverage':'complete','resources':[row('only','world',{'name':'one'})]};s={'coverage':'complete','resources':[]}
        self.assertEqual(impact({'before':r,'after':s})['removed'],['only'])
    def test_format_edition_conflict_even_same_json(self):
        r=roster();v2=fixture(2)['data']['character_book'];r['resources'][2]['source']=v2;r['resources'][2]['format']='ccv2-book'
        self.assertEqual(audit(r)['books']['harbor']['status'],'divergent_copies')
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'in.json';out=Path(d)/'out.json';src.write_text(json.dumps(roster()));cmd=[sys.executable,'bridge.py','audit-shared-resources',str(src),'--output',str(out)]
            p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(json.loads(out.read_text())['books']['harbor']['status'],'exact_declared_copies');self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
