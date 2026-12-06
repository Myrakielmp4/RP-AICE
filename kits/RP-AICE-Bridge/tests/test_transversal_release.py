import copy, unittest
from bridge_core.portable_contract import create
from bridge_core.portable_targets import plan_portable, build_portable, TARGETS
from bridge_core.editor_targets import plan_editor, build_editor
from bridge_core.editor_contract import PROFILES
from bridge_core.crushon_world import plan_world, build_world


def card(n=1):
    return create({'name':'Mara', 'description':'Adult harbor archivist.', 'scenario':'The harbor closes at dusk.', 'first_mes':'The bell rings.', 'alternate_greetings':[f'Opening {i}.' for i in range(n)], 'creator_notes':'Private production note.', 'system_prompt':'Preserve player agency.'})


def reviewed(source,plan,**kw):
    return dict(source=source, source_sha256=plan['source_sha256'], reviewed=True, classification_reviewed=True, resolutions={r['path']:'Synthetic test acceptance only' for r in plan['review']}, **kw)


class Transversal(unittest.TestCase):
    def test_revival_alternate_boundary(self):
        plan_portable({'target':'airevival','source':card(10)})
        with self.assertRaisesRegex(ValueError,'10 alternate'):
            plan_portable({'target':'airevival','source':card(11)})

    def test_revival_foreign_plan_boundary(self):
        from test_reverse03 import source
        s=source();s['starting_scenarios']=[{'title':str(i),'message':f'Opening {i}.','portrait_id':None} for i in range(12)]
        with self.assertRaisesRegex(ValueError,'10 alternate'):
            plan_portable({'target':'airevival','source':s})

    def test_world_card_not_free_deployment(self):
        s={'spec':'crushon_world_card','spec_version':'1.0','name':'Harbor','introduction':'A harbor.','notes':[{'note_type':'locations','items':[{'name':'Pier','description':'The pier closes at dusk.','trigger_mode':'keyword','key_words':['pier'],'priority_level':3}]}]}
        p=plan_world({'source':s});b=build_world(reviewed(s,p,world=p['draft']))
        self.assertTrue(b['ready']);self.assertEqual(b['payload'],s)
        for r in (p,b):
            self.assertEqual(r['free_release_status'],'PROVISIONAL')
            self.assertEqual(r['delivery_scope'],'archive_or_maintenance_only')
            self.assertFalse(r['free_attachment_verified'])

    def test_all_portable_targets_exact(self):
        for t in sorted(TARGETS):
            with self.subTest(target=t):
                s=card();old=copy.deepcopy(s);p=plan_portable({'target':t,'source':s});b=build_portable(reviewed(s,p,target=t))
                self.assertTrue(b['ready'],b);self.assertEqual(b['payload'],old);self.assertEqual(s,old);self.assertFalse(b['native_verified']);self.assertEqual(b['free_release_status'],'PROVISIONAL')

    def test_all_editor_targets_preserve_fields(self):
        for t in sorted({t for t,k in PROFILES if k=='character'}|{'dreamgen','fictionlab'}):
            with self.subTest(target=t):
                s=card();old=copy.deepcopy(s);p=plan_editor({'target':t,'source':s});b=build_editor(reviewed(s,p,target=t,draft=p['draft']))
                self.assertTrue(b['ready'],b);self.assertEqual(s,old);self.assertEqual(b['payload']['sections']['openings'],['The bell rings.','Opening 0.']);self.assertEqual(b['payload']['review_only']['creator_notes'],'Private production note.');self.assertEqual({m['source'] for m in p['mapping']},{'/data/'+k for k in s['data']});self.assertFalse(b['native_verified']);self.assertEqual(b['free_release_status'],'PROVISIONAL')
