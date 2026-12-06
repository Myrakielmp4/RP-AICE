import unittest, copy
from deep import build_lore, build_module, simulate, audit_bundle, compare, audit_module

def entry(name, key='', content='text', **kw):
 return dict(comment=name,key=key,content=content,mode='normal',insertorder=100,alwaysActive=False,secondkey='',selective=False,**kw)
def book(*entries):return {'type':'risu','ver':1,'data':list(entries)}
def req(*entries,**kw):
 r=dict(character=book(*entries),chat=book(),modules=[],messages=['port'],scan_depth=2,token_budget=10,recursive=True,full_word=False,costs={e['comment']:1 for e in entries});r.update(kw);return r
class Deep(unittest.TestCase):
 def test_native(self):self.assertEqual(build_lore(book(entry('A','port'))),book(entry('A','port')))
 def test_trim_space(self):self.assertEqual(simulate(req(entry('A',' Port city '),messages=['PORTCITY']))['injected'],['A'])
 def test_full_word_punctuation(self):self.assertEqual(simulate(req(entry('A','port'),messages=['port.'],full_word=True))['injected'],[])
 def test_comment(self):self.assertEqual(simulate(req(entry('A','port'),messages=['{{comment:port}}']))['injected'],[])
 def test_secondary(self):
  e=entry('A','port');e.update(selective=True,secondkey='ship, boat');self.assertEqual(simulate(req(e))['injected'],[]);self.assertEqual(simulate(req(e,messages=['ship','port']))['injected'],['A'])
 def test_window(self):self.assertEqual(simulate(req(entry('A','port'),messages=['port','x','y']))['injected'],[])
 def test_zero_depth(self):
  with self.assertRaises(ValueError):simulate(req(entry('A','port'),scan_depth=0))
 def test_recursion_before_budget(self):
  a=entry('A','port','dragon');b=entry('B','dragon');b['insertorder']=200
  r=simulate(req(b,a,costs={'A':20,'B':2}));self.assertEqual(r['injected'],['B']);self.assertEqual(r['excluded'],['A'])
 def test_no_recursion(self):self.assertEqual(simulate(req(entry('A','port','dragon'),entry('B','dragon'),recursive=False))['injected'],['A'])
 def test_order(self):
  a=entry('A','port');a['insertorder']=200;b=entry('B','port');self.assertEqual(simulate(req(a,b))['injected'],['B','A'])
 def test_module(self):
  m=build_module({'name':'Library','id':'library','description':'shared','lorebook':book(entry('B','port'))});self.assertEqual(m['type'],'risuModule');self.assertFalse(m['lowLevelAccess']);self.assertEqual(m['lorebook'][0]['comment'],'B')
 def test_module_activation(self):
  m=build_module({'name':'Library','id':'library','description':'shared','lorebook':book(entry('B','port'))});self.assertEqual(simulate(req(entry('A','port'),modules=[m],costs={'A':1,'B':1}))['injected'],['B','A'])
 def test_module_code_refused(self):
  with self.assertRaises(ValueError):build_module({'name':'M','id':'m','description':'','lorebook':book(),'trigger':[]})
 def test_module_audit(self):self.assertIn('trigger',audit_module({'name':'M','id':'m','trigger':[{}]})['review_fields'])
 def test_unsupported(self):
  for e in [entry('A','port','@@priority 5\ntext'),entry('A','port',useRegex=True),entry('A','port','{{getvar::foo}}')]:
   with self.assertRaises(ValueError):simulate(req(e))
 def test_cost(self):
  with self.assertRaises(ValueError):simulate(req(entry('A','port'),costs={}))
 def test_duplicate_identity(self):
  with self.assertRaises(ValueError):simulate(req(entry('A','port'),entry('A','boat')))
 def test_audit_collision(self):self.assertTrue(any(x['code']=='shared-key' for x in audit_bundle(req(entry('A','port'),entry('B','PORT')))['findings']))
 def test_compare_content(self):
  a=req(entry('A','port','old'));b=req(entry('A','port','new'));self.assertEqual(compare(a,b)['content_changed'],['A'])
 def test_empty_keys(self):
  with self.assertRaises(ValueError):build_lore(book(entry('A',' , ')))
 def test_invalid_type(self):
  with self.assertRaises(ValueError):build_lore(book(entry('A','port',useRegex='false')))

class CLI(unittest.TestCase):
 def test_cli_build_and_failure(self):
  import tempfile,subprocess,sys,json
  from pathlib import Path
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'request.json';o=Path(t)/'out.json';p.write_text(json.dumps(book(entry('A','port'))));cmd=[sys.executable,'tool.py','build-lore',str(p),'--output',str(o)]
   self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(json.loads(o.read_text()),book(entry('A','port')));self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
   p.write_text(json.dumps({'cases':[{'name':'bad','request':req(entry('A','port')),'expected_injected':[]}]}));r=subprocess.run([sys.executable,'tool.py','test-lore',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,1);self.assertFalse(json.loads(r.stdout)['passed'])
 def test_character_audit(self):
  from native import create
  from deep import audit_character
  c=create({'name':'Ada','description':'Guide','first_mes':'{{user}} decides to leave.','alternate_greetings':['{{user}} decides to leave.']});self.assertEqual({x['code'] for x in audit_character(c)['findings']},{'possible-agency-violation','duplicate-opening'})


class ModuleAuditProfile(unittest.TestCase):
 def valid_module(self):
  return build_module({'name':'Library','id':'library','description':'shared','lorebook':book(entry('B','port'))})
 def test_wrong_json_type_requires_review(self):
  m=self.valid_module();m['type']='other'
  r=audit_module(m);self.assertIn('type',r['review_fields']);self.assertFalse(r['ready_for_literal_simulation'])
 def test_missing_json_type_requires_review(self):
  m=self.valid_module();del m['type']
  r=audit_module(m);self.assertIn('type',r['review_fields']);self.assertFalse(r['ready_for_literal_simulation'])
 def test_missing_lorebook_is_not_empty_lorebook(self):
  m=self.valid_module();del m['lorebook']
  r=audit_module(m);self.assertIn('lorebook',r['review_fields']);self.assertFalse(r['ready_for_literal_simulation'])
 def test_invalid_description_requires_review(self):
  m=self.valid_module();m['description']={'private':'text'}
  r=audit_module(m);self.assertIn('description',r['review_fields']);self.assertFalse(r['ready_for_literal_simulation'])
 def test_valid_literal_module_remains_usable(self):
  m=self.valid_module();original=copy.deepcopy(m)
  r=audit_module(m);self.assertTrue(r['ready_for_literal_simulation']);self.assertEqual(m,original);self.assertFalse(r['native_verified'])


class LoreContextReview(unittest.TestCase):
 def module(self, ident, *entries):
  return build_module({'name':ident,'id':ident,'description':'Shared lore','lorebook':book(*entries)})
 def test_moving_identical_entry_to_chat_is_visible(self):
  before=req(entry('A','port','The harbor is closed.'))
  after=copy.deepcopy(before);after['chat']['data']=after['character']['data'];after['character']['data']=[]
  report=compare(before,after)
  self.assertEqual(report['entry_changed'],[])
  self.assertEqual(report['source_changed'],['A'])
  self.assertEqual(report['source_moves'],[{'entry':'A','before':'character','after':'chat'}])
  self.assertFalse(report['injection_order_changed'])
 def test_source_order_and_settings_are_reported(self):
  before=req(entry('A','port'),entry('B','mountain'))
  after=copy.deepcopy(before);after['character']['data'].reverse();after['scan_depth']=3
  result=compare(before,after)
  self.assertTrue(result['source_order_changed'])
  self.assertEqual(result['changed_settings'],['scan_depth'])
  self.assertFalse(result['injection_order_changed'])
 def test_empty_module_add_remove_and_metadata_change(self):
  before=req(entry('A','port'),modules=[self.module('old'),self.module('kept')])
  after=copy.deepcopy(before);after['modules'][1]['description']='Different source';after['modules']=[after['modules'][1],self.module('new')]
  result=compare(before,after)
  self.assertEqual(result['modules_added'],['new'])
  self.assertEqual(result['modules_removed'],['old'])
  self.assertEqual(result['modules_changed'],['kept'])
  self.assertFalse(result['injection_order_changed'])
 def test_reordered_empty_modules_reported(self):
  before=req(modules=[self.module('a'),self.module('b')])
  after=copy.deepcopy(before);after['modules'].reverse()
  self.assertTrue(compare(before,after)['module_order_changed'])
 def test_exact_and_trimmed_matches_are_distinct(self):
  r=req(entry('A','port','US'),entry('B','port',' US '),entry('C','port','US'))
  findings=audit_bundle(r)['findings']
  self.assertIn({'code':'duplicate-content','entries':['A','C']},findings)
  self.assertIn({'code':'normalized-content-match','entries':['A','B','C']},findings)
  self.assertNotIn({'code':'duplicate-content','entries':['A','B','C']},findings)
 def test_volume_by_resource_and_activation(self):
  a=entry('A','port','é');b=entry('B','mountain','Silent');c=entry('C','port','水');d=entry('D','port','Known');d['alwaysActive']=True
  r=req(a,b,chat=book(c),modules=[self.module('library',d),self.module('empty')],token_budget=2,costs={'A':1,'B':1,'C':1,'D':1})
  out=simulate(r);v=out['context_volume']
  self.assertEqual(v['stored'],{'entries':4,'body_chars':13,'body_utf8_bytes':16})
  self.assertEqual(v['always_active'],{'entries':1,'body_chars':5,'body_utf8_bytes':5})
  self.assertEqual(v['conditional']['entries'],3)
  self.assertEqual(v['candidate_bodies']['entries'],3)
  self.assertEqual(v['selected_bodies'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
  self.assertEqual(v['budget_excluded_bodies']['entries'],1)
  self.assertEqual(v['untriggered_bodies']['entries'],1)
  self.assertEqual([x['source'] for x in v['sources']],['character','chat','module:library','module:empty'])
  self.assertEqual(v['sources'][-1]['stored']['entries'],0)
  self.assertEqual(out['used_tokens'],2)
  self.assertEqual(out['injected'],['C','A'])
 def test_source_comparison_keeps_inactive_entries(self):
  before=req(entry('A','port'),entry('B','mountain'))
  after=copy.deepcopy(before);after['character']['data'].pop();after['costs'].pop('B')
  report=compare(before,after)
  self.assertEqual(report['removed'],['B'])
  self.assertEqual(report['injection_removed'],[])
 def test_comparison_does_not_mutate_sources(self):
  before=req(entry('A','port'),modules=[self.module('empty')]);after=copy.deepcopy(before)
  after['modules'][0]['description']='New'
  snapshot=copy.deepcopy((before,after))
  compare(before,after);self.assertEqual((before,after),snapshot)
