import unittest
import importlib
from pathlib import Path
from copy import deepcopy

ROOT=Path(__file__).resolve().parents[2] if Path(__file__).parent.parent.name=='tools' else Path(__file__).resolve().parents[1]
cores=list(ROOT.glob('*_CORE/review_metrics.py'))
M=importlib.import_module(cores[0].parent.name+'.review_metrics' if cores else 'review_metrics')
E=importlib.import_module(cores[0].parent.name+'.evidence_review' if cores else 'evidence_review')

K='bot' if 'bot' in M.WEIGHTS else 'companion'
def full():return {d:'full' for d,w in zip(M.DIMENSIONS,M.WEIGHTS[K]) if w}
def issue(**kw):return dict({'id':'x','dimension':'function','severity':'major','status':'unverified'},**kw)
def plan():return {'kind':K,'scope':'synthetic','revision':'r1','features':['voice'],'checks':{c['id']:{'status':'reviewed','basis':'editorial','evidence':'Synthetic fixture'} for c in E.checklist(K)['checks']},'issues':[]}

class ScoreIntegrity(unittest.TestCase):
 def test_partial_not_global(self):
  r=M.scorecard(K,{'intent':'partial'},[])
  self.assertEqual(r['raw_score'],100);self.assertIsNone(r['global_review_score']);self.assertEqual(r['score_scope'],'partial_review')
 def test_full_score(self):
  r=M.scorecard(K,full(),[]);self.assertEqual(r['global_review_score'],100);self.assertEqual(r['score_scope'],'complete_declared_review')
 def test_no_evidence(self):
  r=M.scorecard(K,{},[]);self.assertEqual(r['score_scope'],'unscored');self.assertIsNone(r['global_review_score'])
 def test_unverified_not_global(self):
  r=M.scorecard(K,full(),[issue()]);self.assertIsNone(r['global_review_score']);self.assertTrue(r['provisional'])
 def test_fixed_without_evidence_not_global(self):
  r=M.scorecard(K,full(),[issue(status='fixed')]);self.assertTrue(r['provisional']);self.assertIsNone(r['global_review_score']);self.assertEqual(r['unsubstantiated_fixed_ids'],['x'])
 def test_delta_excludes_unresolved_dimension(self):
  a=M.scorecard(K,full(),[issue()],scope='x');b=M.scorecard(K,full(),[],scope='x',previous=a);self.assertNotIn('function',b['progress']['comparable_dimensions']);self.assertIsNone(b['progress']['strict_delta'])
 def test_first_fixed_requires_resolution(self):
  p=plan();k=next(k for k in p['checks'] if k.startswith('function.'));p['issues']=[issue(status='fixed',check=k,evidence='old',location='field',correction='new')]
  with self.assertRaises(ValueError):E.evidence_review(p)
 def test_reassigned_check_not_progress(self):
  p=plan();a,b=[k for k in p['checks'] if k.startswith('function.')][:2];p['issues']=[issue(status='open',check=a,evidence='old',location='field',correction='new')];q=deepcopy(p);q['revision']='r2';q['issues'][0].update(check=b)
  self.assertFalse(E.evidence_review(q,p)['scorecard']['progress']['comparable'])
 def test_partial_blocker_remains_blocked(self):
  r=M.scorecard(K,{'function':'partial'},[issue(severity='blocker',status='open')]);self.assertEqual(r['status'],'blocked');self.assertEqual(r['strict_score'],59);self.assertIsNone(r['global_review_score'])
 def test_complete_blocker_grade(self):
  r=M.scorecard(K,full(),[issue(severity='blocker',status='open')]);self.assertEqual(r['global_review_score'],59);self.assertFalse(r['provisional']);self.assertEqual(r['status'],'blocked')
 def test_changed_optional_exclusion_not_progress(self):
  p=plan();k=next(c['id'] for c in E.checklist(K)['checks'] if c['optional']);p['checks'][k]={'status':'not_applicable','reason':'Synthetic reason A'};q=deepcopy(p);q['revision']='r2';q['checks'][k]['reason']='Synthetic reason B'
  self.assertFalse(E.evidence_review(q,p)['scorecard']['progress']['comparable'])
