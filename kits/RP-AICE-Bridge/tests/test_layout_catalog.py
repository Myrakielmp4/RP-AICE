import copy, unittest
from datetime import date
from layout_catalog import compose, transfer, assess, KINDS, ROUTES

D='2026-11-28'
P='janitor'; F='character.bio'
def card(kind='group'):
    return {'kind':kind,'title':'The Beacon','hook':'A storm is coming.', 'blocks':[{'id':'one','role':'cast','heading':'Mara','text':'Watchkeeper.'},{'id':'two','role':'cast','heading':'Rin','text':'Watchkeeper.'},{'id':'warn','role':'warnings','heading':'Content warnings','text':'Storm peril.'},{'id':'credit','role':'credits','heading':'Credits','text':'Original setting.'}]}
def evidence(mode='html',**changes):
    x={'platform':P,'field':F,'mode':mode,'date':D,'free':True,'source':'editor readback witness','subset':'passive-inline-v1' if mode=='html' else 'headings-v1'};x.update(changes);return [x]
class LayoutCatalogTests(unittest.TestCase):
    def run_compose(self, data=None, **kw):
        opts=dict(platform=P,field=F,as_of=D,requested='html',evidence=evidence());opts.update(kw);return compose(card() if data is None else data,**opts)
    def test_group_repeated_text_retained(self):
        r=self.run_compose();self.assertEqual(r['output'].count('Watchkeeper.'),2);self.assertEqual(r['block_ids'],['one','two','warn','credit'])
    def test_all_kinds_defined(self): self.assertEqual(set(KINDS),{'character','group','world','scenario','collection','post'})
    def test_no_fake_native_field(self):
        with self.assertRaises(ValueError):self.run_compose(field='personality')
    def test_cross_field_evidence_rejected(self):self.assertEqual(self.run_compose(evidence=evidence(field='other'))['mode'],'text')
    def test_stale_evidence_rejected(self):self.assertEqual(self.run_compose(evidence=evidence(date='2026-11-27'))['mode'],'text')
    def test_free_gate(self):self.assertEqual(self.run_compose(evidence=evidence(free=False))['mode'],'text')
    def test_subset_gate(self):self.assertEqual(self.run_compose(evidence=evidence(subset='unknown'))['mode'],'text')
    def test_saucepan_no_html(self):self.assertEqual(self.run_compose(platform='saucepan',field='companion.long_description',evidence=evidence(platform='saucepan',field='companion.long_description'))['mode'],'text')
    def test_compact_reduces_markup(self):
        a=self.run_compose();b=self.run_compose(density='compact');self.assertLess(b['counts']['utf8'],a['counts']['utf8']);self.assertEqual(a['block_ids'],b['block_ids'])
    def test_budget_prefers_compact(self):
        n=self.run_compose(density='compact')['counts']['utf8'];r=self.run_compose(limit=n,unit='utf8');self.assertEqual((r['mode'],r['density']),('html','compact'))
    def test_overflow_preserves_copy(self):
        r=self.run_compose(limit=5);self.assertEqual(r['status'],'BLOCKED_LENGTH');self.assertIn('Storm peril.',r['output']);self.assertIn('Original setting.',r['output'])
    def test_escaping(self):
        d=card();d['blocks'][0]['text']='<script>alert(1)</script>';r=self.run_compose(d);self.assertNotIn('<script>',r['output']);self.assertIn('&lt;script&gt;',r['output'])
    def test_duplicate_id(self):
        d=card();d['blocks'][1]['id']='one';self.assertRaises(ValueError,self.run_compose,d)
    def test_missing_role_not_certified(self):
        d=card();d['blocks']=d['blocks'][2:];r=self.run_compose(d);self.assertIn('cast',r['missing_roles']);self.assertEqual(r['status'],'PROVISIONAL')
    def test_localization(self):
        d=card();d['blocks'][2]['heading']='Avertissements';self.assertIn('Avertissements',self.run_compose(d)['output'])
    def test_invalid_theme_rejected(self): self.assertRaises(ValueError,self.run_compose,theme='made-up')
    def test_review_unknown_not_zero_or_pass(self):
        r=assess(self.run_compose(),{});self.assertIsNone(r['score']);self.assertGreater(r['unknown_weight'],0)
    def test_review_full_score(self):
        r=assess(self.run_compose(),{k:{'grade':2,'reason':'Inspected actual candidate'} for k in ('hierarchy','readability','universe_fit','information','mobile','desktop','native_readback','rights_and_warnings')});self.assertEqual(r['score'],100);self.assertFalse(r['native_certified'])
    def test_review_no_reason(self):self.assertRaises(ValueError,assess,self.run_compose(),{'hierarchy':{'grade':2}})
    def test_transfer_preserves_and_reports_loss(self):
        d=card();before=copy.deepcopy(d);r=transfer(d,source_mode='html',source_theme='fantasy',platform='saucepan',field='companion.long_description',as_of=D,requested='markdown');self.assertEqual(d,before);self.assertEqual(r['source'],before);self.assertIn('format',r['visual_losses']);self.assertEqual(r['semantic_losses'],[]);self.assertFalse(r['native_verified'])
    def test_transfer_assets_unresolved(self):
        r=transfer(card(),source_mode='html',source_theme='fantasy',assets=[{'id':'cover','type':'image','description':'Cover illustration'}],platform=P,field=F,as_of=D,requested='html',evidence=evidence());self.assertEqual(r['unresolved_assets'][0]['id'],'cover');self.assertEqual(r['status'],'PROVISIONAL')
    def test_incompatible_kind(self):
        self.assertRaises(ValueError,self.run_compose,card('collection'))
    def test_invalid_evidence_date(self):self.assertRaises(ValueError,self.run_compose,as_of='today')
    def test_no_mutation(self):
        d=card();old=copy.deepcopy(d);self.run_compose(d);self.assertEqual(d,old)
if __name__=='__main__':unittest.main()
