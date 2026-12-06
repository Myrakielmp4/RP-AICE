import unittest, copy, tempfile, subprocess, sys, json
from pathlib import Path
from STAICE_CORE.native import world, inspect, card
from STAICE_CORE.worldinfo import embed_book, extract_book, audit_world, preview

class WorldInfo(unittest.TestCase):
 def test_roundtrip_advanced(self):
  w=world([{'uid':7,'comment':'Example','key':['city'],'keysecondary':['gate'],'content':'text','selective':True,'selectiveLogic':3,'position':4,'depth':3,'role':2,'sticky':2,'group':'places','scanDepth':None,'matchWholeWords':True,'automationId':'manual'}])
  b=embed_book(w,'Example')['book']; r=extract_book(b)['world']['entries']['7']
  for k,v in w['entries']['7'].items(): self.assertEqual(r[k],v,k)
  self.assertTrue(inspect(card({'name':'test','character_book':b}))['valid'])
 def test_memo_display_loss_reported(self):
  w=world([{'key':['x'],'content':'text'}]);r=embed_book(w,'x');self.assertTrue(any('addMemo' in m for m in r['warnings']));self.assertFalse(extract_book(r['book'])['world']['entries']['0']['addMemo'])
 def test_portable_blocks_advanced(self):
  with self.assertRaises(ValueError): embed_book(world([{'key':['x'],'position':4}]),'x',portable=True)
 def test_unknown_not_silently_discarded(self):
  with self.assertRaises(ValueError): embed_book(world([{'futureField':True}]),'x')
 def test_embedded_missing_ids_collision(self):
  e={'keys':['x'],'content':'a','enabled':True,'insertion_order':1,'extensions':{}}
  b={'extensions':{},'entries':[e,dict(e,id=0)]}
  with self.assertRaises(ValueError): extract_book(b)
 def test_v3_string_id_refused(self):
  b={'extensions':{},'entries':[{'id':'abc','keys':['x'],'content':'a','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}]}
  with self.assertRaises(ValueError): extract_book(b)
 def test_defaults_import(self):
  e={'keys':['x'],'content':'a','enabled':True,'insertion_order':1,'extensions':{}}
  r=extract_book({'extensions':{},'entries':[e]})['world']['entries']['0'];self.assertEqual(r['position'],1);self.assertFalse(r['excludeRecursion']);self.assertFalse(r['preventRecursion'])
 def test_audit_duplicate_and_overlap(self):
  w=world([{'key':['X'],'content':'one'},{'key':['x'],'content':'one'},{'key':['X'],'content':'two'}]); codes={f['code'] for f in audit_world(w)['findings']};self.assertTrue({'duplicate-content','shared-key'}<=codes)
 def test_recursion_cycle(self):
  w=world([{'key':['alpha'],'content':'beta','excludeRecursion':False,'preventRecursion':False},{'key':['beta'],'content':'alpha','excludeRecursion':False,'preventRecursion':False}]); self.assertIn('recursion-cycle',{f['code'] for f in audit_world(w)['findings']})
 def test_recursion_block(self):
  w=world([{'key':['alpha'],'content':'beta'},{'key':['beta'],'content':'alpha'}]); self.assertNotIn('recursion-cycle',{f['code'] for f in audit_world(w)['findings']})
 def test_selective_logic(self):
  w=world([{'key':['x'],'keysecondary':['a','b'],'selective':True,'selectiveLogic':i,'content':'text'} for i in range(4)])
  self.assertEqual(preview(w,['x a'],scan_depth=1)['candidates'],[0,1]);self.assertEqual(preview(w,['x a b'],scan_depth=1)['candidates'],[0,3]);self.assertEqual(preview(w,['x'],scan_depth=1)['candidates'],[1,2])
 def test_preview_whole_words_depth(self):
  w=world([{'key':['cat'],'matchWholeWords':True,'content':'text'},{'key':['old'],'scanDepth':2,'content':'text'}]);self.assertEqual(preview(w,['old','cathedral'],scan_depth=1)['candidates'],[1])
 def test_preview_unsupported(self):
  w=world([{'key':['/x/i'],'content':'x'},{'key':['x'],'probability':40,'content':'x'},{'key':['x'],'group':'foo','content':'x'},{'key':['x'],'content':'x','disable':True}]);r=preview(w,['x'],scan_depth=1);self.assertEqual(r['candidates'],[]);self.assertEqual([x['uid'] for x in r['undetermined']],[0,1,2])
 def test_validation_advanced(self):
  w=world([{}]);w['entries']['0'].update(sticky=-1,caseSensitive='false',triggers=['unknown']);self.assertFalse(inspect(w)['valid'])
 def test_input_unchanged(self):
  w=world([{'key':['abc'],'content':'text'}]);old=copy.deepcopy(w);embed_book(w,'x');audit_world(w);preview(w,['abc'],scan_depth=1);self.assertEqual(w,old)

 def test_cli_roundtrip(self):
  with tempfile.TemporaryDirectory() as d:
   w,b,r=[Path(d)/x for x in ('world.json','book.json','result.json')];w.write_text(json.dumps(world([{'key':['city'],'comment':'City','content':'text'}])))
   for args in [('embed-world',str(w),str(b),'--name','Test'),('extract-world',str(b),str(r))]:
    p=subprocess.run([sys.executable,'staice.py',*args],capture_output=True);self.assertEqual(p.returncode,0,p.stderr)
   self.assertEqual(json.loads(r.read_text())['entries']['0']['content'],'text')
 def test_native_extension_conflict(self):
  w=world([{'key':['x'],'content':'text','extensions':{'sticky':4}}])
  with self.assertRaises(ValueError):embed_book(w,'x')
 def test_portable_simple(self):
  w=world([{'key':['x'],'content':'text','excludeRecursion':False,'preventRecursion':False}]);r=embed_book(w,'x',portable=True);self.assertEqual(r['book']['entries'][0]['extensions'],{});self.assertTrue(r['warnings'])
 def test_v3_unsupported_decorator_refused(self):
  e={'id':9,'keys':['city'],'content':'@@depth 3\nGate lore','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}
  b={'extensions':{},'entries':[e]};original=copy.deepcopy(b)
  with self.assertRaises(ValueError):extract_book(b)
  self.assertEqual(b,original)
 def test_cli_malformed_v3_envelope_refused(self):
  from STAICE_CORE.cards import card_v3
  e={'id':9,'keys':['city'],'content':'Gate lore','enabled':True,'insertion_order':1,'extensions':{},'use_regex':False}
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[e]}})
  del x['data']['character_book']['entries'][0]['use_regex']
  with tempfile.TemporaryDirectory() as d:
   source,out=Path(d)/'card.json',Path(d)/'world.json';source.write_text(json.dumps(x))
   p=subprocess.run([sys.executable,'staice.py','extract-world',str(source),str(out)],capture_output=True)
   self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(out.exists())
 def test_v3_non_boolean_regex_flag_refused(self):
  e={'id':9,'keys':['city'],'content':'Gate lore','enabled':True,'insertion_order':1,'extensions':{},'use_regex':0}
  with self.assertRaises(ValueError):extract_book({'extensions':{},'entries':[e]})
 def test_cli_valid_v3_envelope_conserves_literal_entry(self):
  from STAICE_CORE.cards import card_v3
  e={'id':9,'keys':['city'],'secondary_keys':['gate'],'content':'Gate lore','enabled':True,'insertion_order':1,'extensions':{'position':4,'depth':3},'use_regex':False,'selective':True}
  x=card_v3({'name':'test','character_book':{'extensions':{},'entries':[e]}})
  with tempfile.TemporaryDirectory() as d:
   source,out=Path(d)/'card.json',Path(d)/'world.json';source.write_text(json.dumps(x))
   p=subprocess.run([sys.executable,'staice.py','extract-world',str(source),str(out)],capture_output=True)
   self.assertEqual(p.returncode,0,p.stderr);row=json.loads(out.read_text())['entries']['9'];self.assertEqual((row['key'],row['keysecondary'],row['content'],row['position'],row['depth'],row['selective'],row['disable']),(['city'],['gate'],'Gate lore',4,3,True,False))

class CommunityPreview(unittest.TestCase):
 def test_literal_legacy_flag(self):
  w=world([{'key':['harbor gate'],'content':'A gate.','useRegex':False}]);old=copy.deepcopy(w)
  r=preview(w,['The harbor gate opens.'],scan_depth=1)
  self.assertEqual(r['candidates'],[0]);self.assertEqual(r['undetermined'],[]);self.assertEqual(w,old)
 def test_legacy_flag_no_match(self):
  w=world([{'key':['harbor gate'],'content':'A gate.','useRegex':False}]);r=preview(w,['The market opens.'],scan_depth=1)
  self.assertEqual(r['candidates'],[]);self.assertEqual(r['undetermined'],[])
 def test_legacy_constant(self):
  w=world([{'constant':True,'content':'A rule.','useRegex':False}]);r=preview(w,[],scan_depth=0)
  self.assertEqual(r['candidates'],[0]);self.assertEqual(r['undetermined'],[])
 def test_legacy_secondary_conditions(self):
  w=world([{'key':['x'],'keysecondary':['a','b'],'selective':True,'selectiveLogic':i,'content':'text','useRegex':False} for i in range(4)])
  for msg,expected in [('x a',[0,1]),('x a b',[0,3]),('x',[1,2]),('none',[])]:
   with self.subTest(msg=msg):
    r=preview(w,[msg],scan_depth=1);self.assertEqual(r['candidates'],expected);self.assertEqual(r['undetermined'],[])
 def test_non_false_flag_stays_unknown(self):
  w=world([{'key':['x'],'content':'text','useRegex':v} for v in (True,0,'false',None)])
  r=preview(w,['x'],scan_depth=1);self.assertEqual(r['candidates'],[]);self.assertEqual([x['uid'] for x in r['undetermined']],[0,1,2,3])
 def test_special_keys_stay_unknown(self):
  w=world([{'key':[k],'content':'text','useRegex':False} for k in ('/x/i','{{user}}',' ')])
  r=preview(w,['x'],scan_depth=1);self.assertEqual(r['candidates'],[]);self.assertEqual([x['uid'] for x in r['undetermined']],[0,1,2])
 def test_other_unknown_controls_stay_unknown(self):
  w=world([{'key':['x'],'content':'text','useRegex':False,**extra} for extra in ({'futureField':False},{'probability':40},{'group':'places'},{'extensions':{'custom':1}},{'delayUntilRecursion':True})])
  r=preview(w,['x'],scan_depth=1);self.assertEqual(r['candidates'],[]);self.assertEqual([x['uid'] for x in r['undetermined']],list(range(5)))
 def test_conversion_still_requires_metadata_reconciliation(self):
  w=world([{'key':['x'],'content':'text','useRegex':False}]);old=copy.deepcopy(w)
  with self.assertRaises(ValueError):embed_book(w,'Example')
  self.assertEqual(w,old)

class StackPreview(unittest.TestCase):
 def volume(self,books,messages,**options):
  from STAICE_CORE.worldinfo import preview_stack
  return preview_stack(books,messages,scan_depth=options.pop('scan_depth',1),**options)
 def test_local_uid_namespaces_and_duplicate_text_are_not_deduplicated(self):
  a=world([{'key':['gate'],'content':'Café'}]);b=copy.deepcopy(a)
  r=self.volume({'first':a,'second':b},['gate'])
  self.assertEqual([(x['book'],x['candidates']) for x in r['books']],[('first',[0]),('second',[0])])
  self.assertEqual(r['totals']['candidate'],{'entries':2,'characters':8,'utf8_bytes':10})
  self.assertFalse(r['native_verified']);self.assertIsNone(r['token_count'])
 def test_partition_and_constant_subset(self):
  w=world([{'key':['gate'],'content':'abc'},{'constant':True,'content':'é'},{'key':['other'],'content':'none'},{'key':['gate'],'content':'xyz','disable':True},{'key':['gate'],'content':'unknown','probability':40},{'constant':True,'content':'maybe','futureField':True}])
  r=self.volume({'book':w},['gate']);v=r['totals']
  self.assertEqual(v['candidate'],{'entries':2,'characters':4,'utf8_bytes':5})
  self.assertEqual(v['constant_candidate'],{'entries':1,'characters':1,'utf8_bytes':2})
  self.assertEqual(v['undetermined'],{'entries':2,'characters':12,'utf8_bytes':12})
  self.assertEqual(v['not_selected'],{'entries':1,'characters':4,'utf8_bytes':4})
  self.assertEqual(v['disabled'],{'entries':1,'characters':3,'utf8_bytes':3})
  self.assertEqual(v['enabled_constant'],{'entries':2,'characters':6,'utf8_bytes':7})
  self.assertEqual(v['inventory'],{'entries':6,'characters':23,'utf8_bytes':24})
 def test_per_book_volume_matches_total(self):
  a=world([{'key':['gate'],'content':'north'}]);b=world([{'key':['gate'],'content':'south!'}])
  r=self.volume({'a':a,'b':b},['gate'])
  self.assertEqual(r['books'][0]['volume']['candidate']['characters'],5)
  self.assertEqual(r['books'][1]['volume']['candidate']['characters'],6)
  self.assertEqual(r['totals']['candidate']['characters'],11)
 def test_scan_settings_and_no_mutation(self):
  w=world([{'key':['Gate'],'content':'entry'},{'constant':True,'content':'always','useRegex':False}]);books={'one':w};old=copy.deepcopy(books)
  r=self.volume(books,['Gate','gate'],case_sensitive=True,scan_depth=1)
  self.assertEqual(r['books'][0]['candidates'],[1]);self.assertEqual(books,old)
  r=self.volume(books,['Gate','gate'],case_sensitive=True,scan_depth=2)
  self.assertEqual(r['books'][0]['candidates'],[0,1]);self.assertEqual(books,old)
 def test_unknown_not_counted_as_candidate(self):
  w=world([{'key':['/gate/i'],'content':'regex'},{'key':['gate'],'content':'group','group':'a'}])
  r=self.volume({'one':w},['gate']);self.assertEqual(r['totals']['candidate']['entries'],0);self.assertEqual(r['totals']['undetermined']['characters'],10)
 def test_empty_depth_constant_only(self):
  w=world([{'key':['gate'],'content':'entry'},{'constant':True,'content':'always'}]);r=self.volume({'one':w},['gate'],scan_depth=0)
  self.assertEqual(r['books'][0]['candidates'],[1]);self.assertEqual(r['totals']['constant_candidate']['characters'],6)
 def test_invalid_stack_refused(self):
  for books in ({},[],{' ':world([])},{1:world([])},{'bad':{}},{str(i):world([]) for i in range(129)}):
   with self.subTest(books=type(books).__name__,size=len(books)),self.assertRaises(ValueError):self.volume(books,['gate'])
 def test_legacy_preview_result_unchanged(self):
  w=world([{'key':['gate'],'content':'a'}]);r=preview(w,['gate'],scan_depth=1)
  self.assertEqual(set(r),{'coverage','candidates','undetermined'});self.assertEqual(r['candidates'],[0])
 def test_cli_stack_and_legacy(self):
  with tempfile.TemporaryDirectory() as d:
   a,b,m=[Path(d)/x for x in ('a.json','b.json','messages.json')];a.write_text(json.dumps(world([{'key':['gate'],'content':'abc'}])));b.write_text(json.dumps(world([{'key':['gate'],'content':'de'}])));m.write_text(json.dumps(['gate']))
   args=[sys.executable,'staice.py','preview-world',str(a),str(m),'--scan-depth','1']
   r=subprocess.run(args,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['candidates'],[0])
   r=subprocess.run(args+['--volume'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['totals']['candidate']['characters'],3)
   r=subprocess.run(args+['--also-world',str(b)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['totals']['candidate']['characters'],5)
   r=subprocess.run(args+['--also-world',str(a)],capture_output=True,text=True);self.assertEqual(r.returncode,2,r.stderr)
