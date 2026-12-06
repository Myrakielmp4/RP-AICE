"""Optional deterministic abstract operational stress test, not a narrative encounter."""
import copy,re
from .staffing import StaffedEconomy
from .catalog_engine import MOD,integer
from .game_save import exact,digest

GUIDE=(' /dc N raid SECTOR LEVEL runs a bounded operational stress test in one sector; 0 means all sectors. Levels 1, 2, 3 give base failure probabilities of 25, 50, 75 percent. '
       'Each round samples one previously untested operational non-staff entry, then rolls for damage; operational staff in the same assigned room reduce the failure probability (maximum reduction 30 points). '
       'Recompute dependencies after damage. No attack narrative, individual injuries, wages, reward or player action is inferred. Legacy bare raid remains a single incident. '
       'Damage and RNG persist in the same RPS1. Report counts refer to newly damaged entries and newly unavailable entries, including those damaged. Rates are provisional game parameters.')
COMMAND=re.compile(r'/dc ([1-9][0-9]{0,5}) raid ([0-9]) ([123])')
class RaidEconomy(StaffedEconomy):
 def __init__(self,spec,operations_policy,economy_policy,layout_policy,staffing_policy,raid_policy):
  exact(raid_policy,('rounds','staff_bonus'))
  if not integer(raid_policy['rounds'],1,6) or not integer(raid_policy['staff_bonus'],0,30):raise ValueError('Invalid raid policy')
  if 'raid_policy' in spec['source']:raise ValueError('Already compiled raid policy')
  self.raid_policy=dict(raid_policy);spec=copy.deepcopy(spec);spec['source']['raid_policy']={'version':1,'policy_hash':digest(self.raid_policy)}
  super().__init__(spec,operations_policy,economy_policy,layout_policy,staffing_policy)
 def step(self,role,s,message):
  if not isinstance(message,str):return s
  m=COMMAND.fullmatch(message)
  if not m:return super().step(role,s,message)
  if not self.valid(role,s):return s
  seq,sector,level=map(int,m.groups())
  if seq!=s['seq']+1 or sector>len(self.spec['sectors']):return s
  t=dict(s,seq=seq);tested=set();damage=self.unmask(s['damage'])
  for _ in range(self.raid_policy['rounds']):
   op=self.operational(t);targets=sorted(i for i in op-tested if i not in self.staff_index and (not sector or self.items[i]['sector']==sector))
   if not targets:break
   t['raid_rng']=t['raid_rng']*48271%MOD;i=targets[t['raid_rng']%len(targets)];tested.add(i)
   support=sum(j in op and self.items[j]['sector']==self.items[i]['sector'] and self.room_for(t,j)==self.room_for(t,i) for j in self.staff_ids)
   threshold=25*level-min(30,support*self.raid_policy['staff_bonus'])
   t['raid_rng']=t['raid_rng']*48271%MOD
   if t['raid_rng']%100<max(0,threshold):damage.add(i);t['damage']=self.mask(damage)
  return t if tested and self.valid(role,t) else s
 def raid_report(self,s,t):
  return f"; raid damaged={len(self.unmask(t['damage'])-self.unmask(s['damage']))}; unavailable={len(self.operational(s)-self.operational(t))}"
