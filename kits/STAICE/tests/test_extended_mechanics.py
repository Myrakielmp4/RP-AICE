import json, math, operator, subprocess, unittest
from programmable_mechanics import catalog, calculate, compose, _steps

# Confirmed snapshots: no RNG, implicit time or state changes.
EXAMPLES = [
 ('custom_clock',dict(minute=1190,elapsed=30,day_minutes=1200),20),
 ('calendar_year',dict(day_index=365,days_per_month=30,months_per_year=12),2),
 ('calendar_month',dict(day_index=359,days_per_month=30,months_per_year=12),12),
 ('calendar_day',dict(day_index=359,days_per_month=30),30),
 ('deadline',dict(now=125,due=120),0),
 ('travel_ceil',dict(distance=1501,speed=100),16),
 ('grid_distance',dict(dx=3,dy=4,dz=2),9),
 ('scale_area',dict(area=200,factor=3),1800),
 ('scale_volume',dict(volume=200,factor=3),5400),
 ('mass',dict(volume=250,density=1000),250000),
 ('mana',dict(available=40,cost=15),25),
 ('dice_total',dict(sides=6,first=4,second=5,modifier=-2),7),
 ('probability',dict(chance=2500,sample=2500),1),
 ('action_margin',dict(total=18,difficulty=20),-2),
 ('level',dict(xp=999,per_level=250),4),
 ('quest_remaining',dict(total=7,completed=3),4),
]
class ExtendedMechanicsTests(unittest.TestCase):
    def test_examples(self):
        for id,inputs,expected in EXAMPLES:
            with self.subTest(id=id): self.assertEqual(calculate(id,inputs),expected)
    def test_catalog_keeps_old_ids(self):
        ids={x['id'] for x in catalog()}
        self.assertEqual(len(ids),34)
        self.assertTrue({'clock','elapsed','travel','scale','needs','trade','inventory','progress','relation'} <= ids)
    def test_calendar_boundaries(self):
        for day,year,month,date in [(0,1,1,1),(29,1,1,30),(30,1,2,1),(359,1,12,30),(360,2,1,1),(719,2,12,30),(720,3,1,1)]:
            args=dict(day_index=day,days_per_month=30,months_per_year=12)
            self.assertEqual(calculate('calendar_year',args),year)
            self.assertEqual(calculate('calendar_month',args),month)
            self.assertEqual(calculate('calendar_day',{k:v for k,v in args.items() if k!='months_per_year'}),date)
    def test_invalid_calendar(self):
        for args in [dict(day_index=-1,days_per_month=30,months_per_year=12),dict(day_index=0,days_per_month=0,months_per_year=12),dict(day_index=0,days_per_month=30,months_per_year=0)]:
            with self.assertRaises(ValueError):calculate('calendar_year',args)
    def test_custom_day_validation(self):
        with self.assertRaises(ValueError):calculate('custom_clock',dict(minute=1200,elapsed=1,day_minutes=1200))
    def test_rounding_boundaries(self):
        for d in [1,2,3,7,999,1000000]:
            for n in {0,1,d-1,d,min(d+1,1000000),1000000}:
                self.assertEqual(calculate('travel_ceil',dict(distance=n,speed=d)),(n+d-1)//d)
                self.assertEqual(calculate('level',dict(xp=n,per_level=d)),1+n//d)
    def test_probability_endpoints(self):
        for chance,sample,result in [(0,1,0),(0,10000,0),(10000,1,1),(10000,10000,1),(1,1,1),(1,2,0),(9999,10000,0)]:
            self.assertEqual(calculate('probability',dict(chance=chance,sample=sample)),result)
    def test_probability_invalid_sample(self):
        for n in [0,10001,True]:
            with self.assertRaises(ValueError):calculate('probability',dict(chance=10000,sample=n))
    def test_dice_faces(self):
        for n in [0,7]:
            with self.assertRaises(ValueError):calculate('dice_total',dict(sides=6,first=n,second=1,modifier=0))
    def test_mana_rejects_overdraw(self):
        with self.assertRaises(ValueError):calculate('mana',dict(available=10,cost=11))
    def test_quest_rejects_overcomplete(self):
        with self.assertRaises(ValueError):calculate('quest_remaining',dict(total=3,completed=4))
    def test_volume_maximum_exact(self):
        self.assertEqual(calculate('scale_volume',dict(volume=1000000,factor=1000)),10**15)
    def test_deadline_before_due(self):
        self.assertEqual(calculate('deadline',dict(now=100,due=120)),20)
    def test_native_all_extended(self):
        result=compose([dict(id=i,inputs=v) for i,v,_ in EXAMPLES])
        self.assertFalse(result['native_verified']);self.assertFalse(result['free_release_certified'])
        book=result['native']
        if 'entries' in book:
            from VFAICE_CORE.native import audit_native
            self.assertNotEqual(audit_native(book)['status'],'blocked')
            entry=book['entries'][0];self.assertFalse(entry['enabled'])
            src=entry['scriptSource']+'\nconst c={state:{unchanged:true}};console.log(JSON.stringify([run(c),run(c)]));'
            a,b=json.loads(subprocess.check_output(['node','-e',src],text=True,timeout=5))
            self.assertEqual(a,b);self.assertEqual(a['state'],{'unchanged':True})
            for row,(_,_,value) in zip(result['results'],EXAMPLES):self.assertIn(f"{row['label']}: {value} {row['unit']}",a['text'])
        else:
            from STAICE_CORE.automation import audit_qr, EVENTS
            self.assertTrue(audit_qr(book)['valid'])
            ops={'/add':operator.add,'/sub':operator.sub,'/mul':operator.mul,'/div':operator.truediv,'/mod':operator.mod,'/max':max,'/min':min,'/round':lambda x:math.floor(x+0.5)}
            for row,(_,_,value) in zip(book['qrList'],EXAMPLES):
                self.assertTrue(row['preventAutoExecute']);self.assertTrue(all(not row[k] for k in EVENTS));n=None
                for segment in row['message'].split(' | ')[:-1]:
                    cmd,*args=segment.split();n=ops[cmd](*[n if x=='{{pipe}}' else int(x) for x in args])
                self.assertEqual(n,value)
    def test_native_rounding_boundaries(self):
        # Native vFlip JS executed; ST only restricted documented arithmetic simulation.
        rows=[dict(id='travel_ceil',inputs=dict(distance=1000000,speed=999999)),dict(id='level',inputs=dict(xp=0,per_level=1000000))]
        result=compose(rows);native=result['native']
        if 'entries' in native:
            src=native['entries'][0]['scriptSource']+'\nconsole.log(JSON.stringify(run({state:null})));'
            text=json.loads(subprocess.check_output(['node','-e',src],text=True,timeout=5))['text']
            for row,value in zip(result['results'],[2,1]):self.assertIn(f"{row['label']}: {value} {row['unit']}",text)
        else:
            ops={'/add':operator.add,'/sub':operator.sub,'/mul':operator.mul,'/div':operator.truediv,'/round':lambda x:math.floor(x+0.5)}
            for row,value in zip(native['qrList'],[2,1]):
                n=None
                for segment in row['message'].split(' | ')[:-1]:
                    cmd,*args=segment.split();n=ops[cmd](*[n if x=='{{pipe}}' else int(x) for x in args])
                self.assertEqual(n,value)
