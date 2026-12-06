import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_conversion import tavern
from test_reverse03 import source as companion
from bridge_core.vflip_target import plan_vflip,build_vflip
from bridge_core.conversion import convert
from bridge_core.import_formats import inspect_external

def request(src=None):
    src=tavern() if src is None else src
    plan=plan_vflip(src)
    avatar=copy.deepcopy(plan['draft'])
    avatar.update(contentRating='limited',age='28',gender='female',bio='A lighthouse mystery.',tags=['mystery'])
    return {'source':src,'source_sha256':plan['source_sha256'],'reviewed':True,'classification_reviewed':True,'avatar':avatar,'resolutions':{x['path']:'Retain source and review target placement.' for x in plan['review']}}

class TargetTests(unittest.TestCase):
    def test_v2_map(self):
        src=tavern(); old=copy.deepcopy(src); p=plan_vflip(src); a=p['draft']
        self.assertEqual(src,old);self.assertEqual(a['name'],'Mara');self.assertIn(src['data']['description'],a['personality']);self.assertEqual(a['scenario'],src['data']['scenario']);self.assertEqual(a['greeting'],src['data']['first_mes']);self.assertEqual(a['firstMessages'],[{'text':src['data']['alternate_greetings'][0],'setup':''}]);self.assertEqual(a['bio'],'');self.assertNotIn('contentRating',a);self.assertNotIn('age',a);self.assertFalse(p['native_verified']);self.assertTrue(any(x['path']=='/data/character_book' for x in p['review']))
    def test_saucepan_map(self):
        src=companion();a=plan_vflip(src)['draft'];self.assertEqual(a['chatName'],src['name']);self.assertEqual(a['name'],src['display_name']);self.assertEqual(a['bio'],src['full_description']);self.assertEqual(a['greeting'],src['starting_scenarios'][0]['message']);self.assertEqual(a['firstMessages'][0]['text'],src['starting_scenarios'][1]['message']);self.assertEqual(a['systemPrompt'],'');self.assertTrue(any(x['path']=='/starting_scenarios/0/title' for x in plan_vflip(src)['review']))
    def test_reviewed_build(self):
        r=build_vflip(request());self.assertTrue(r['ready'],r['errors']);p=r['payload'];self.assertEqual(p['schema'],'vflip_character_v1');self.assertEqual(p['schema_version'],1);self.assertEqual(p['avatar']['visibility'],'private');self.assertFalse(r['native_verified']);self.assertNotIn('id',p['avatar']);self.assertNotIn('sexuality',p['avatar']['definitionSections'])
    def test_review_required(self):
        r=request();r['reviewed']=False;self.assertFalse(build_vflip(r)['ready'])
    def test_classification_required(self):
        r=request();r.pop('classification_reviewed');self.assertFalse(build_vflip(r)['ready'])
    def test_source_revision_required(self):
        r=request();r['source']['data']['scenario']='changed';self.assertFalse(build_vflip(r)['ready'])
    def test_every_review_path_resolved(self):
        r=request();r['resolutions'].pop(next(iter(r['resolutions'])));self.assertFalse(build_vflip(r)['ready'])
    def test_invalid_resolution(self):
        r=request();r['resolutions'][next(iter(r['resolutions']))]=' ';self.assertFalse(build_vflip(r)['ready'])
    def test_explicit_age_rating_gender(self):
        for k,v in [('age','17'),('age',28),('gender','unknown'),('contentRating','sfw')]:
            with self.subTest(k=k,v=v):
                r=request();r['avatar'][k]=v;self.assertFalse(build_vflip(r)['ready'])
    def test_public_candidate_refused(self):
        r=request();r['avatar']['visibility']='public';self.assertFalse(build_vflip(r)['ready'])
    def test_no_unknown_target_links(self):
        r=request();r['avatar']['worldId']='invented';self.assertFalse(build_vflip(r)['ready'])
    def test_limited_sections_block(self):
        r=request();r['avatar']['definitionSections']['intimacy']='Some text';self.assertFalse(build_vflip(r)['ready']);r['avatar']['contentRating']='limitless';self.assertTrue(build_vflip(r)['ready'])
    def test_utf16_no_truncation(self):
        r=request();r['avatar']['name']='😀'*31;self.assertFalse(build_vflip(r)['ready'])
    def test_alternate_count_preserved(self):
        r=request();r['avatar']['firstMessages']=[];self.assertFalse(build_vflip(r)['ready'])
    def test_malformed_opener(self):
        src=tavern();src['data']['alternate_greetings']=[None];self.assertRaises(ValueError,plan_vflip,src)
    def test_source_format_not_guessed(self):
        self.assertRaises(ValueError,plan_vflip,{'spec':'chara_card_v3','data':companion()})
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);src=tmp/'src.json';out=tmp/'candidate.json';src.write_text(json.dumps(request()));cmd=[sys.executable,str(Path(__file__).resolve().parents[1]/'bridge.py'),'build-vflip-character',str(src),'--output',str(out)]
            run=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(json.loads(out.read_text())['schema'],'vflip_character_v1');self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

class VflipSourceTests(unittest.TestCase):
    def test_script_not_flattened(self):
        s={'schema':'vflip_lorebook_v1','schema_version':1,'name':'Book','entries':[{'title':'Logic','content':'not static lore','keys':[],'contentKind':'script','scriptSource':'function run(context) {}'}]};p=convert(s);self.assertEqual(p['draft']['content'],[]);self.assertTrue(any('script' in x['reason'].lower() for x in p['review']))
    def test_missing_script_source_is_invalid(self):
        s={'schema':'vflip_lorebook_v1','schema_version':1,'name':'Book','entries':[{'title':'Logic','content':'','keys':[],'contentKind':'script'}]};self.assertFalse(inspect_external(s)['shape_ok'])
    def test_world_source_shape(self):
        s={'schema':'vflip_world_v1','schema_version':1,'world':{'name':'Harbor','premise':'','setting':'','rooms':[],'cast':[],'chapters':[],'lorebookIds':[]}};self.assertTrue(inspect_external(s)['shape_ok']);self.assertFalse(inspect_external(s)['native_verified'])
    def test_vflip_wrong_schema_version(self):
        s={'schema':'vflip_lorebook_v1','schema_version':2,'name':'Book','entries':[]};self.assertFalse(inspect_external(s)['shape_ok'])
