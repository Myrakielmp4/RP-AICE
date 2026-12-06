import json, tempfile, subprocess, sys, unittest
from pathlib import Path
from bridge_core.character_agent import plan_agent, build_agent
from bridge_core.portable_targets import plan_portable,build_portable
from bridge_core.portable_contract import create
from bridge_core.agent_contract import create_book,create_card
class AgentRoutes(unittest.TestCase):
 def source(self):return create_card({'name':'Ada','description':'Archivist','first_mes':'A bell rings.'},'v3',create_book({'name':'Harbor','entries':[{'id':1,'keys':['bell'],'content':'Bronze bell','strategy':'normal'}]}))
 def request(self,source,kind='card',**kw):
  q=dict(source=source,kind=kind,**kw);p=plan_agent(q);q.update(source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']});return q
 def test_v3_book_exact(self):
  s=self.source();r=build_agent(self.request(s));self.assertTrue(r['ready'],r);self.assertEqual(r['payload'],s)
 def test_reject_extension(self):
  s=self.source();s['data']['extensions']={'script':'x'}
  with self.assertRaises(ValueError):plan_agent(dict(source=s,kind='card'))
 def test_world_info_to_book(self):
  s={'entries':{'2':{'key':['bell'],'content':'Bronze bell'}}};r=build_agent(self.request(s,'world_info',name='Harbor'));self.assertTrue(r['ready'],r);self.assertEqual(r['payload']['entries'][0]['keys'],['bell'])
 def test_deny_advanced_lore(self):
  s={'entries':{'2':{'key':['bell'],'content':'Bronze bell','selective':True}}}
  with self.assertRaises(ValueError):plan_agent(dict(source=s,kind='world_info',name='Harbor'))
 def test_review_hashes(self):
  r=self.request(self.source());r['candidate_sha256']='bad';self.assertFalse(build_agent(r)['ready']);r=self.request(self.source());r['resolutions']={};self.assertFalse(build_agent(r)['ready'])
 def test_portable_foreign_sources(self):
  from test_conversion import vflip
  from test_reverse03 import source
  for s in (vflip(),source(),create({'name':'Ada','description':'Archivist','first_mes':'Hello'})):
   p=plan_portable(dict(target='character_agent',source=s));r=build_portable(dict(target='character_agent',source=s,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']},data=p['draft']));self.assertTrue(r['ready'],r)
 def test_cli_build(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'request.json';o=Path(t)/'card.json';f.write_text(json.dumps(self.request(self.source())));cmd=[sys.executable,'bridge.py','build-character-agent',str(f),'--output',str(o)];r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(o.read_text()),self.source());self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

 def test_no_file_written_on_unapproved_build(self):
  with tempfile.TemporaryDirectory() as t:
   f=Path(t)/'request.json';o=Path(t)/'card.json';f.write_text(json.dumps({'source':self.source(),'kind':'card'}));r=subprocess.run([sys.executable,'bridge.py','build-character-agent',str(f),'--output',str(o)],capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertFalse(o.exists())
 def test_portable_output_obeys_agent_contract(self):
  from bridge_core.portable_limits import check_target
  from bridge_core.agent_contract import validate_card
  s=create({'name':'Ada','description':'Archivist','first_mes':'Hello'});self.assertEqual(check_target('character_agent',s),validate_card(s))
  s['data']['description']='a'*(8*1024*1024)
  with self.assertRaises(ValueError):check_target('character_agent',s)
