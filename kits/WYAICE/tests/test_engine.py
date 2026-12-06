import unittest, copy
from engine import simulate, migration, compile_command, validate_engine
from lore import simulate_lore, compare_lore

def engine():
 return {'schema':'wyaice.engine/v1','host':'both','variables':{'energy':{'type':'number','default':3,'min':0,'max':5,'integer':True},'secret':{'type':'boolean','default':False,'hidden':True}},'presets':{'hard':{'energy':1}},'rules':[{'id':'empty','phase':'before','once':True,'when':{'var':'energy','op':'eq','value':0},'actions':[{'kind':'context','text':'Rest.'},{'kind':'set','var':'secret','value':True}]}],'commands':[{'id':'eat','caller':'player','parameters':{'amount':{'type':'number','min':1,'max':3,'integer':True}},'when':{'var':'energy','op':'gt','value':0},'actions':[{'kind':'add','var':'energy','arg':'amount','factor':-1}]}]}
def step(**kw):return {'phase':'before',**kw}
class EngineTests(unittest.TestCase):
 def test_command(self):
  r=simulate(engine(),[step(command='eat',args={'amount':2},caller='player')]);self.assertEqual(r['state']['energy'],1)
 def test_bad_args(self):
  r=simulate(engine(),[step(command='eat',args={'amount':True},caller='player')]);self.assertEqual(r['state']['energy'],3);self.assertEqual(r['trace'][0]['status'],'rejected')
 def test_bounds_rollback(self):
  r=simulate(engine(),[step(command='eat',args={'amount':2},caller='player')],preset='hard');self.assertEqual(r['state']['energy'],1);self.assertEqual(r['trace'][0]['status'],'rejected')
 def test_once_and_hidden(self):
  r=simulate(engine(),[step(command='eat',args={'amount':3},caller='player'),step(),step()]);self.assertEqual(r['state']['secret'],True);self.assertNotIn('secret',r['public_state']);self.assertEqual(r['trace'][1]['context'],['Rest.']);self.assertEqual(r['trace'][2]['context'],[])
 def test_caller(self):self.assertEqual(simulate(engine(),[step(command='eat',args={'amount':1},caller='narrator')])['trace'][0]['status'],'rejected')
 def test_missing_var(self):
  e=engine();e['rules'][0]['actions'][1]['var']='bad';self.assertRaises(ValueError,validate_engine,e)
 def test_migration(self):
  old=engine();new=copy.deepcopy(old);new['variables']['energy']['max']=2;new['variables']['energy']['default']=2;r=migration(old,new,{'energy':3,'secret':True},['empty']);self.assertEqual(r['state'],{'energy':2,'secret':True});self.assertEqual(r['reset'],['energy']);self.assertEqual(r['once'],['empty'])
 def test_changed_rule(self):
  a=engine();b=copy.deepcopy(a);b['rules'][0]['actions'][0]['text']='Other';self.assertEqual(migration(a,b,{'energy':1,'secret':True},['empty'])['once'],[])
 def test_compile(self):
  r=compile_command(engine(),'eat');self.assertIn('engine.set',r['lua']);self.assertIn('args["amount"]',r['lua']);self.assertNotIn('secret',r['status_handlebars'])
 def test_host(self):
  e=engine();e['host']='world';self.assertRaises(ValueError,simulate,e,[step()]);self.assertEqual(simulate(e,[step()],mode='world')['has_party'],False)
 def test_expectations(self):self.assertFalse(simulate(engine(),[step(expect={'energy':0})])['passed'])
 def test_rule_rollback(self):
  e=engine();e['rules'][0]['when']={'var':'energy','op':'gt','value':0};e['rules'][0]['actions'].append({'kind':'add','var':'energy','value':100});r=simulate(e,[step()]);self.assertFalse(r['state']['secret']);self.assertEqual(r['trace'][0]['context'],[])

def entry(id,keys,**kw):return {'id':id,'keys':keys,'content':'text '+id,'tokens':10,**kw}
def book(entries,**kw):return {'schema':'wyaice.lore/v1','entries':entries,'scan_depth':2,'budget':20,'recursive':False,**kw}
class LoreTests(unittest.TestCase):
 def test_logic(self):
  b=book([entry('a',['sword'],secondary=['king','myth'],logic='and_all'),entry('b',['sword'],secondary=['king','myth'],logic='not_all')]);self.assertEqual(simulate_lore(b,['sword king'])['selected'],['b'])
 def test_persona_and_words(self):
  b=book([entry('a',['art'],whole_words=True),entry('b',['knight'],scan_persona=True)]);self.assertEqual(simulate_lore(b,['Arthur'],persona='knight')['selected'],['b'])
 def test_recursion_budget(self):
  b=book([entry('a',['start'],content='next',priority=1),entry('b',['next'],content='start',priority=2),entry('c',['start'],priority=3)],recursive=True);r=simulate_lore(b,['start']);self.assertEqual(r['selected'],['a','b']);self.assertEqual(r['excluded'],['c'])
 def test_depth(self):self.assertEqual(simulate_lore(book([entry('a',['start'])]),['start','x','y'])['selected'],[])
 def test_auto_budget(self):
  b=book([entry('a',['x'])]);b['budget']=0;self.assertRaises(ValueError,simulate_lore,b,['x']);self.assertEqual(simulate_lore(b,['x'],context_window=50)['selected'],['a'])
 def test_compare_content(self):
  a=book([entry('a',['x'])]);b=copy.deepcopy(a);b['entries'][0]['content']='changed';self.assertEqual(compare_lore(a,b,['x'])['changed_content'],['a'])
 def test_unknown(self):self.assertRaises(ValueError,simulate_lore,book([entry('a',['x'],regex=True)]),['x'])

class ExtraTests(unittest.TestCase):
 def test_rejection_expected(self):
  self.assertTrue(simulate(engine(),[step(command='eat',args={'amount':9},caller='player',expect_status='rejected',expect={'energy':3})])['passed'])
 def test_item_events(self):
  e=engine();e['rules'][0]['phase']='item';e['rules'][0]['when']={'var':'energy','op':'gt','value':0};r=simulate(e,[{'phase':'item','item_success':False},{'phase':'item','item_success':True}],mode='world');self.assertEqual(r['trace'][0]['executed'],[]);self.assertEqual(r['trace'][1]['executed'],['empty'])
 def test_order_and_nested_conditions(self):
  e=engine();e['rules']=[{'id':'one','phase':'before','once':False,'when':{'all':[{'var':'energy','op':'gt','value':0},{'not':{'var':'secret','op':'eq','value':True}}]},'actions':[{'kind':'add','var':'energy','value':-1}]},{'id':'two','phase':'before','once':False,'when':{'var':'energy','op':'eq','value':2},'actions':[{'kind':'toggle','var':'secret'}]}];r=simulate(e,[step()]);self.assertEqual(r['trace'][0]['executed'],['one','two']);self.assertTrue(r['state']['secret'])
 def test_lua_generated_only(self):
  import shutil,subprocess,tempfile,pathlib
  lua=shutil.which('texlua') or shutil.which('lua')
  if not lua:self.skipTest('No Lua executable')
  src=compile_command(engine(),'eat')['lua'];harness='''local energy=3
engine={get=function(k) assert(k=="energy");return energy end,set=function(k,v) assert(k=="energy");energy=v end}
args={amount=2}
local function command()
'''+src+'''end
assert(command()==1 and energy==1)
args={amount=2}; assert(not pcall(command) and energy==1)
args={amount=true}; assert(not pcall(command) and energy==1)
args={amount=1}; assert(command()==0 and energy==0)
args={amount=1}; assert(not pcall(command) and energy==0)
'''
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'check.lua';p.write_text(harness);r=subprocess.run([lua,str(p)],capture_output=True,timeout=10);self.assertEqual(r.returncode,0,r.stderr.decode()+r.stdout.decode())
 def test_cli_and_refuse_overwrite(self):
  import sys,subprocess,tempfile,pathlib,json
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'run.json';out=pathlib.Path(t)/'output.json';p.write_text(json.dumps({'engine':engine(),'steps':[step(command='eat',args={'amount':1},caller='player',expect={'energy':2})]}));cmd=[sys.executable,str(pathlib.Path(__file__).resolve().parents[1]/'tool.py'),'simulate-engine',str(p),'--output',str(out)];self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertTrue(json.loads(out.read_text())['passed']);self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
 def test_case_and_not_any(self):
  b=book([entry('a',['Key'],case_sensitive=True,secondary=['bad'],logic='not_any'),entry('b',['Key'],secondary=['good'],logic='and_any')]);self.assertEqual(simulate_lore(b,['key good'])['selected'],['b']);self.assertEqual(simulate_lore(b,['Key bad'])['selected'],[])
 def test_templates(self):
  import json, pathlib
  p=pathlib.Path(__file__).resolve().parents[1]/'templates';read=lambda name:json.loads((p/name).read_text());validate_engine(read('engine.design.json'));self.assertTrue(simulate(**read('engine.simulate.json'))['passed']);migration(**read('engine.migration.json'));compile_command(**read('engine.compile.json'));simulate_lore(**read('lore.simulate.json'));compare_lore(**read('lore.compare.json'))


class LoreContextReview(unittest.TestCase):
 def test_dormant_control_revision_and_settings(self):
  a=book([entry('a',['port']),entry('b',['hill'],enabled=False,secondary=['king'],logic='and_any')]);b=copy.deepcopy(a)
  b['entries'][1].update(enabled=True,logic='not_all',priority=3,position='in_chat')
  b['scan_depth']=3;b['recursive']=True
  r=compare_lore(a,b,['port'])
  self.assertEqual(r['added'],[]);self.assertEqual(r['removed'],[])
  self.assertEqual(r['source_changed'],['b'])
  self.assertEqual(r['source_fields_changed'],{'b':['enabled','logic','position','priority']})
  self.assertEqual(r['book_fields_changed'],['recursive','scan_depth'])
 def test_untriggered_source_removal_and_addition(self):
  a=book([entry('a',['port']),entry('b',['hill'])]);b=book([entry('a',['port']),entry('c',['gate'])])
  r=compare_lore(a,b,['port'])
  self.assertEqual(r['added'],[]);self.assertEqual(r['removed'],[])
  self.assertEqual(r['source_added'],['c']);self.assertEqual(r['source_removed'],['b'])
 def test_order_and_cost_change_separate_from_body(self):
  a=book([entry('a',['port']),entry('b',['port'])]);b=copy.deepcopy(a);b['entries'].reverse();b['entries'][0]['tokens']=15
  r=compare_lore(a,b,['port'])
  self.assertTrue(r['source_order_changed']);self.assertEqual(r['cost_changed'],['b'])
  self.assertEqual(r['changed_content'],[]);self.assertTrue(r['selection_order_changed'])
  self.assertEqual(r['removed'],['a'])
 def test_exact_and_normalized_matches(self):
  from lore import audit_lore
  b=book([entry('a',['a'],content='US'),entry('b',['b'],content='us'),entry('c',['c'],content='US')])
  findings=audit_lore(b)['findings']
  self.assertEqual([x['entries'] for x in findings if x['code']=='duplicate_content'],[['a','c']])
  self.assertEqual([x['entries'] for x in findings if x['code']=='normalized_content_match'],[['a','b','c']])
 def test_disabled_and_constant_inventory(self):
  from lore import audit_lore
  b=book([entry('a',[],constant=True,content='é'),entry('b',[],enabled=False,constant=True,content='水'),entry('c',['hill'],content='Gate')])
  v=audit_lore(b)['volume']
  self.assertEqual(v['stored'],{'entries':3,'body_chars':6,'body_utf8_bytes':9,'declared_tokens':30})
  self.assertEqual(v['disabled']['entries'],1);self.assertEqual(v['enabled_constant']['entries'],1);self.assertEqual(v['enabled_conditional']['entries'],1)
 def test_recursive_candidate_volume_and_negative_condition(self):
  b=book([entry('a',['port'],content='king',priority=0),entry('b',['port'],secondary=['king'],logic='not_any',priority=1),entry('c',['king'],priority=2),entry('d',['hill']),entry('e',[],enabled=False,constant=True)],recursive=True)
  r=simulate_lore(b,['port']);v=r['context_volume']
  self.assertEqual(r['selected'],['a','c']);self.assertEqual(r['excluded'],['b'])
  self.assertEqual(v['ever_eligible']['entries'],3);self.assertEqual(v['selected']['entries'],2)
  self.assertEqual(v['eligible_unselected']['entries'],1);self.assertEqual(v['enabled_never_eligible']['entries'],1)
  self.assertEqual(v['disabled']['entries'],1);self.assertEqual(v['selected']['declared_tokens'],r['used'])
  self.assertEqual(r['no_longer_eligible'],['b'])
 def test_position_change_visible_even_if_same_selection(self):
  a=book([entry('a',['port'],position='before_character')]);b=copy.deepcopy(a);b['entries'][0]['position']='in_chat'
  r=compare_lore(a,b,['port'])
  self.assertFalse(r['selection_order_changed']);self.assertTrue(r['placement_changed'])
  self.assertEqual(r['source_fields_changed'],{'a':['position']})
 def test_complete_source_roundtrip_and_nonmutation(self):
  a=book([entry('a',['port'],secondary=['king'],logic='not_any',scan_persona=True),entry('b',[],enabled=False,constant=True)]);b=copy.deepcopy(a);snapshot=copy.deepcopy((a,b))
  compare_lore(a,b,['port'],persona='king');self.assertEqual((a,b),snapshot)
