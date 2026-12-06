import copy, unittest
from VFAICE_CORE.chapters import audit_chapter_plan

def plan():
    return {'rooms':['hall','garden'],'cast':['guide','guard'],'flags':['ready'],'variables':['coins'],'events':['arrival'],'scars':['betrayal'],'relationship_chapters':['trusted'],'chapters':[{'id':'start','name':'Arrival','priority':1,'description':'The gate is open.','mode':'all','conditions':[{'kind':'visitor_says','text':'hello'}],'effects':[{'kind':'unlock_room','target':'garden'}],'ask':True,'once':True}], 'endings':[]}

def check(p):return audit_chapter_plan(p)
def codes(p):return {x['code'] for x in check(p)['findings']}
class ChapterTests(unittest.TestCase):
    def test_valid(self):self.assertEqual(check(plan())['status'],'reviewable')
    def test_no_mutation(self):
        p=plan();before=copy.deepcopy(p);check(p);self.assertEqual(p,before)
    def test_foreign(self):self.assertEqual(check({'schema':'vflip_world_v1'})['status'],'blocked')
    def test_bool_priority(self):
        p=plan();p['chapters'][0]['priority']=True;self.assertEqual(check(p)['status'],'blocked')
    def test_modes(self):
        for mode in ('all','not_all','none'):
            p=plan();p['chapters'][0]['mode']=mode;self.assertEqual(check(p)['status'],'reviewable')
        p=plan();p['chapters'][0]['mode']='any';self.assertIn('mode',codes(p))
    def test_groups(self):
        p=plan();p['chapters'][0]['conditions']=[{'kind':'group','mode':'none','conditions':[{'kind':'flag','target':'ready','value':True}]}];self.assertEqual(check(p)['status'],'reviewable')
    def test_empty_group(self):
        p=plan();p['chapters'][0]['conditions']=[{'kind':'group','mode':'all','conditions':[]}];self.assertIn('empty_conditions',codes(p))
    def test_comparison(self):
        p=plan();p['chapters'][0]['conditions']=[{'kind':'variable','target':'coins','op':'<=','value':10}];self.assertEqual(check(p)['status'],'reviewable')
        p['chapters'][0]['conditions'][0]['value']=True;self.assertIn('value',codes(p))
    def test_missing_ref(self):
        p=plan();p['chapters'][0]['effects'][0]['target']='missing';self.assertIn('unknown_reference',codes(p))
    def test_wrong_boolean(self):
        p=plan();p['chapters'][0]['conditions']=[{'kind':'cast_present','target':'guide','value':1}];self.assertIn('value',codes(p))
    def test_conflicts(self):
        p=plan();p['chapters'][0]['effects'].append({'kind':'lock_room','target':'garden'});self.assertIn('effect_conflict',codes(p))
    def test_repeat(self):
        p=plan();p['chapters'][0]['once']=False;p['chapters'][0]['effects']=[{'kind':'modify_variable','target':'coins','value':1}];self.assertIn('repeat_effect',codes(p))
    def test_tie(self):
        p=plan();c=copy.deepcopy(p['chapters'][0]);c['id']='other';p['chapters'].append(c);self.assertIn('priority_tie',codes(p))
    def test_duplicate(self):
        p=plan();p['chapters'].append(copy.deepcopy(p['chapters'][0]));self.assertIn('duplicate_id',codes(p))
    def test_endings_count(self):
        p=plan();p['endings']=[str(i) for i in range(40)];self.assertIn('story_limit',codes(p))
    def test_empty_world(self):
        p=plan();p['chapters']=[];self.assertEqual(check(p)['status'],'reviewable')
    def test_unknown_effect(self):
        p=plan();p['chapters'][0]['effects']=[{'kind':'unknown'}];self.assertIn('effect_kind',codes(p))
    def test_unknown_condition(self):
        p=plan();p['chapters'][0]['conditions']=[{'kind':'unknown'}];self.assertIn('condition_kind',codes(p))
    def test_missing_declaration(self):
        p=plan();del p['rooms'];self.assertIn('inventory',codes(p))
    def test_event_comparator(self):
        p=plan();p['chapters'][0]['conditions']=[{'kind':'event_occurred','target':'arrival','op':'>=','value':2}];self.assertEqual(check(p)['status'],'reviewable')
    def test_empty_description(self):
        p=plan();p['chapters'][0]['description']='';self.assertIn('description',codes(p))
    def test_no_leak(self):
        p=plan();p['chapters'][0]['description']='PRIVATE_SECRET';self.assertNotIn('PRIVATE_SECRET',str(check(p)))
