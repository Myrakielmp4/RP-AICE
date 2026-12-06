import copy,json,tempfile,subprocess,sys,unittest
from pathlib import Path
from VFAICE_CORE.revision import fingerprint
from VFAICE_CORE.structure import prepare_structure, verify_structure


def entry(title='Lore',script=False):
    e=dict(title=title,content='Information',activation='auto',keys=['key'],probability=100,minMessages=0,priority=3,revealMinCloseness=0,enabled=True)
    if script:e.update(content='',contentKind='script',scriptSource='function run(context) { return {text:"",state:context.state}; }',activation='constant',keys=[])
    return e


def source():
    rows=[entry('A'),entry('B'),entry('C',True),entry('D',True)]
    for i,e in enumerate(rows):e['position']=i%2
    rows[0]['futureField']={'value':True}
    return dict(schema='vflip_lorebook_v1',schema_version=1,name='Example',entries=rows,futureRoot={'keep':1})


def plan(d,layout=None,remove=None,reindex=None):
    return dict(schema='vfaice.lorebook-structure/v1',source_sha256=fingerprint(d),layout=[{'keep':i} for i in range(len(d['entries']))] if layout is None else layout,remove=[] if remove is None else remove,reindex=[] if reindex is None else reindex)


class StructureTests(unittest.TestCase):
    def setUp(self):self.d=source();self.before=copy.deepcopy(self.d)
    def runplan(self,layout=None,remove=None,reindex=None):return prepare_structure(self.d,plan(self.d,layout,remove,reindex))
    def reject(self,p,code=None):
        r,c=prepare_structure(self.d,p);self.assertIsNone(c);self.assertEqual(r['status'],'blocked');self.assertEqual(self.d,self.before)
        if code:self.assertEqual(r['findings'][-1]['code'],code)
    def test_move(self):
        r,c=self.runplan([{'keep':i} for i in (1,0,2,3)],reindex=['write']);self.assertEqual(r['status'],'reviewable');self.assertEqual([x['title'] for x in c['entries']],['B','A','C','D']);self.assertEqual(c['entries'][1]['futureField'],self.d['entries'][0]['futureField']);self.assertEqual(c['futureRoot'],self.d['futureRoot']);self.assertEqual([x['position'] for x in c['entries']],[0,1,0,1]);self.assertEqual(self.d,self.before)
    def test_add_write(self):
        r,c=self.runplan([{'keep':0},{'add':entry('E')},{'keep':1},{'keep':2},{'keep':3}],reindex=['write']);self.assertEqual([e['position'] for e in c['entries']],[0,1,2,0,1]);self.assertEqual(r['added'],1)
    def test_add_script(self):
        r,c=self.runplan([{'keep':i} for i in range(4)]+[{'add':entry('E',True)}],reindex=['script']);self.assertEqual(c['entries'][-1]['position'],2);self.assertTrue(any(f['code']=='script_state_unverified' for f in r['findings']))
    def test_delete(self):
        r,c=self.runplan([{'keep':i} for i in (0,2,3)],remove=[1],reindex=['write']);self.assertEqual(r['removed'],1);self.assertEqual(c['entries'][1:],self.d['entries'][2:])
    def test_delete_entire_kind(self):
        r,c=self.runplan([{'keep':0},{'keep':1}],remove=[2,3],reindex=['script']);self.assertEqual(len(c['entries']),2)
    def test_empty_book(self):
        r,c=self.runplan([],remove=[0,1,2,3],reindex=['write','script']);self.assertEqual(c['entries'],[])
    def test_omission(self):self.reject(plan(self.d,[{'keep':0}]),'unaccounted_entry')
    def test_remove_retained(self):self.reject(plan(self.d,remove=[0]),'retained_and_removed')
    def test_duplicate_keep(self):self.reject(plan(self.d,[{'keep':i} for i in (0,0,1,2,3)]),'duplicate_keep')
    def test_duplicate_remove(self):self.reject(plan(self.d,[{'keep':i} for i in (0,2,3)],remove=[1,1]),'invalid_remove')
    def test_bad_index(self):
        for i in (-1,4,True,'0'):
            with self.subTest(i=i):self.reject(plan(self.d,[{'keep':i}]),'invalid_keep')
    def test_reindex_required(self):self.reject(plan(self.d,[{'keep':i} for i in (1,0,2,3)]),'reindex_mismatch')
    def test_reindex_unneeded(self):self.reject(plan(self.d,reindex=['write']),'reindex_mismatch')
    def test_invalid_reindex(self):self.reject(plan(self.d,reindex=[{}]),'invalid_reindex')
    def test_stale(self):
        p=plan(self.d);p['source_sha256']='0'*64;self.reject(p,'stale_source')
    def test_noop(self):self.reject(plan(self.d),'unchanged_structure')
    def test_invalid_added(self):
        for k,v in [('unknown',1),('position',0),('probability',True),('enabled',1),('title',''),('keys',[1]),('activation','unverified'),('minMessages',-1),('priority',7)]:
            with self.subTest(k=k):
                e=entry();e[k]=v;self.reject(plan(self.d,[{'keep':i} for i in range(4)]+[{'add':e}],reindex=['write']),'invalid_new_entry')
    def test_wrong_kind(self):
        for e in [dict(entry(),contentKind='other'),dict(entry(),scriptSource='code'),dict(entry(script=True),content='mixed'),dict(entry(script=True),scriptSource='')]:
            self.reject(plan(self.d,[{'keep':i} for i in range(4)]+[{'add':e}],reindex=['write']),'invalid_new_entry')
    def test_invalid_source_kind(self):
        self.d['entries'][0]['contentKind']='future';self.before=copy.deepcopy(self.d);self.reject(plan(self.d),'unsupported_source_kind')
    def test_missing_position(self):
        del self.d['entries'][0]['position'];self.before=copy.deepcopy(self.d);self.reject(plan(self.d,[{'keep':i} for i in (1,0,2,3)],reindex=['write']),'unsupported_position')
    def test_cross_kind_order(self):
        r,c=self.runplan([{'keep':i} for i in (0,2,1,3)]);self.assertEqual([x['position'] for x in c['entries']],[0,0,1,1]);self.assertEqual(r['reindexed'],[])
    def test_verify(self):
        p=plan(self.d,[{'keep':i} for i in (1,0,2,3)],reindex=['write']);r,c=prepare_structure(self.d,p);self.assertEqual(verify_structure(self.d,p,c)['status'],'reviewable');c['futureRoot']['keep']=2;self.assertEqual(verify_structure(self.d,p,c)['status'],'blocked')
    def test_private_report(self):
        r,c=self.runplan([{'keep':i} for i in (1,0,2,3)],reindex=['write']);self.assertNotIn('Information',json.dumps(r));self.assertNotIn('function run',json.dumps(r));self.assertFalse(r['native_validated'])
    def test_nonlore(self):
        d={'schema':'vflip_persona_v1','schema_version':1,'persona':{'name':'P'}};p=dict(schema='vfaice.lorebook-structure/v1',source_sha256=fingerprint(d),layout=[],remove=[],reindex=[]);self.assertIsNone(prepare_structure(d,p)[1])
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            s,p,o=[Path(t)/x for x in ('source.json','plan.json','out.json')];s.write_text(json.dumps(self.d));p.write_text(json.dumps(plan(self.d,[{'keep':i} for i in (1,0,2,3)],reindex=['write'])));before=s.read_bytes();cmd=[sys.executable,'vfaice.py','restructure-lorebook',str(s),str(p),str(o)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2);self.assertEqual(subprocess.run([sys.executable,'vfaice.py','verify-lorebook-structure',str(s),str(p),str(o)],capture_output=True).returncode,0);self.assertEqual(s.read_bytes(),before)
