import json, shutil, subprocess, unittest
from programmable_mechanics import catalog, compose, calculate

class ProgrammableMechanicsTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(catalog()),34)
    def test_clock_rollover(self):
        self.assertEqual(calculate('clock',{'minute':1430,'elapsed':25}),15)
    def test_elapsed_time(self):
        self.assertEqual(calculate('elapsed',{'total':1440,'elapsed':30}),1470)
    def test_travel(self):
        self.assertEqual(calculate('travel',{'distance':1500,'speed':100}),15)
    def test_scale(self):
        self.assertEqual(calculate('scale',{'size':175,'factor':3}),525)
    def test_needs_clamp(self):
        self.assertEqual(calculate('needs',{'available':5,'used':10}),0)
    def test_trade(self):
        self.assertEqual(calculate('trade',{'balance':100,'price':15,'quantity':3}),55)
    def test_insufficient_funds(self):
        with self.assertRaises(ValueError):calculate('trade',{'balance':10,'price':15,'quantity':1})
    def test_inventory(self):
        self.assertEqual(calculate('inventory',{'count':12,'removed':5}),7)
        with self.assertRaises(ValueError):calculate('inventory',{'count':3,'removed':5})
    def test_progress(self):
        self.assertEqual(calculate('progress',{'xp':100,'gain':25}),125)
    def test_relation_clamp(self):
        self.assertEqual(calculate('relation',{'score':95,'delta':20}),100)
        self.assertEqual(calculate('relation',{'score':5,'delta':-20}),0)
    def test_invalid_inputs(self):
        for name,values in [('travel',{'distance':1,'speed':0}),('clock',{'minute':1440,'elapsed':1}),('needs',{'available':True,'used':1}),('trade',{'balance':100,'price':-1,'quantity':2}),('scale',{'size':1,'factor':1,'extra':0}),('scale',{'size':1000001,'factor':1}),('travel',{'distance':1,'speed':3})]:
            with self.subTest(name=name,values=values),self.assertRaises(ValueError):calculate(name,values)
    def test_unknown_recipe(self):
        with self.assertRaises(ValueError):calculate('unknown',{})
    def test_selection_validation(self):
        row={'id':'clock','inputs':{'minute':1430,'elapsed':25}}
        for rows in [[],[row,row],[{'id':'clock','inputs':row['inputs'],'extra':1}]]:
            with self.assertRaises(ValueError):compose(rows)
    def test_candidate_metadata(self):
        r=compose([{'id':'clock','inputs':{'minute':1430,'elapsed':25}},{'id':'trade','inputs':{'balance':100,'price':15,'quantity':3}}])
        self.assertEqual([x['value'] for x in r['results']],[15,55])
        self.assertFalse(r['native_verified']);self.assertFalse(r['free_release_certified'])
        self.assertEqual(r['mode'],'confirmed_snapshot')
    def test_native_qr_flags_and_commands(self):
        from STAICE_CORE.automation import audit_qr, EVENTS
        r=compose([{'id':'clock','inputs':{'minute':1430,'elapsed':25}},{'id':'trade','inputs':{'balance':100,'price':15,'quantity':3}}]);q=r['native'];self.assertTrue(audit_qr(q)['valid'])
        self.assertFalse(q['injectInput']);self.assertFalse(q['disableSend'])
        for row in q['qrList']:
            self.assertTrue(row['preventAutoExecute']);self.assertFalse(row['automationId']);self.assertTrue(all(not row[k] for k in EVENTS))
        self.assertEqual(q['qrList'][0]['message'],'/add 1430 25 | /mod {{pipe}} 1440 | /echo Minute of day: {{pipe}} min')
        self.assertEqual(q['qrList'][1]['message'],'/mul 15 3 | /sub 100 {{pipe}} | /echo Balance after purchase: {{pipe}} minor currency units')
    def test_manual_snapshot_absolute_and_scoped(self):
        from programmable_mechanics import manual_snapshot
        a=manual_snapshot('hero','progress',{'xp':100,'gain':25});self.assertEqual(a['commit'],'/setvar key=rpaice_hero_progress 125');self.assertEqual(a['inspect'],'/getvar rpaice_hero_progress | /echo {{pipe}}')
        with self.assertRaises(ValueError):manual_snapshot('hero | /gen','progress',{'xp':100,'gain':25})
    def test_all_recipes_command_arithmetic(self):
        # Independent flat numeric subset model, NOT the STscript parser.
        examples=[('clock',dict(minute=1430,elapsed=25)),('elapsed',dict(total=1440,elapsed=30)),('travel',dict(distance=1500,speed=100)),('scale',dict(size=175,factor=3)),('needs',dict(available=5,used=10)),('trade',dict(balance=100,price=15,quantity=3)),('inventory',dict(count=12,removed=5)),('progress',dict(xp=100,gain=25)),('relation',dict(score=5,delta=-20))]
        import operator
        ops={'/add':operator.add,'/sub':operator.sub,'/mul':operator.mul,'/div':operator.truediv,'/mod':operator.mod,'/max':max,'/min':min}
        r=compose([{'id':i,'inputs':v} for i,v in examples]);
        for row,expected in zip(r['native']['qrList'],r['results']):
            n=None
            for segment in row['message'].split(' | ')[:-1]:
                cmd,a,b=segment.split();n=ops[cmd](*[n if x=='{{pipe}}' else int(x) for x in (a,b)])
            self.assertEqual(n,expected['value'])
