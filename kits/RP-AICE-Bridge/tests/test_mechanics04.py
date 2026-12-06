import unittest,hashlib
from bridge_core.mechanics import prepare,plan_review

class MechanicalReview(unittest.TestCase):
    def setUp(self):
        self.sources={'a':'const x = context.chat.last_message;\ncontext.character.scenario = x;', 'b':'const y = context.character.scenario;'}
        self.request={'sources':self.sources}
    def row(self,key,lines,ident,depends=(),cost=1):
        source=self.sources[key];start,end=lines
        return {'id':ident,'source':key,'start':start,'end':end,'quote':'\n'.join(source.splitlines()[start-1:end]),'destination':'luau','description':'Reviewed behavior '+ident,'dependencies':list(depends),'budget':{'variables':cost,'rules':1,'scripts':1,'llm_rules':0,'lorebooks':0},'limitations':'Runtime verification pending'}
    def reviewed(self,rows):return {'sources':self.sources,'revision':prepare(self.request)['revision'],'reviewed':True,'mechanics':rows,'coverage':{k:'reviewed' for k in self.sources}}
    def test_prepare(self):
        r=prepare(self.request);self.assertEqual(r['sources'][0]['sha256'],hashlib.sha256(self.sources['a'].encode()).hexdigest());self.assertFalse(r['native_verified'])
    def test_dependency_kept_together(self):
        r=plan_review(self.reviewed([self.row('a',(1,2),'a'),self.row('b',(1,1),'b',['a'])]));self.assertTrue(r['ready']);self.assertEqual(r['groups'][0]['mechanics'],['a','b'])
    def test_over_budget_dependency(self):
        r=plan_review(self.reviewed([self.row('a',(1,2),'a',cost=10),self.row('b',(1,1),'b',['a'],cost=10)]));self.assertFalse(r['ready']);self.assertEqual(r['unallocated'],[['a','b']])
    def test_changed_source(self):
        r=self.reviewed([self.row('a',(1,2),'a'),self.row('b',(1,1),'b')]);r['sources']={**self.sources,'a':'changed'}
        with self.assertRaises(ValueError):plan_review(r)
    def test_false_evidence(self):
        a=self.row('a',(1,2),'a');a['quote']='invented'
        with self.assertRaises(ValueError):plan_review(self.reviewed([a,self.row('b',(1,1),'b')]))
    def test_missing_dependency(self):
        with self.assertRaises(ValueError):plan_review(self.reviewed([self.row('a',(1,2),'a',['missing']),self.row('b',(1,1),'b')]))
    def test_unreviewed_source(self):
        with self.assertRaises(ValueError):plan_review(self.reviewed([self.row('a',(1,2),'a')]))
    def test_alternatives_not_equivalence(self):
        r=plan_review(self.reviewed([self.row('a',(1,2),'a',cost=10),self.row('b',(1,1),'b',cost=10)]));self.assertFalse(r['ready']);self.assertEqual(len(r['groups']),2);self.assertFalse(r['native_verified'])
    def test_specialized_independent_groups(self):
        q=self.reviewed([self.row('a',(1,2),'a',cost=10),self.row('b',(1,1),'b',cost=10)]);q['domains']={'a':'stats','b':'relations'}
        r=plan_review(q);self.assertTrue(r['ready']);self.assertEqual({g['domain'] for g in r['groups']},{'stats','relations'});self.assertFalse(r['native_verified'])
    def test_specialization_even_if_both_fit(self):
        q=self.reviewed([self.row('a',(1,2),'a'),self.row('b',(1,1),'b')]);q['domains']={'a':'stats','b':'relations'}
        self.assertEqual(len(plan_review(q)['groups']),2)
    def test_cross_domain_dependency(self):
        q=self.reviewed([self.row('a',(1,2),'a'),self.row('b',(1,1),'b',['a'])]);q['domains']={'a':'stats','b':'relations'}
        r=plan_review(q);self.assertFalse(r['ready']);self.assertTrue(r['cross_domain_dependencies'])
    def test_domain_budget_no_split(self):
        q=self.reviewed([self.row('a',(1,2),'a',cost=10),self.row('b',(1,1),'b',cost=10)]);q['domains']={'a':'stats','b':'stats'}
        r=plan_review(q);self.assertFalse(r['ready']);self.assertEqual(r['unallocated'],[['a','b']])
    def test_incomplete_domain_map(self):
        q=self.reviewed([self.row('a',(1,2),'a'),self.row('b',(1,1),'b')]);q['domains']={'a':'stats'}
        with self.assertRaises(ValueError):plan_review(q)
