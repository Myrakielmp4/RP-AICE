import copy
import unittest
from VFAICE_CORE.editor import audit
from VFAICE_CORE.native import audit_native
from VFAICE_CORE.world_workflow import review_world
from test_world_workflow import world


def paths(report, code):
    return {f['path'] for f in report['findings'] if f['code'] == code}


def plan(**fields):
    return {'schema':'vfaice.editor-plan/v1','kind':'world','fields':{'name':'Harbor',**fields}}


class CurrentWorldTests(unittest.TestCase):
    def test_native_tags(self):
        d=world();d['world']['tags']=['tag']*80
        self.assertNotIn('world.tags',paths(audit_native(d),'source_limit'))
        d['world']['tags'].append('tag');self.assertIn('world.tags',paths(audit_native(d),'source_limit'))
    def test_native_rooms(self):
        d=world();d['world']['rooms']=[{'name':f'Room {i}'} for i in range(6)]
        self.assertNotIn('world.rooms',paths(audit_native(d),'source_limit'))
        d['world']['rooms'].append({'name':'Overflow'});self.assertIn('world.rooms',paths(audit_native(d),'source_limit'))
    def test_native_cast_max(self):
        d=world();d['world']['cast']=[{'name':f'NPC {i}'} for i in range(12)]
        self.assertNotIn('world.cast',paths(audit_native(d),'source_limit'))
        d['world']['cast'].append({'name':'Overflow'});self.assertIn('world.cast',paths(audit_native(d),'source_limit'))
    def test_native_cast_min(self):
        d=world();d['world']['cast']=d['world']['cast'][:1]
        self.assertIn('world.cast',paths(audit_native(d),'publication_cast_count'))
        self.assertEqual(audit_native(d)['status'],'reviewable')
    def test_native_chapters(self):
        d=world();d['world']['chapters']=[{} for _ in range(40)]
        self.assertNotIn('world.chapters',paths(audit_native(d),'source_limit'))
        d['world']['chapters'].append({});self.assertIn('world.chapters',paths(audit_native(d),'source_limit'))
    def test_native_chapter_object_unknown(self):
        d=world();d['world']['chapters']={'unknown_shape':[{} for _ in range(50)]}
        r=audit_native(d);self.assertEqual(r['status'],'reviewable');self.assertIn('world.chapters',paths(r,'chapter_count_unverified'))
        self.assertNotIn('world.chapters',paths(r,'source_limit'))
    def test_native_no_chapter_required(self):
        d=world();d['world']['chapters']=[]
        self.assertNotIn('world.chapters',paths(audit_native(d),'source_limit'))
    def test_native_group_scene_type(self):
        d=world();d['world']['groupScenario']=123
        self.assertEqual(audit_native(d)['status'],'blocked')
    def test_group_scene_gap(self):
        d=world();d['world']['cast'][1]['roomIds']=['library']
        self.assertIn('world.groupScenario',paths(review_world(d),'shared_room_scenario_gap'))
        d['world']['groupScenario']='The library bell rings.'
        self.assertNotIn('world.groupScenario',paths(review_world(d),'shared_room_scenario_gap'))
    def test_separate_room_no_group_gap(self):
        self.assertNotIn('world.groupScenario',paths(review_world(world()),'shared_room_scenario_gap'))
    def test_freeform_closed_room(self):
        d=world();d['world']['navigationMode']='freeform'
        self.assertIn('world.rooms.1.startsOpen',paths(review_world(d),'freeform_lock_review'))
    def test_current_plan_fields(self):
        p=plan(premise='Hook',setting='Canon',group_scenario='Scene',user_role='',visitor_persona_locked=False,cover='cover.webp',soundcloud_url='',tags=['tag'],content_rating='limited',animate_locations=True,characters=['A','B'],cast_settings={},rooms=[{'name':'Hall','starts_open':True}],navigation='free_exploration',chapters=[],endings=[],initial_cast=['A'],story_visuals=[{'description':'Map'}],lorebook_refs=[])
        r=audit(p);self.assertEqual(r['status'],'reviewable');self.assertFalse(paths(r,'unknown_field'))
    def test_plan_tags_limit(self):
        self.assertIn('fields.tags',paths(audit(plan(tags=['tag']*81)),'historical_limit'))
    def test_plan_rooms_limit(self):
        self.assertIn('fields.rooms',paths(audit(plan(rooms=[{'name':str(i)} for i in range(7)])),'historical_limit'))
    def test_plan_cast_limit(self):
        self.assertIn('fields.characters',paths(audit(plan(characters=['A']*13)),'historical_limit'))
    def test_plan_chapters_and_endings_combined(self):
        self.assertFalse(paths(audit(plan(chapters=[{}]*39,endings=[{}])),'historical_limit'))
        self.assertIn('fields.chapters',paths(audit(plan(chapters=[{}]*40,endings=[{}])),'historical_limit'))
    def test_plan_visual_limit(self):
        self.assertIn('fields.story_visuals',paths(audit(plan(story_visuals=[{}]*101)),'historical_limit'))
    def test_plan_boolean(self):
        self.assertEqual(audit(plan(animate_locations='yes'))['status'],'blocked')
        self.assertEqual(audit(plan(visitor_persona_locked=1))['status'],'blocked')
    def test_plan_legacy_visuals(self):
        self.assertEqual(audit(plan(story_visuals='Old notes'))['status'],'reviewable')
        self.assertIn('fields.story_visuals',paths(audit(plan(story_visuals='Old notes')),'legacy_world_visuals'))
    def test_plan_invalid_chapter(self):
        self.assertEqual(audit(plan(chapters=['not an object']))['status'],'blocked')
    def test_plan_mode(self):
        self.assertIn('fields.navigation',paths(audit(plan(navigation='invented')),'historical_option'))
    def test_preserve(self):
        d=world();before=copy.deepcopy(d);review_world(d);self.assertEqual(d,before)
