import copy, json, subprocess, sys, unittest
from VFAICE_CORE.world_workflow import draft_room_id, audit_world_links, review_world, compare_world
from VFAICE_CORE.native import audit_native


def world():
    return {'schema':'vflip_world_v1','schema_version':1,'world':{
        'name':'Harbor','premise':'A storm is approaching.','setting':'A coastal town.','userRole':'Visitor',
        'navigationMode':'connected','rooms':[
            {'name':'Main Hall','description':'A public hall.','intro':'The bell rings.','startsOpen':True,'imageUrl':'https://example.invalid/hall.webp'},
            {'name':'Library','description':'A quiet library.','startsOpen':False,'unlockWhen':{'kind':'none','value':''},'imageUrl':'https://example.invalid/library.webp'}],
        'cast':[{'name':'Librarian','bio':'Archivist','personality':'Patient','greeting':'"Welcome."','roomIds':['library']},
                {'name':'Guard','bio':'Watchman','personality':'Alert','greeting':'"Good evening."','roomIds':['main_hall']}],
        'chapters':[{'conditions':[{'source':'room','key':'main_hall'}],'effects':[{'type':'unlock_room','key':'library'}]}],
        'castGates':[{'id':'cast-0','access':{'source':'cast_present','key':'cast-1'}}],
        'storyVisuals':[{'roomIds':['library']}], 'lorebookIds':['external-ref']}}


def codes(report):return {x['code'] for x in report['findings']}
class WorldTests(unittest.TestCase):
    def test_room_id(self):self.assertEqual(draft_room_id(' Main-Hall!! ',0),'main_hall')
    def test_room_id_fallback(self):self.assertEqual(draft_room_id('東京',2),'room_2')
    def test_room_id_accents(self):self.assertEqual(draft_room_id('Étage 2',0),'tage_2')
    def test_valid_refs(self):self.assertEqual(audit_world_links(world()['world'])['findings'],[])
    def test_collision(self):
        d=world();d['world']['rooms'][1]['name']='Main-hall';self.assertIn('room_id_collision',codes(audit_native(d)))
    def test_fallback_collision(self):
        d=world();d['world']['rooms'][0]['name']='room 1';d['world']['rooms'][1]['name']='東京';self.assertIn('room_id_collision',codes(audit_native(d)))
    def test_cast_room_missing(self):
        d=world();d['world']['cast'][0]['roomIds']=['missing'];self.assertIn('unresolved_room_ref',codes(audit_native(d)))
    def test_visual_room_missing(self):
        d=world();d['world']['storyVisuals'][0]['roomIds']=['missing'];self.assertIn('unresolved_room_ref',codes(audit_native(d)))
    def test_nested_room_missing(self):
        d=world();d['world']['chapters'][0]['effects'][0]['key']='missing';self.assertIn('unresolved_room_ref',codes(audit_native(d)))
    def test_nested_cast_missing(self):
        d=world();d['world']['castGates'][0]['access']['key']='cast-9';self.assertIn('unresolved_cast_ref',codes(audit_native(d)))
    def test_gate_id_missing(self):
        d=world();d['world']['castGates'][0]['id']='cast-9';self.assertIn('unresolved_cast_ref',codes(audit_native(d)))
    def test_unknown_condition(self):
        d=world();d['world']['chapters']=[{'type':'unknown','key':'missing'}];self.assertNotIn('unresolved_room_ref',codes(audit_native(d)))
    def test_alias_refs(self):
        d=world();d['world']['rooms'][0]['id']='old-id';d['world']['cast'][1]['roomIds']=['old-id'];self.assertIn('draft_reference_alias',codes(audit_native(d)))
    def test_alias_collision(self):
        d=world();d['world']['rooms'][0]['id']='library';self.assertIn('room_alias_collision',codes(audit_native(d)))
    def test_duplicate_assignment(self):
        d=world();d['world']['cast'][0]['roomIds']=['library','library'];self.assertIn('duplicate_room_ref',codes(audit_native(d)))
    def test_room_intro_agency(self):
        d=world();d['world']['rooms'][0]['intro']='You walk into the room.';self.assertIn('agency',codes(audit_native(d)))
    def test_no_open_rooms(self):
        d=world();d['world']['rooms'][0]['startsOpen']=False;self.assertIn('no_initial_open_room',codes(review_world(d)))
    def test_no_cast_room(self):
        d=world();d['world']['cast'][0]['roomIds']=[];self.assertIn('unassigned_cast',codes(review_world(d)))
    def test_empty_premise(self):
        d=world();d['world']['premise']='';self.assertIn('world_premise_gap',codes(review_world(d)))
    def test_preserve(self):
        d=world();before=copy.deepcopy(d);review_world(d);self.assertEqual(before,d)
    def test_wrong_schema(self):self.assertEqual(review_world({'schema':'vflip_persona_v1','schema_version':1,'persona':{'name':'X'}})['status'],'blocked')
    def test_cast_reorder(self):
        d=world();a=copy.deepcopy(d);a['world']['cast'].reverse();self.assertIn('cast_index_changed',codes(compare_world(d,a)))
    def test_room_rename(self):
        d=world();a=copy.deepcopy(d);a['world']['rooms'][0]['name']='Gallery';self.assertIn('room_id_removed',codes(compare_world(d,a)))
    def test_unknown_metadata_removed(self):
        d=world();d['world']['custom']={'private':'secret'};a=copy.deepcopy(d);del a['world']['custom'];r=compare_world(d,a);self.assertIn('field_removed',codes(r));self.assertNotIn('secret',json.dumps(r))
    def test_identical(self):self.assertEqual(compare_world(world(),world())['findings'],[])
    def test_malformed_nested(self):
        d=world();d['world']['castGates']=[None];self.assertEqual(audit_native(d)['status'],'blocked')
    def test_cli(self):
        r=subprocess.run([sys.executable,'vfaice.py','review-world','templates/native/world.json.example'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertFalse(json.loads(r.stdout)['native_validated'])
    def test_text_changed(self):
        d=world();a=copy.deepcopy(d);a['world']['setting']='A mountain town.';r=compare_world(d,a);self.assertIn('field_changed',codes(r));self.assertNotIn('A mountain town.',json.dumps(r))
    def test_field_added(self):
        d=world();a=copy.deepcopy(d);a['world']['custom']={'private':'secret'};self.assertIn('field_added',codes(compare_world(d,a)))
    def test_room_flag_type(self):
        d=world();d['world']['rooms'][0]['startsOpen']='false';self.assertEqual(audit_native(d)['status'],'blocked')
    def test_room_unlock_type(self):
        d=world();d['world']['rooms'][0]['unlockWhen']='none';self.assertEqual(audit_native(d)['status'],'blocked')
    def test_enforce_personas_type(self):
        d=world();d['world']['enforcePersonas']=1;self.assertEqual(audit_native(d)['status'],'blocked')
    def test_duplicate_gate(self):
        d=world();d['world']['castGates'].append(copy.deepcopy(d['world']['castGates'][0]));self.assertIn('duplicate_cast_gate',codes(audit_native(d)))
