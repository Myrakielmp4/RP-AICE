import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_card_png import card,portrait,approved
from bridge_core.card_versions import plan_version,build_version,validate_version
from bridge_core.card_png import plan_png,build_png,extract_card,inspect_png,chunks

def v3(c=None):
 c=copy.deepcopy(c or card());c['spec']='chara_card_v3';c['spec_version']='3.0';c['data']['group_only_greetings']=[];return c

def book():
 return {'extensions':{'vendor':{'x':1}},'entries':[{'keys':['clé'],'content':'Lore','extensions':{},'enabled':True,'insertion_order':5,'id':2,'constant':False}]}

def req(c,target):return {'source':c,'target':target}
def approve(c,target):
 r=req(c,target);p=plan_version(r);return dict(r,source_sha256=p['source_sha256'],candidate_sha256=p['candidate_sha256'],reviewed=True,classification_reviewed=True,accepted_losses=[x['path'] for x in p['losses']])

class Versions(unittest.TestCase):
 def test_roundtrip_text(self):
  c=card();p=plan_version(req(c,'v3'));self.assertEqual(p['candidate'],v3(c));self.assertEqual(p['losses'],[]);self.assertEqual(build_version(approve(p['candidate'],'v2'))['payload'],c)
 def test_book_and_extensions_roundtrip(self):
  c=card();c['data']['character_book']=book();c['data']['extensions']={'vendor':{'nested':[1,True,'a']}};p=plan_version(req(c,'v3'));self.assertIs(p['candidate']['data']['character_book']['entries'][0]['use_regex'],False);self.assertEqual(build_version(approve(p['candidate'],'v2'))['payload'],c);self.assertTrue(p['warnings'])
 def test_v3_losses_explicit_and_bound(self):
  c=v3();c['data'].update(nickname='Alias',group_only_greetings=['Group'],source=['https://example.invalid/card'],creator_notes_multilingual={'fr':'Note'});p=plan_version(req(c,'v2'));self.assertEqual({x['path'] for x in p['losses']},{'data.nickname','data.group_only_greetings','data.source','data.creator_notes_multilingual'});r=approve(c,'v2');self.assertEqual(build_version(r)['payload'],card());self.assertRaises(ValueError,build_version,dict(r,accepted_losses=[]));self.assertRaises(ValueError,build_version,dict(r,accepted_losses=r['accepted_losses']+['extra']))
 def test_review_and_hashes(self):
  r=approve(card(),'v3')
  for k in ('reviewed','classification_reviewed','source_sha256','candidate_sha256'):self.assertRaises(ValueError,build_version,dict(r,**{k:False}))
  changed=copy.deepcopy(r);changed['source']['data']['name']='Changed';self.assertRaises(ValueError,build_version,changed)
 def test_regex_and_decorators_blocked(self):
  c=v3();c['data']['character_book']=book();e=c['data']['character_book']['entries'][0];e['use_regex']=True;self.assertRaises(ValueError,plan_version,req(c,'v2'));e['use_regex']=False;e['content']=' @@depth 3\nLore';self.assertRaises(ValueError,plan_version,req(c,'v2'));c['spec']='chara_card_v2';c['spec_version']='2.0';del c['data']['group_only_greetings'];del e['use_regex'];self.assertRaises(ValueError,plan_version,req(c,'v3'))
 def test_slash_keys_require_manual_migration_in_both_directions(self):
  for target in ('v2','v3'):
   for field in ('keys','secondary_keys'):
    with self.subTest(target=target,field=field):
     c=v3() if target=='v2' else card();c['data']['character_book']=book();e=c['data']['character_book']['entries'][0]
     if target=='v2':e['use_regex']=False
     e[field]=['/Archive/i'];original=copy.deepcopy(c)
     with self.assertRaisesRegex(ValueError,'[Rr]egex'):plan_version(req(c,target))
     self.assertEqual(c,original)
 def test_dual_rejects_ambiguous_literal_key(self):
  c=v3();c['data']['character_book']=book();c['data']['character_book']['extensions']={};c['data']['character_book']['entries'][0].update(use_regex=False,keys=['/Archive/i'])
  with self.assertRaisesRegex(ValueError,'[Rr]egex'):plan_png(portrait(),c,'dual')
 def test_ordinary_slash_inside_key_preserved(self):
  c=card();c['data']['character_book']=book();c['data']['character_book']['entries'][0]['keys']=['Archive/Annex']
  p=plan_version(req(c,'v3'));self.assertEqual(build_version(approve(p['candidate'],'v2'))['payload'],c)
 def test_string_id_blocked(self):
  c=v3();c['data']['character_book']=book();c['data']['character_book']['entries'][0].update(use_regex=False,id='x');self.assertRaises(ValueError,plan_version,req(c,'v2'))
 def test_unknown_and_malformed_rejected(self):
  for field,value in [('nickname',5),('assets',[{'uri':'x'}]),('group_only_greetings',None),('foreign',True),('creation_date',True),('extensions',[])]:
   c=v3();c['data'][field]=value;self.assertRaises(ValueError,validate_version,c)
 def test_missing_v3_required(self):
  c=v3();del c['data']['group_only_greetings'];self.assertRaises(ValueError,validate_version,c)
 def test_no_mutation(self):
  c=card();c['data']['character_book']=book();original=copy.deepcopy(c);p=plan_version(req(c,'v3'));p['candidate']['data']['character_book']['entries'][0]['keys'].append('other');self.assertEqual(c,original)
 def test_same_version_refused(self):self.assertRaises(ValueError,plan_version,req(card(),'v2'))
 def test_png_v3(self):
  c=v3();raw=portrait();out=build_png(raw,approved(raw,c));self.assertEqual(extract_card(out),c);self.assertEqual(inspect_png(out)['versions'],['v3']);self.assertEqual([x for x in chunks(out) if not (x[0]==b'tEXt' and x[1].startswith(b'ccv3\0'))],chunks(raw))
 def test_dual_png_warning_and_hash_bound(self):
  c=v3();raw=portrait();p=plan_png(raw,c,'dual');r=dict(approved(raw,c),mode='dual',fallback_sha256=p['fallback_sha256']);out=build_png(raw,r);self.assertEqual(extract_card(out),c);self.assertEqual(inspect_png(out)['versions'],['v2','v3']);fallback=extract_card(out,'v2');self.assertIn('V3',fallback['data']['creator_notes']);self.assertEqual(fallback['data']['first_mes'],c['data']['first_mes']);self.assertRaises(ValueError,build_png,raw,dict(r,fallback_sha256='bad'))
 def test_dual_rejects_loss(self):
  c=v3();c['data']['group_only_greetings']=['Only group'];self.assertRaises(ValueError,plan_png,portrait(),c,'dual')
 def test_png_rejects_asset_dependency_and_opaque_extensions(self):
  c=v3();c['data']['assets']=[{'type':'icon','uri':'embeded://assets/a.png','name':'main','ext':'png'}];self.assertRaises(ValueError,plan_png,portrait(),c);del c['data']['assets'];c['data']['extensions']={'x':1};self.assertRaises(ValueError,plan_png,portrait(),c)
 def test_png_output_bounds(self):
  raw=portrait();c=card();out=build_png(raw,approved(raw,c))
  with patch("bridge_core.card_png.MAX_PNG",len(out)-1):self.assertRaises(ValueError,plan_png,raw,c)
  with patch("bridge_core.card_png.MAX_CHUNKS",len(chunks(raw))):self.assertRaises(ValueError,plan_png,raw,c)
 def test_cli_version_and_dual(self):
  root=Path(__file__).resolve().parents[1]
  def run(*a):return subprocess.run([sys.executable,str(root/'bridge.py'),*map(str,a)],capture_output=True,text=True)
  with tempfile.TemporaryDirectory() as t:
   t=Path(t);r=t/'req.json';r.write_text(json.dumps(approve(card(),'v3')));o=t/'v3.json';p=t/'plan.json';self.assertEqual(run('plan-card-version',r,'--output',p).returncode,0);res=run('build-card-version',r,'--output',o);self.assertEqual(res.returncode,0,res.stdout+res.stderr);self.assertEqual(json.loads(o.read_text()),v3());self.assertNotEqual(run('build-card-version',r,'--output',o).returncode,0);im=t/'portrait.png';im.write_bytes(portrait());res=run('plan-card-png',im,'--card',o,'--mode','dual');self.assertEqual(res.returncode,0,res.stdout+res.stderr);self.assertIn('fallback_sha256',json.loads(res.stdout))
