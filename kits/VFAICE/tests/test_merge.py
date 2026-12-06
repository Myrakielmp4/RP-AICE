import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from VFAICE_CORE.revision import fingerprint
from VFAICE_CORE.merge import prepare_merge,verify_merge,load_merge_files


def entry(title='Lore',script=False):
    e=dict(title=title,content='Information '+title,activation='auto',keys=[title],probability=100,minMessages=0,priority=3,revealMinCloseness=0,enabled=True,position=0)
    if script:e.update(content='',contentKind='script',scriptSource='function run(context) { return {text:"",state:context.state}; }',activation='constant',keys=[])
    return e


def book(name,entries=None):
    return dict(schema='vflip_lorebook_v1',schema_version=1,name=name,description=name,scan_depth=None,token_budget=None,min_activations=None,max_recursion_steps=None,entries=[entry(name)] if entries is None else entries)


def plan(books):
    return dict(schema='vfaice.lorebook-merge/v1',sources=[{'file':f'{i}.json','sha256':fingerprint(b)} for i,b in enumerate(books)],name='Merged',description='Combined',reindex=['write','script'] if any(e.get('contentKind')=='script' for b in books for e in b['entries']) else ['write'])


class MergeTests(unittest.TestCase):
    def setUp(self):self.books=[book('A'),book('B')]
    def runmerge(self,p=None):
        before=copy.deepcopy(self.books);r,c=prepare_merge(self.books,plan(self.books) if p is None else p);self.assertEqual(self.books,before);return r,c
    def reject(self,code,p=None):
        r,c=self.runmerge(p);self.assertIsNone(c);self.assertEqual(r['status'],'blocked');self.assertIn(code,[f['code'] for f in r['findings']])
    def test_merge(self):
        r,c=self.runmerge();self.assertEqual(r['status'],'reviewable');self.assertEqual(c['name'],'Merged');self.assertEqual(c['description'],'Combined');self.assertEqual([x['title'] for x in c['entries']],['A','B']);self.assertEqual([x['position'] for x in c['entries']],[0,1]);self.assertEqual(len(r['mapping']),2);self.assertFalse(r['native_validated'])
    def test_three(self):
        self.books.append(book('C'));r,c=self.runmerge();self.assertEqual([x['position'] for x in c['entries']],[0,1,2])
    def test_mixed(self):
        for b in self.books:b['entries'].append(entry(b['name'],True))
        r,c=self.runmerge();self.assertEqual([x['position'] for x in c['entries']],[0,0,1,1]);self.assertIn('script_state_unverified',[f['code'] for f in r['findings']])
    def test_unknown_preserved(self):
        for b in self.books:b['futureRoot']={'x':True}
        self.books[1]['entries'][0]['futureField']=['private',1];r,c=self.runmerge();self.assertEqual(c['futureRoot'],{'x':True});self.assertEqual(c['entries'][1]['futureField'],['private',1]);self.assertNotIn('private',json.dumps(r))
    def test_budget_conflict(self):self.books[1]['token_budget']=500;self.reject('root_conflict')
    def test_missing_setting(self):del self.books[1]['scan_depth'];self.reject('root_conflict')
    def test_unknown_root_conflict(self):self.books[1]['futureRoot']=1;self.reject('root_conflict')
    def test_attachment_block(self):
        for b in self.books:b['worldIds']=['w']
        self.reject('root_identity_or_attachment')
    def test_stale(self):
        p=plan(self.books);self.books[1]['description']='changed';self.reject('stale_source',p)
    def test_duplicate_source(self):self.books[1]=copy.deepcopy(self.books[0]);self.reject('duplicate_source')
    def test_group_collision(self):
        self.books[0]['entries'][0]['inclusionGroup']='Team';self.books[1]['entries'][0]['inclusionGroup']='team';self.reject('cross_source_group')
    def test_distinct_group(self):
        for b in self.books:b['entries'][0]['inclusionGroup']=b['name']
        r,c=self.runmerge();self.assertEqual([e['inclusionGroup'] for e in c['entries']],['A','B'])
    def test_internal_group(self):
        self.books[0]['entries'].append(entry('C'));self.books[0]['entries'][1]['position']=1
        for e in self.books[0]['entries']:e['inclusionGroup']='one'
        self.assertIsNotNone(self.runmerge()[1])
    def test_overlap(self):
        self.books[1]['entries'][0]['keys']=['a'];r,c=self.runmerge();self.assertIn('cross_source_key_overlap',[f['code'] for f in r['findings']]);self.assertEqual(len(c['entries']),2)
    def test_duplicate_content(self):
        self.books[1]['entries'][0]['content']=self.books[0]['entries'][0]['content'];r,c=self.runmerge();self.assertIn('cross_source_content_reuse',[f['code'] for f in r['findings']]);self.assertEqual(len(c['entries']),2)
    def test_same_id(self):
        for b in self.books:b['entries'][0]['id']='same'
        self.reject('entry_id_collision')
    def test_bad_position(self):self.books[1]['entries'][0]['position']=True;self.reject('unsupported_position')
    def test_ambiguous_order(self):self.books[1]['entries'].append(entry('C'));self.reject('ambiguous_source_order')
    def test_wrong_kind(self):self.books[1]['entries'][0]['contentKind']='future';self.reject('unsupported_entry_kind')
    def test_reindex(self):
        p=plan(self.books);p['reindex']=[];self.reject('reindex_mismatch',p)
    def test_invalid_source(self):self.books[1]['schema']='foreign';self.reject('source_native_blocked')
    def test_verify(self):
        p=plan(self.books);r,c=self.runmerge(p);self.assertTrue(verify_merge(self.books,p,c)['matches_plan']);c['entries'][0]['content']='unexpected';self.assertEqual(verify_merge(self.books,p,c)['status'],'blocked')
    def test_empty(self):
        self.books[0]['entries']=[];self.books[1]['entries']=[];self.reject('empty_merge')
    def test_cli(self):
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);p=t/'plan.json';o=t/'candidate.json'
            for i,b in enumerate(self.books):(t/f'{i}.json').write_text(json.dumps(b))
            p.write_text(json.dumps(plan(self.books)));cmd=[sys.executable,'vfaice.py','merge-lorebooks',str(p),str(o)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(subprocess.run([sys.executable,'vfaice.py','verify-lorebook-merge',str(p),str(o)],capture_output=True).returncode,0)
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as t:
            p=plan(self.books);p['sources'][0]['file']='../outside.json'
            with self.assertRaises(ValueError):load_merge_files(p,Path(t)/'plan.json',lambda x:None)
    def test_regex_warning(self):
        self.books[1]['entries'][0]['useRegex']=True;r,c=self.runmerge();self.assertIn('regex_overlap_unverified',[f['code'] for f in r['findings']])
    def test_bad_plan(self):
        p=plan(self.books);p['name']='';self.reject('invalid_plan',p)
