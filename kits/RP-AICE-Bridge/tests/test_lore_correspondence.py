import json
import unittest
from tavern_interchange import compare_lore_entries, inspect_json, world_alias_checks


def raw(obj):
    return json.dumps(obj, ensure_ascii=False).encode('utf-8')


def row(uid, word, **fields):
    return dict(uid=uid, key=[word], keysecondary=[], comment=word.title(),
                content='Knowledge about '+word, disable=False, order=100, position=0, **fields)


def world(*rows, **meta):
    return dict(entries={str(r['uid']):r for r in rows}, **meta)


class CorrespondenceTests(unittest.TestCase):
    def test_uid_reassignment_not_lost(self):
        a=world(row(1,'dock'),row(2,'gate'))
        b=world(row(2,'dock'),row(1,'gate'))
        b['entries']['2']['position']=1
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['counts']['matched'],2)
        self.assertEqual(report['counts']['source_unmatched'],0)
        self.assertEqual(report['counts']['target_unmatched'],0)
        m=next(x for x in report['matches'] if x['source_path']=='/entries/1')
        self.assertEqual(m['target_path'],'/entries/2')
        self.assertEqual(m['source_id'],1);self.assertEqual(m['target_id'],2)
        self.assertIn({'path':'/position','kind':'changed'},m['changes'])
        self.assertFalse(report['semantic_equivalence']);self.assertFalse(report['native_verified'])

    def test_duplicates_not_paired_by_id(self):
        a=world(row(1,'dock'),row(2,'dock'))
        b=world(row(1,'dock'),row(2,'dock'))
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['counts']['matched'],0)
        self.assertEqual(report['counts']['source_ambiguous'],2)
        self.assertEqual(report['counts']['target_ambiguous'],2)
        self.assertEqual(len(report['ambiguous']),1)

    def test_unequal_duplicate_group(self):
        a=world(row(1,'dock'),row(2,'dock'))
        b=world(row(8,'dock'))
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['counts']['source_ambiguous'],2)
        self.assertEqual(report['counts']['target_ambiguous'],1)
        self.assertEqual(report['counts']['matched'],0)

    def test_content_change_same_uid_not_match(self):
        a=world(row(1,'dock'));b=world(row(1,'dock'))
        b['entries']['1']['content']='Changed facts.'
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['source_unmatched'],['/entries/1'])
        self.assertEqual(report['target_unmatched'],['/entries/1'])

    def test_secondary_order_matters(self):
        a=world(row(1,'dock'));b=world(row(2,'dock'))
        a['entries']['1']['keysecondary']=['tide','storm']
        b['entries']['2']['keysecondary']=['storm','tide']
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['counts']['matched'],0)

    def test_missing_optional_secondary_is_reported(self):
        a=world(row(1,'dock'));b=world(row(2,'dock'))
        del b['entries']['2']['keysecondary']
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['counts']['matched'],1)
        self.assertIn({'path':'/keysecondary','kind':'removed'},report['matches'][0]['changes'])

    def test_embedded_cross_format(self):
        from test_tavern_interchange import card
        a=world(row(1,'dock'),name='Harbor')
        b=card(3);b['data']['character_book']={'name':'Other','extensions':{},'entries':[
            {'id':'dock-2','keys':['dock'],'secondary_keys':[],'content':'Knowledge about dock',
             'enabled':True,'insertion_order':12,'use_regex':False,'extensions':{}}]}
        report=compare_lore_entries(raw(a),raw(b))
        self.assertEqual(report['counts']['matched'],1)
        self.assertEqual(report['matches'][0]['target_path'],'/data/character_book/entries/0')
        self.assertEqual(report['matches'][0]['target_id'],'dock-2')
        self.assertIn({'path':'/name','kind':'changed'},report['book_metadata_changes'])

    def test_conflicting_alias_refused(self):
        a=world(row(1,'dock',keys=['gate']));b=world(row(2,'dock'))
        with self.assertRaises(ValueError):compare_lore_entries(raw(a),raw(b))

    def test_card_without_book_refused(self):
        from test_tavern_interchange import card
        with self.assertRaises(ValueError):compare_lore_entries(raw(card()),raw(world()))

    def test_empty_books_not_equivalence(self):
        r=compare_lore_entries(raw(world()),raw(world()))
        self.assertEqual(r['counts']['matched'],0)
        self.assertFalse(r['semantic_equivalence'])

    def test_same_keys_different_case_not_matched(self):
        a=world(row(1,'dock'));b=world(row(2,'dock'))
        b['entries']['2']['key']=['Dock']
        self.assertEqual(compare_lore_entries(raw(a),raw(b))['counts']['matched'],0)

    def test_alias_helper(self):
        r=row(1,'dock',id=1,keys=['dock'],secondary_keys=[],enabled=True)
        mirrors,errors=world_alias_checks(r)
        self.assertEqual(set(mirrors),{'id','keys','secondary_keys','enabled'});self.assertEqual(errors,[])
        r['keys']=['gate'];r['enabled']=False
        self.assertEqual({x[0] for x in world_alias_checks(r)[1]},{'keys','enabled'})

    def test_alias_without_optional_counterpart_stays_review_only(self):
        r=row(1,'dock',enabled=True);del r['disable']
        self.assertEqual(world_alias_checks(r),([],[]))
        r['enabled']=1
        self.assertTrue(world_alias_checks(r)[1])
