import unittest, copy
from bridge_core.portable_targets import plan_portable, build_portable
from test_conversion import tavern

class PortableTargets(unittest.TestCase):
    def source(self):
        d=tavern();d['data'].pop('character_book');d['data'].update(creator='',character_version='1',alternate_greetings=['Another opening'], tags=['adventure'], extensions={});return d
    def request(self,target='chub'):
        s=self.source();p=plan_portable({'source':s,'target':target});return dict(source=s,target=target,source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,resolutions={x['path']:'Reviewed' for x in p['review']})
    def test_all_targets_preserve(self):
        for target in ('chub','agnai','rinchat'):
            r=self.request(target);b=build_portable(r);self.assertTrue(b['ready']);self.assertEqual(b['payload'],r['source']);self.assertFalse(b['native_verified'])
    def test_hash_and_review_required(self):
        r=self.request();r['source']['data']['name']='Changed';self.assertFalse(build_portable(r)['ready']);r=self.request();r['resolutions']={};self.assertFalse(build_portable(r)['ready'])
    def test_target_change_requires_review(self):
        r=self.request();r['target']='rinchat';self.assertFalse(build_portable(r)['ready'])
    def test_invalid_and_unsupported(self):
        r=self.request();r['source']['data']['tags']=[1];self.assertFalse(build_portable(r)['ready']);r=self.request();r['target']='unsupported';self.assertFalse(build_portable(r)['ready'])
    def test_extension_is_not_executed_or_silently_removed(self):
        s=self.source();s['data']['extensions']={'unknown':{'script':'not executed'}}
        with self.assertRaises(ValueError):plan_portable({'source':s,'target':'chub'})
    def test_embedded_book_not_silently_removed(self):
        s=self.source();s['data']['character_book']={'entries':[]}
        with self.assertRaises(ValueError):plan_portable({'source':s,'target':'agnai'})
    def test_vflip_source_draft(self):
        s={'schema':'vflip_character_v1','schema_version':1,'avatar':{'name':'Harbor','chatName':'Harbor','personality':'A cartographer.','greeting':'Hello.','definitionSections':{},'firstMessages':[]}}
        # Use the established planner fixture, not a guessed export shape.
        from test_new_targets import vflip
        s=vflip();p=plan_portable({'source':s,'target':'rinchat'});self.assertEqual(p['draft']['name'],s['avatar']['chatName']);self.assertFalse(p['native_verified'])
    def test_foreign_build(self):
        from test_conversion import vflip
        from test_reverse03 import source
        for s in (vflip(),source()):
            p=plan_portable({'source':s,'target':'chub'});r=dict(source=s,target='chub',source_sha256=p['source_sha256'],reviewed=True,classification_reviewed=True,data=p['draft'],resolutions={x['path']:'Reviewed' for x in p['review']});b=build_portable(r);self.assertTrue(b['ready'],b);self.assertEqual(b['payload']['data'],p['draft'])
    def test_cli_build(self):
        import tempfile,subprocess,sys,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            a=Path(t)/'request.json';out=Path(t)/'card.json';a.write_text(json.dumps(self.request()));cmd=[sys.executable,'bridge.py','build-portable-character',str(a),'--output',str(out)];p=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(json.loads(out.read_text()),self.source());self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
