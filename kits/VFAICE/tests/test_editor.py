import unittest
from VFAICE_CORE.editor import audit, inspect_bundle

def plan(kind='character', **fields):
    return {'schema':'vfaice.editor-plan/v1','kind':kind,'fields':fields}

def codes(result): return {x['code'] for x in result['findings']}
class Editor(unittest.TestCase):
    def test_valid(self):
        r=audit(plan(name='Example', first_messages=['*The door opens.*']))
        self.assertEqual(r['status'],'reviewable'); self.assertFalse(r['native_validated'])
    def test_not_native(self): self.assertIn('schema',codes(audit({'name':'test'})))
    def test_kind(self): self.assertIn('kind',codes(audit(plan('foreign', name='A'))))
    def test_fields(self): self.assertIn('fields',codes(audit({'schema':'vfaice.editor-plan/v1','kind':'character','fields':[]})))
    def test_required(self): self.assertIn('name',codes(audit(plan())))
    def test_type(self): self.assertIn('type',codes(audit(plan(name='A', age=True))))
    def test_limit_age(self): self.assertNotIn('historical_limit',codes(audit(plan(name='A',age=100))))
    def test_bio(self): self.assertIn('historical_limit',codes(audit(plan(name='A',bio='x'*20001))))
    def test_scenario(self): self.assertIn('historical_limit',codes(audit(plan(name='A',scenario='x'*40001))))
    def test_unknown(self): self.assertIn('unknown_field',codes(audit(plan(name='A',other='keep'))))
    def test_agency(self): self.assertIn('agency',codes(audit(plan(name='A',first_messages=['You walk into the room.']))))
    def test_controls(self): self.assertIn('historical_option',codes(audit(plan(name='A',control={'initiative':'huge'}))))
    def test_write(self): self.assertIn('write_code',codes(audit(plan('lorebook',name='A',write='```js\nfunction run(context) {}\n```'))))
    def test_script(self): self.assertIn('script_contract_unverified',codes(audit(plan('script',name='A',source='function run(context) { return {text:"",state:{}}; }',active='always'))))
    def test_keyword(self): self.assertIn('trigger_keys',codes(audit(plan('script',name='A',source='x',active='keyword',trigger_keys=[]))))
    def test_probability(self): self.assertIn('historical_limit',codes(audit(plan('script',name='A',source='x',probability=101))))
    def test_world_rooms(self): self.assertIn('duplicate_room',codes(audit(plan('world',name='A',rooms=[{'name':'Hall'},{'name':' hall '}]))))
    def test_bundle_duplicates(self): self.assertIn('duplicate_id',codes(inspect_bundle([{'id':'x','plan':plan(name='A')},{'id':'x','plan':plan(name='B')}])))
    def test_bundle_missing(self): self.assertIn('missing_dependency',codes(inspect_bundle([{'id':'x','plan':plan(name='A'),'requires':['y']}])))
    def test_bundle_valid(self): self.assertEqual(inspect_bundle([{'id':'x','plan':plan(name='A')}])['status'],'reviewable')
if __name__=='__main__': unittest.main()
