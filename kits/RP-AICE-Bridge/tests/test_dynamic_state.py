import unittest, copy
from dynamic_state import simulate, fork, project, calendar, restore

def action(*steps): return dict(steps=list(steps),requires=dict(all=[],any=[],none=[]),cooldown=0)
def plan():
    return dict(scope=dict(world='w',branch='main',actor='hero',epoch='e'),initial=dict(minute=0,resources={k:dict(value=v,capacity=100,unit=u) for k,v,u in [('food',10,'point'),('wallet',10,'coin'),('merchant',0,'coin'),('strength',5,'point')]},flags=[],quests=[],effects=[],deadlines={},cooldowns={},location='town',seed=42),quests={'start':[],'end':['start']},places=['town'],links=[],effects={'boost':dict(max_stacks=2,excludes=[])},actions={},events=[],dynamics=dict(recurring={'hunger':dict(first=2,interval=2,last=6,resource='food',delta=-3,policy='clamp')},modifiers={'boost':{'strength':2}},grids={'town':dict(width=3,height=2,blocked=[[1,1]],terrain=[dict(x=1,y=0,minutes=2)])},positions={'town':[0,0]},owners={'wallet':'hero','merchant':'npc'},objectives={'end':dict(success=dict(all=[],any=['key','bribe'],none=[]),failure=dict(all=['lost'],any=[],none=[]))},failed=[],views={'hero':dict(resources=['wallet','food'],flags=['key'],quests=['start','end'],effects=['boost'],location=True)}))
def run(p,*names):
    p['events']=[dict(id='e'+str(i),action=n,revision=i) for i,n in enumerate(names)];return simulate(p)
class DynamicTests(unittest.TestCase):
    def test_recurring(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=6));s=run(p,'wait')['snapshot'];self.assertEqual(s['resources']['food']['value'],1);self.assertEqual(s['next_due'],{});self.assertEqual([x['minute'] for x in s['ticks']],[2,4,6])
    def test_tick_rollback(self):
        p=plan();p['actions']['bad']=action(dict(op='advance',minutes=4),dict(op='resource',id='wallet',delta=-11));s=run(p,'bad')['snapshot'];self.assertEqual((s['minute'],s['ticks'],s['resources']['food']['value']),(0,[],10))
    def test_clamp(self):
        p=plan();p['initial']['resources']['food']['value']=2;p['actions']['wait']=action(dict(op='advance',minutes=4));self.assertEqual(run(p,'wait')['snapshot']['resources']['food']['value'],0)
    def test_block_tick(self):
        p=plan();p['initial']['resources']['food']['value']=2;p['dynamics']['recurring']['hunger']['policy']='block';p['actions']['wait']=action(dict(op='advance',minutes=4));self.assertEqual(run(p,'wait')['events'][0]['reason'],'recurring_resource_bounds')
    def test_modifiers(self):
        p=plan();p['actions']['cast']=action(dict(op='effect',id='boost',duration=2),dict(op='effect',id='boost',duration=4));p['actions']['wait']=action(dict(op='advance',minutes=2));self.assertEqual(run(p,'cast','wait')['snapshot']['effective']['strength'],7)
    def test_movement(self):
        p=plan();p['actions']['move']=action(dict(op='move',dx=1,dy=0));s=run(p,'move')['snapshot'];self.assertEqual((s['positions']['town'],s['minute'],s['resources']['food']['value']),([1,0],2,7))
    def test_collision(self):
        p=plan();p['actions']['move']=action(dict(op='move',dx=1,dy=0),dict(op='move',dx=0,dy=1));r=run(p,'move');self.assertEqual(r['events'][0]['reason'],'collision');self.assertEqual(r['snapshot']['positions']['town'],[0,0])
    def test_transfer(self):
        p=plan();p['actions']['pay']=action(dict(op='transfer',source='wallet',target='merchant',amount=4));s=run(p,'pay')['snapshot']['resources'];self.assertEqual((s['wallet']['value'],s['merchant']['value']),(6,4))
    def test_transfer_bounds(self):
        p=plan();p['initial']['resources']['merchant']['value']=99;p['actions']['pay']=action(dict(op='transfer',source='wallet',target='merchant',amount=4));r=run(p,'pay');self.assertEqual(r['snapshot']['resources']['wallet']['value'],10);self.assertEqual(r['events'][0]['reason'],'transfer_bounds')
    def test_transfer_unit(self):
        p=plan();p['initial']['resources']['merchant']['unit']='gem';p['actions']['pay']=action(dict(op='transfer',source='wallet',target='merchant',amount=4));self.assertRaises(ValueError,simulate,p)
    def test_alternative(self):
        p=plan();p['actions']['win']=action(dict(op='quest',id='start'),dict(op='flag',id='bribe'),dict(op='resolve',id='end',outcome='success'));self.assertEqual(run(p,'win')['snapshot']['quests'],['end','start'])
    def test_failure(self):
        p=plan();p['actions']['lose']=action(dict(op='flag',id='lost'),dict(op='resolve',id='end',outcome='failure'));p['actions']['win']=action(dict(op='quest',id='start'),dict(op='flag',id='key'),dict(op='resolve',id='end',outcome='success'));r=run(p,'lose','win');self.assertEqual(r['snapshot']['failed'],['end']);self.assertEqual(r['events'][1]['reason'],'quest_terminal')
    def test_bypass(self):
        p=plan();p['actions']['win']=action(dict(op='quest',id='end'));self.assertRaises(ValueError,simulate,p)
    def test_projection(self):
        p=plan();p['initial']['flags']=['secret','key'];p['actions']['roll']=action(dict(op='roll',id='hidden',sides=6));r=run(p,'roll');s=project(p,r,'hero');self.assertEqual(s['flags'],['key']);self.assertNotIn('seed',s);self.assertNotIn('draws',s);self.assertNotIn('merchant',s['resources'])
    def test_projection_binding(self):
        p=plan();r=simulate(p);r['snapshot']['resources']['wallet']['value']=90;self.assertRaises(ValueError,project,p,r,'hero')
    def test_fork(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=2));r=run(p,'wait','wait');q=fork(p,r['checkpoints'][1],'alternate');self.assertEqual(q['scope']['branch'],'alternate');self.assertEqual(len(q['events']),1);self.assertEqual(simulate(q)['snapshot']['minute'],2);self.assertEqual(len(p['events']),2)
    def test_restore(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=2));r=run(p,'wait','wait');self.assertEqual(restore(p,r['checkpoints'][1])['resources']['food']['value'],7)
    def test_calendar(self):
        self.assertEqual(calendar(1500,60,24,[30,30],1),dict(year=1,month=1,day=2,hour=1,minute=0))
    def test_replay(self):
        p=plan();p['actions']['wait']=action(dict(op='advance',minutes=2));r=run(p,'wait');p['events'].append(copy.deepcopy(p['events'][0]));self.assertEqual(simulate(p)['snapshot'],r['snapshot'])
    def test_no_mutation(self):
        p=plan();before=copy.deepcopy(p);simulate(p);self.assertEqual(p,before)
    def test_native_false(self):
        r=simulate(plan());self.assertFalse(r['native_verified']);self.assertFalse(r['auto_commit'])
    def test_invalid_start(self):
        p=plan();p['dynamics']['recurring']['hunger']['first']=0;self.assertRaises(ValueError,simulate,p)
    def test_tick_limit(self):
        p=plan();p['dynamics']['recurring']['hunger'].update(first=1,interval=1,last=5000);p['actions']['wait']=action(dict(op='advance',minutes=5000));r=run(p,'wait');self.assertEqual(r['events'][0]['reason'],'tick_limit');self.assertEqual(r['snapshot']['minute'],0)
    def test_production(self):
        p=plan();p['actions']['make']=action(dict(op='produce',inputs={'food':2},outputs={'wallet':3}));s=run(p,'make')['snapshot']['resources'];self.assertEqual((s['food']['value'],s['wallet']['value']),(8,13))
    def test_production_no_partial(self):
        p=plan();p['actions']['make']=action(dict(op='produce',inputs={'food':2},outputs={'wallet':100}));r=run(p,'make');self.assertEqual(r['snapshot']['resources']['food']['value'],10);self.assertEqual(r['events'][0]['reason'],'production_bounds')
    def test_require_effective_stat(self):
        p=plan();p['actions']['cast']=action(dict(op='effect',id='boost',duration=2),dict(op='require_stat',id='strength',minimum=7));self.assertEqual(run(p,'cast')['events'][0]['status'],'committed');p['actions']['cast']['steps'].insert(1,dict(op='advance',minutes=2));self.assertEqual(run(p,'cast')['events'][0]['reason'],'stat_prerequisite')
    def test_conditional_recurrence(self):
        p=plan();p['dynamics']['recurring']['hunger']['when']={'resource':'strength','minimum':6};p['actions']['wait']=action(dict(op='advance',minutes=4),dict(op='resource',id='strength',delta=1),dict(op='advance',minutes=2));s=run(p,'wait')['snapshot'];self.assertEqual(s['resources']['food']['value'],7);self.assertEqual([x['delta'] for x in s['ticks']],[0,0,-3])
if __name__=='__main__':unittest.main()
