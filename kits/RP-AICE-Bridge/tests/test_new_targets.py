import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from test_conversion import vflip
from test_reverse03 import source as companion
from bridge_core.static_targets import plan_st_character, build_st_character, plan_vflip_lore, build_vflip_lore


def wi():
    return {'entries':{'8':{'uid':8,'comment':'Harbor','key':['port'],'content':'At dawn.','disable':False,'probability':30,'keysecondary':['sun']},'12':{'uid':12,'comment':'Secret','key':['vault'],'content':'Not yet known.','disable':True},'18':{'uid':18,'comment':'Logic','key':[],'content':'not lore','activationScript':'script'}}}

def sauce_lore():
    return {'name':'Harbor','short_description':'Coast','content':[{'id':'local-id','title':'Gate','text':'Closed at night.'}]}

def request(source,plan,field):
    return {'source':source,'source_sha256':plan['source_sha256'],'reviewed':True,'classification_reviewed':True,field:copy.deepcopy(plan['draft']),'resolutions':{x['path']:'Reviewed, adapt before activation.' for x in plan['review']}}

class CharacterTests(unittest.TestCase):
    def test_vflip_to_card(self):
        s=vflip();s['avatar']['firstMessages']=[{'text':'Alternate','setup':'Private setup'}];original=copy.deepcopy(s)
        p=plan_st_character(s);d=p['draft'];self.assertEqual(d['name'],'Mara');self.assertIn('Dry humor.',d['personality']);self.assertEqual(d['alternate_greetings'],['Alternate']);self.assertNotIn('Private setup',json.dumps(d));self.assertIn('/avatar/firstMessages/0/setup',{x['path'] for x in p['review']});self.assertEqual(s,original)
    def test_saucepan_to_card(self):
        s=companion();p=plan_st_character(s);d=p['draft'];self.assertEqual(d['name'],s['name']);self.assertEqual(d['first_mes'],s['starting_scenarios'][0]['message']);self.assertEqual(len(d['alternate_greetings']),len(s['starting_scenarios'])-1);self.assertEqual(d['system_prompt'],'');self.assertEqual(d['description'],'');self.assertIn('/advanced_prompt',{x['path'] for x in p['review']})
    def test_reviewed_card(self):
        s=vflip();r=build_st_character(request(s,plan_st_character(s),'data'));self.assertTrue(r['ready'],r['errors']);self.assertEqual(r['payload']['spec'],'chara_card_v2');self.assertFalse(r['native_verified']);self.assertEqual(r['payload']['data']['extensions'],{})
    def test_review_required(self):
        s=vflip();r=request(s,plan_st_character(s),'data');r['reviewed']=False;self.assertFalse(build_st_character(r)['ready'])
    def test_hash_required(self):
        s=vflip();r=request(s,plan_st_character(s),'data');s['avatar']['scenario']='changed';self.assertFalse(build_st_character(r)['ready'])
    def test_resolution_required(self):
        s=vflip();r=request(s,plan_st_character(s),'data');r['resolutions'].pop(next(iter(r['resolutions'])));self.assertFalse(build_st_character(r)['ready'])
    def test_wrong_envelope(self):
        s=companion();s['schema']='unknown';self.assertRaises(ValueError,plan_st_character,s)
    def test_no_extension_injection(self):
        s=vflip();r=request(s,plan_st_character(s),'data');r['data']['extensions']={'regex_scripts':[]};self.assertFalse(build_st_character(r)['ready'])
    def test_alt_count(self):
        s=vflip();r=request(s,plan_st_character(s),'data');r['data']['alternate_greetings']=[];self.assertFalse(build_st_character(r)['ready'])
    def test_bad_text(self):
        s=vflip();r=request(s,plan_st_character(s),'data');r['data']['name']=None;self.assertFalse(build_st_character(r)['ready'])

class LoreTests(unittest.TestCase):
    def test_wi_plan_keeps_disabled_and_withholds_script(self):
        s=wi();old=copy.deepcopy(s);p=plan_vflip_lore(s,'Coast');self.assertEqual(len(p['draft']['entries']),2);self.assertEqual(p['draft']['entries'][0]['keys'],['port']);self.assertEqual(p['draft']['entries'][0]['content'],'At dawn.');self.assertTrue(all(not e['enabled'] for e in p['draft']['entries']));self.assertIn('/entries/18',{x['path'] for x in p['review']});self.assertEqual(old,s)
    def test_source_controls_not_copied(self):
        p=plan_vflip_lore(wi(),'Coast');e=p['draft']['entries'][0];self.assertEqual(e['probability'],100);self.assertEqual(e['secondary']['any'],[]);self.assertIn('/entries/8',{x['path'] for x in p['review']})
    def test_reviewed_lore(self):
        s=wi();p=plan_vflip_lore(s,'Coast');r=request(s,p,'lorebook');r['name']='Coast';r['lorebook']['entries'][1]['keys']=['vault'];b=build_vflip_lore(r);self.assertTrue(b['ready'],b['errors']);self.assertEqual(b['payload']['schema'],'vflip_lorebook_v1');self.assertFalse(b['native_verified']);self.assertEqual([e['position'] for e in b['payload']['entries']],[0,1])
    def test_sauce_semantic_keys_not_invented(self):
        s=sauce_lore();p=plan_vflip_lore(s);self.assertEqual(p['draft']['entries'][0]['keys'],[]);r=request(s,p,'lorebook');self.assertFalse(build_vflip_lore(r)['ready']);r['lorebook']['entries'][0]['keys']=['gate'];self.assertTrue(build_vflip_lore(r)['ready'])
    def test_constant_explicit(self):
        s=sauce_lore();r=request(s,plan_vflip_lore(s),'lorebook');r['lorebook']['entries'][0]['activation']='constant';self.assertTrue(build_vflip_lore(r)['ready'])
    def test_no_auto_activation(self):
        s=sauce_lore();r=request(s,plan_vflip_lore(s),'lorebook');r['lorebook']['entries'][0].update(keys=['gate'],enabled=True);self.assertFalse(build_vflip_lore(r)['ready'])
    def test_no_added_script(self):
        s=sauce_lore();r=request(s,plan_vflip_lore(s),'lorebook');r['lorebook']['entries'][0].update(keys=['gate'],scriptSource='anything');self.assertFalse(build_vflip_lore(r)['ready'])
    def test_source_hash(self):
        s=sauce_lore();r=request(s,plan_vflip_lore(s),'lorebook');r['lorebook']['entries'][0]['keys']=['gate'];s['content'][0]['text']='Changed';self.assertFalse(build_vflip_lore(r)['ready'])
    def test_no_silent_removal(self):
        s=sauce_lore();r=request(s,plan_vflip_lore(s),'lorebook');r['lorebook']['entries']=[];self.assertFalse(build_vflip_lore(r)['ready'])
    def test_bad_source(self):
        for s in ({'schema':'foreign','content':[],'name':'X'},{'name':'X','content':[{'text':1}]}):self.assertRaises(ValueError,plan_vflip_lore,s)
    def test_script_and_decorator_withheld(self):
        s={'entries':{'0':{'content':'@@activate\nA','key':['a']},'1':{'content':'B','key':['b'],'scriptSource':'x'}}};self.assertEqual(plan_vflip_lore(s,'X')['draft']['entries'],[])
    def test_no_empty_candidate(self):
        s={'entries':{'0':{'content':'','key':[]}}};p=plan_vflip_lore(s,'X');r=request(s,p,'lorebook');r['name']='X';self.assertFalse(build_vflip_lore(r)['ready'])
    def test_cli_no_overwrite(self):
        s=sauce_lore();r=request(s,plan_vflip_lore(s),'lorebook');r['lorebook']['entries'][0]['keys']=['gate']
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'r.json';b=Path(tmp)/'out.json';a.write_text(json.dumps(r));cmd=[sys.executable,str(Path(__file__).resolve().parents[1]/'bridge.py'),'build-vflip-lorebook',str(a),'--output',str(b)]
            c=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(c.returncode,0,c.stdout+c.stderr);self.assertEqual(json.loads(b.read_text())['schema'],'vflip_lorebook_v1');self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
