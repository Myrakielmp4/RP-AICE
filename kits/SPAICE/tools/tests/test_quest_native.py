import copy,unittest
from test_confirmed_native import plan,lua,cmd
from SPAICE_CORE.quest_native import pack,decode
from dynamic_state import simulate

def quest_plan():
 p=plan();p['quests']={'intro':[],'end':['intro']};p['dynamics']['objectives']={'end':{'success':{'all':[],'any':['key','bribe'],'none':['lost']},'failure':{'all':['lost'],'any':[],'none':[]}}};a=lambda *s,req=None:dict(steps=list(s),requires=req or dict(all=[],any=[],none=[]),cooldown=0)
 p['actions'].update(intro=a(dict(op='quest',id='intro')),key=a(dict(op='flag',id='key')),win=a(dict(op='resolve',id='end',outcome='success')),lose=a(dict(op='flag',id='lost'),dict(op='resolve',id='end',outcome='failure')),rollback=a(dict(op='flag',id='bribe'),dict(op='roll',id='die',sides=6),dict(op='resource',id='food',delta=-99)),reward=a(dict(op='resource',id='food',delta=1),req=dict(all=['key'],any=[],none=['lost'])))
 return p
class Quests(unittest.TestCase):
 def compare(self,events):
  p=quest_plan();b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];q=copy.deepcopy(p)
  for n,(a,r) in enumerate(events,1):
   s=lua(b,s,cmd(b,n,r,a));o=decode(p,s);q['events'].append(dict(id='e'+str(n),revision=r,action=a));e=simulate(q);snap=e['snapshot']
   for k in ('revision','minute','flags','quests','failed','seed'):self.assertEqual(o[k],snap[k],k)
   self.assertEqual(o['resources'],{k:v['value'] for k,v in snap['resources'].items()});self.assertEqual(o['status'],e['events'][-1]['status']);self.assertEqual(o['last_draw'],snap['draws'][-1]['value'] if snap['draws'] else None)
  return o
 def test_success(self): self.assertEqual(self.compare([('reward',0),('intro',0),('win',1),('rollback',1),('key',1),('win',2),('win',3),('reward',3)])['quests'],['end','intro'])
 def test_failure(self): self.assertEqual(self.compare([('lose',0),('intro',1),('key',2),('win',3)])['failed'],['end'])
 def test_state_validation(self):
  p=quest_plan();b=pack(p,public_only=True);s=b['initial_state']['rpa_state'];bad=s[:-1]+'1';self.assertEqual(lua(b,bad,cmd(b,1,0,'key')),'NO_UPDATE');self.assertRaises(ValueError,decode,p,bad)
 def test_single_owner(self):
  from SPAICE_CORE.builder import build
  b=pack(quest_plan(),public_only=True);self.assertEqual(len(b['portfolio_row']['plan']['variables']),1);self.assertTrue(build(dict(b['playbook_request'],reviewed=True))['ready'])
 def test_unknown_domain(self):
  p=quest_plan();p['actions']['key']['cooldown']=2;self.assertRaises(ValueError,pack,p,public_only=True)
 def test_repeat(self):
  p=quest_plan();b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'key'));self.assertEqual(lua(b,s,cmd(b,1,0,'key')),'NO_UPDATE')
 def test_no_dice(self):
  p=quest_plan();p['actions'].pop('rollback');b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'key'));self.assertEqual(decode(p,s)['seed'],42);parts=s.split('|');parts[7]='43';parts[8]='1';bad='|'.join(parts);self.assertEqual(lua(b,bad,cmd(b,2,1,'intro')),'NO_UPDATE');self.assertRaises(ValueError,decode,p,bad)
 def test_initial_completed(self):
  p=quest_plan();p['initial']['flags']=['key'];p['initial']['quests']=['intro'];b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'win'));self.assertEqual(decode(p,s)['quests'],['end','intro'])
 def test_reject_invalid_quest_mask(self):
  p=quest_plan();b=pack(p,public_only=True);s=lua(b,b['initial_state']['rpa_state'],cmd(b,1,0,'key'));bad=s[:-3]+'010';self.assertEqual(lua(b,bad,cmd(b,2,1,'intro')),'NO_UPDATE');self.assertRaises(ValueError,decode,p,bad)
