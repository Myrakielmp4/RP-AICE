import json, unittest, copy
from tavern_interchange import inspect_json, compare_readback, plan_reuse, revise_text, plan_reuse_many

def card(v=2):
    d={k:'' for k in ('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')}
    d.update(name='Mara',description='Keeper',first_mes='Welcome.',alternate_greetings=['Another day.'],tags=[],extensions={})
    if v==3:d['group_only_greetings']=[]
    return {'spec':f'chara_card_v{v}','spec_version':f'{v}.0','data':d}
def book():return {'extensions':{},'entries':[{'id':1,'keys':['harbor'],'content':'At low tide.','enabled':True,'insertion_order':10,'extensions':{}}]}
def raw(x):return json.dumps(x,ensure_ascii=False).encode()
class TestInterchange(unittest.TestCase):
    def test_v2(self):self.assertEqual(inspect_json(raw(card()))['format'],'ccv2')
    def test_v3(self):self.assertEqual(inspect_json(raw(card(3)))['format'],'ccv3')
    def test_v1(self):self.assertEqual(inspect_json(raw({k:card()['data'][k] for k in ('name','description','personality','scenario','first_mes','mes_example')}))['format'],'ccv1')
    def test_world(self):self.assertEqual(inspect_json(raw({'entries':{'7':{'uid':7,'key':['dock'],'content':'Dock','disable':False,'order':10,'position':1}}}))['format'],'st-world-info')
    def test_embedded(self):
        c=card();c['data']['character_book']=book();r=inspect_json(raw(c));self.assertEqual(r['book_entries'],1);self.assertIn('/data/character_book',r['review_paths'])
    def test_st_mirror(self):
        c=card();c['name']='Mara';r=inspect_json(raw(c));self.assertIn('/name',r['mirrors']);self.assertFalse(r['errors'])
    def test_conflicting_mirror(self):
        c=card();c['name']='Nara';self.assertTrue(inspect_json(raw(c))['errors'])
    def test_opaque_extensions(self):
        c=card();c['data']['extensions']={'script':{'x':1}};self.assertIn('/data/extensions',inspect_json(raw(c))['review_paths'])
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):inspect_json(b'{"a":1,"a":2}')
    def test_nan(self):
        with self.assertRaises(ValueError):inspect_json(b'{"a":NaN}')
    def test_standalone_book_not_guessed(self):self.assertEqual(inspect_json(raw(book()))['format'],'character-book-unspecified')
    def test_regex(self):
        b=book();b['entries'][0]['keys']=['/harbor/i'];self.assertIn('/entries/0/keys',inspect_json(raw(b))['review_paths'])
    def test_uid_collision(self):
        b=book();b['entries'].append(copy.deepcopy(b['entries'][0]));self.assertTrue(inspect_json(raw(b))['errors'])
    def test_wrong_version(self):
        c=card();c['spec_version']='3.0';self.assertTrue(inspect_json(raw(c))['errors'])
    def test_wrong_shape(self):self.assertEqual(inspect_json(b'{"entries":42}')['format'],'unknown')
    def test_readback_key_order(self):
        c=card();self.assertTrue(compare_readback(raw(c),raw(dict(reversed(list(c.items())))))['equal_data'])
    def test_readback_types(self):
        a={'entries':{'1':{'uid':1}}};b={'entries':{'1':{'uid':True}}};self.assertEqual(compare_readback(raw(a),raw(b))['changes'][0]['path'],'/entries/1/uid')
    def test_readback_missing_null(self):
        self.assertEqual(compare_readback(b'{"x":null}',b'{}')['changes'][0]['kind'],'removed')
    def test_readback_order(self):
        a=card();b=copy.deepcopy(a);b['data']['alternate_greetings']=['X','Another day.'];self.assertFalse(compare_readback(raw(a),raw(b))['equal_data'])
    def test_no_evidence(self):self.assertEqual(plan_reuse(raw(card()),'target','2026-11-29',None)['status'],'review_required')
    def test_direct(self):
        ev={'destination':'target','format':'ccv2','carrier':'json','direction':'import','checked_on':'2026-11-29','source':'https://example.test/docs','reviewed_paths':[],'source_sha256':inspect_json(raw(card()))['raw_sha256']}
        p=plan_reuse(raw(card()),'target','2026-11-29',ev);self.assertEqual(p['status'],'reuse_candidate');self.assertFalse(p['native_verified']);self.assertEqual(p['free_release_status'],'PROVISIONAL')
    def test_stale(self):
        ev={'destination':'target','format':'ccv2','carrier':'json','direction':'import','checked_on':'2026-11-28','source':'https://example.test/docs','reviewed_paths':[],'source_sha256':inspect_json(raw(card()))['raw_sha256']}
        self.assertEqual(plan_reuse(raw(card()),'target','2026-11-29',ev)['status'],'review_required')
    def test_review_paths(self):
        c=card();c['data']['character_book']=book();ev={'destination':'target','format':'ccv2','carrier':'json','direction':'import','checked_on':'2026-11-29','source':'https://example.test/docs','reviewed_paths':[],'source_sha256':inspect_json(raw(card()))['raw_sha256']}
        self.assertEqual(plan_reuse(raw(c),'target','2026-11-29',ev)['status'],'review_required')
    def test_edit_preserves(self):
        c=card();c['name']='Mara';c['data']['character_book']=book();c['data']['extensions']={'opaque':{'a':True}};r=inspect_json(raw(c));b=json.loads(revise_text(raw(c),r['raw_sha256'],{'name':'Nara'}));self.assertEqual(b['name'],'Nara');self.assertEqual(b['data']['name'],'Nara');self.assertEqual(b['data']['character_book'],c['data']['character_book']);self.assertEqual(b['data']['extensions'],c['data']['extensions'])
    def test_chub_revision_rejects_erased_name(self):
        c=card();b=raw(c)
        with self.assertRaisesRegex(ValueError,'name'):revise_text(b,inspect_json(b)['raw_sha256'],{'name':'  '})
    def test_chub_revision_rejects_erased_opening(self):
        c=card();b=raw(c)
        with self.assertRaisesRegex(ValueError,'first_mes'):revise_text(b,inspect_json(b)['raw_sha256'],{'first_mes':'\n '})
    def test_chub_revision_rejects_erased_core(self):
        c=card();c['data']['personality']='Reserved';b=raw(c)
        with self.assertRaisesRegex(ValueError,'core'):revise_text(b,inspect_json(b)['raw_sha256'],{'description':'','personality':' '})
    def test_chub_revision_can_move_core_between_fields(self):
        c=card();c['data']['character_book']=book();c['data']['extensions']={'chub':{'opaque':True}};c['description']='Keeper';b=raw(c)
        after=revise_text(b,inspect_json(b)['raw_sha256'],{'description':'','personality':'Keeper'});out=json.loads(after)
        self.assertEqual(out['data']['personality'],'Keeper');self.assertEqual(out['description'],'');self.assertEqual(out['data']['character_book'],c['data']['character_book']);self.assertEqual(out['data']['extensions'],c['data']['extensions']);self.assertEqual({x['path'] for x in compare_readback(b,after)['changes']},{'/description','/data/description','/data/personality'})
    def test_chub_revision_can_repair_blank_required_fields(self):
        c=card();c['data']['name']='';c['data']['first_mes']='';c['data']['description']='';b=raw(c)
        out=json.loads(revise_text(b,inspect_json(b)['raw_sha256'],{'name':'Mara','first_mes':'The harbor bell rings.','description':'Keeper'}))
        self.assertEqual(out['data']['name'],'Mara');self.assertEqual(out['data']['first_mes'],'The harbor bell rings.')
    def test_chub_unrelated_edit_preserves_incomplete_source(self):
        c=card();c['data']['first_mes']='';b=raw(c)
        out=json.loads(revise_text(b,inspect_json(b)['raw_sha256'],{'creator_notes':'Draft only'}))
        self.assertEqual(out['data']['first_mes'],'');self.assertEqual(out['data']['creator_notes'],'Draft only')
    def test_stale_edit(self):
        with self.assertRaises(ValueError):revise_text(raw(card()),'x',{'name':'Nara'})
    def test_edit_protected(self):
        with self.assertRaises(ValueError):revise_text(raw(card()),inspect_json(raw(card()))['raw_sha256'],{'extensions':'x'})
    def test_conflicting_mirror_edit(self):
        c=card();c['name']='bad';b=raw(c)
        with self.assertRaises(ValueError):revise_text(b,inspect_json(b)['raw_sha256'],{'name':'new'})
    def test_wrong_entry_shape(self):
        b=book();b['entries'][0]['enabled']=1;self.assertTrue(inspect_json(raw(b))['errors'])
    def test_unknown_fields_preserved(self):
        c=card();c['extra']={'k':'v'};b=raw(c);r=inspect_json(b);self.assertIn('/extra',r['review_paths']);self.assertEqual(json.loads(revise_text(b,r['raw_sha256'],{'description':'New'}))['extra'],c['extra'])
    def test_version_false_not_v1(self):
        c=card();c['spec']='other';self.assertEqual(inspect_json(raw(c))['format'],'unknown')
    def test_v3_book_wrapper(self):
        b=book();b['entries'][0]['use_regex']=False
        self.assertEqual(inspect_json(raw({'spec':'lorebook_v3','data':b}))['format'],'lorebook-v3')
    def test_v3_book_regex_required(self):
        self.assertTrue(inspect_json(raw({'spec':'lorebook_v3','data':book()}))['errors'])
    def test_mirror_review(self):
        c=card();c['name']='Mara';self.assertIn('/name',inspect_json(raw(c))['review_paths'])
    def test_book_value_types(self):
        b=book();b['scan_depth']='five';self.assertTrue(inspect_json(raw(b))['errors'])
    def test_legacy_mirror_order(self):
        c=card();c['data']['assets']=[];self.assertIn('/data/assets',inspect_json(raw(c))['review_paths'])
    def test_nonfinite_overflow(self):
        with self.assertRaises(ValueError):inspect_json(b'{"a":1e999}')
    def test_pointer_escape(self):
        self.assertEqual(compare_readback(b'{"a/b~c":1}',b'{}')['changes'][0]['path'],'/a~1b~0c')
    def test_compare_order(self):
        a={'entries':[{'id':1},{'id':2}]};b={'entries':list(reversed(a['entries']))};self.assertEqual(len(compare_readback(raw(a),raw(b))['changes']),2)
    def test_source_bound_evidence(self):
        c=card();r=inspect_json(raw(c));ev={'destination':'target','format':'ccv2','carrier':'json','direction':'import','checked_on':'2026-11-29','source':'https://example.test/docs','reviewed_paths':[],'source_sha256':r['raw_sha256']};c['data']['description']='different';self.assertEqual(plan_reuse(raw(c),'target','2026-11-29',ev)['status'],'review_required')
    def test_all_features_reviewed(self):
        c=card();c['data']['character_book']=book();r=inspect_json(raw(c));ev={'destination':'target','format':'ccv2','carrier':'json','direction':'import','checked_on':'2026-11-29','source':'https://example.test/docs','reviewed_paths':r['review_paths'],'source_sha256':r['raw_sha256']};self.assertEqual(plan_reuse(raw(c),'target','2026-11-29',ev)['status'],'reuse_candidate')
    def test_batch_isolated_evidence(self):
        c=card();r=inspect_json(raw(c));ev={'destination':'target','format':'ccv2','carrier':'json','direction':'import','checked_on':'2026-11-29','source':'https://example.test/docs','reviewed_paths':[],'source_sha256':r['raw_sha256']};p=plan_reuse_many(raw(c),'2026-11-29',{'target':ev,'other':ev});self.assertEqual(p['targets']['target']['status'],'reuse_candidate');self.assertEqual(p['targets']['other']['status'],'review_required');self.assertEqual(p['source']['raw_sha256'],r['raw_sha256'])
    def test_batch_parse_once(self):
        from unittest.mock import patch
        import tavern_interchange as module
        with patch.object(module,'inspect_json',wraps=module.inspect_json) as inspect:
            plan_reuse_many(raw(card()),'2026-11-29',{'one':None,'two':None,'three':None});self.assertEqual(inspect.call_count,1)
if __name__=='__main__':unittest.main()
