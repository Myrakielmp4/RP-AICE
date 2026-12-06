import copy,unittest
from test_confirmed_native import plan, native,cue,start,command
from dynamic_state import simulate

def spatial():
 p=plan();p['places']=['town','forest'];p['dynamics']['grids']={'town':{'width':3,'height':2,'blocked':[[1,1]],'terrain':[{'x':1,'y':0,'minutes':2}]},'forest':{'width':2,'height':2,'blocked':[],'terrain':[]}};p['dynamics']['positions']={'town':[0,0],'forest':[0,0]};p['links']=[{'source':'town','target':'forest','minutes':3,'requires':{'all':['key'],'any':[],'none':[]}}];a=lambda *s:dict(steps=list(s),requires=dict(all=[],any=[],none=[]),cooldown=0)
 p['actions'].update(east=a(dict(op='move',dx=1,dy=0)),south=a(dict(op='move',dx=0,dy=1)),key=a(dict(op='flag',id='key')),travel=a(dict(op='travel',target='forest')),rollback=a(dict(op='move',dx=1,dy=0),dict(op='resource',id='food',delta=-99)))
 return p
class Spatial(unittest.TestCase):
 def test_prefixes(self):
  p=spatial();events=[('travel',0),('east',0),('south',1),('rollback',1),('key',1),('travel',2),('east',3),('east',4)]
  for i in range(len(events)+1):
   c=cue(native(p,[start(p)]+[command(p,j+1,r,a) for j,(a,r) in enumerate(events[:i])]))
   q=copy.deepcopy(p);q['events']=[dict(id='e'+str(j+1),action=a,revision=r) for j,(a,r) in enumerate(events[:i])];e=simulate(q);s=e['snapshot']
   for k in ('minute','revision','location','positions','effects','cooldowns'):self.assertEqual(c[k],s[k],k)
   self.assertEqual(c['resources'],{k:v['value'] for k,v in s['resources'].items()})
   if i:self.assertEqual(c['reason'],e['events'][-1].get('reason'))
 def test_recurrence_block(self):
  p=spatial();p['dynamics']['recurring']['hunger'].update(policy='block',delta=-50);c=cue(native(p,[start(p),command(p,1,0,'east')]));self.assertEqual(c['positions']['town'],[0,0]);self.assertEqual(c['minute'],0)
 def test_no_grid_at_destination(self):
  p=spatial();del p['dynamics']['grids']['forest'];del p['dynamics']['positions']['forest'];c=cue(native(p,[start(p),command(p,1,0,'key'),command(p,2,1,'travel'),command(p,3,2,'east')]));self.assertEqual(c['reason'],'grid_missing')
 def test_shortest_directed_route(self):
  p=spatial();p['places'].append('road');p['links'][0]['minutes']=10;p['links']+= [dict(source='town',target='road',minutes=2,requires=dict(all=[],any=[],none=[])),dict(source='road',target='forest',minutes=2,requires=dict(all=[],any=[],none=[]))];p['actions']['return']={'steps':[dict(op='travel',target='town')],'requires':dict(all=[],any=[],none=[]),'cooldown':0}
  c=cue(native(p,[start(p),command(p,1,0,'travel'),command(p,2,1,'return')]));self.assertEqual(c['minute'],4);self.assertEqual(c['location'],'forest');self.assertEqual(c['reason'],'unreachable')
 def test_travel_rollback(self):
  p=spatial();p['actions']['travel']['steps'].append(dict(op='resource',id='food',delta=-99));c=cue(native(p,[start(p),command(p,1,0,'key'),command(p,2,1,'travel')]));self.assertEqual(c['location'],'town');self.assertEqual(c['minute'],0);self.assertEqual(c['resources']['food'],10)
