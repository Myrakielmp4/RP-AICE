import unittest
from SPAICE_CORE.portfolio import audit_portfolio

def book(key, fact, variable='score'):
    return {'id':key,'purpose':key+' tracking','state_ownership':{variable:fact},'requires_playbooks':[], 'plan':{'schema':'spaice.editor-plan/v1','variables':[{'id':variable,'type':'number','min':0,'max':100,'default':0,'integer':True}],'rules':{'before':[],'after':[]},'lorebooks':[]}}

class PortfolioTests(unittest.TestCase):
    def run_books(self,*books):return audit_portfolio({'playbooks':list(books)})
    def test_independent_local_names(self):
        r=self.run_books(book('stats','character.strength'),book('relations','relationship.trust'))
        self.assertTrue(r['ready']);self.assertFalse(r['native_verified']);self.assertEqual(len(r['playbooks']),2)
    def test_same_fact_rejected(self):
        r=self.run_books(book('a','character.strength'),book('b','character.strength'))
        self.assertFalse(r['ready']);self.assertIn('DUPLICATE_FACT_OWNER',[x['code'] for x in r['findings']])
    def test_cross_dependency_rejected(self):
        a=book('a','character.strength');a['requires_playbooks']=['b'];r=self.run_books(a,book('b','relationship.trust'))
        self.assertFalse(r['ready'])
    def test_per_book_budget(self):
        a=book('a','stats.a');b=book('b','stats.b')
        for x in (a,b):
            for i in range(9):
                v=dict(x['plan']['variables'][0],id='v'+str(i));x['plan']['variables'].append(v);x['state_ownership'][v['id']]=x['id']+'.'+v['id']
        self.assertTrue(self.run_books(a,b)['ready'])
    def test_unknown_variable_mapping(self):
        a=book('a','stats.a');a['state_ownership']={};self.assertFalse(self.run_books(a)['ready'])
    def test_invalid_local_rule(self):
        a=book('a','stats.a');a['plan']['rules']['before']=[{'id':'rule','kind':'logic','condition':{'op':'eq','variable':'trust','value':1},'actions':[]}]
        self.assertFalse(self.run_books(a)['ready'])
    def test_duplicate_ids(self):
        self.assertFalse(self.run_books(book('a','stats.a'),book('a','stats.b'))['ready'])
    def test_no_external_state_schema(self):
        a=book('a','stats.a');a['requires_playbooks']=['missing'];self.assertFalse(self.run_books(a)['ready'])
