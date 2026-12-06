"""Operational Maker variant: neutral incident, outage and repair simulation.
Construction and operating expenditures share one authoritative budget. The
DBP1 export is a derived playable snapshot, not the complete Maker state.
"""
import re
from .catalog_engine import Catalog, MOD, integer
from .game_save import exact, digest, check_values

class Operations(Catalog):
 def __init__(self,spec,policy):
  super().__init__(spec)
  exact(policy,('repair_cost',))
  if not integer(policy['repair_cost'],1,99999):raise ValueError('Invalid repair cost')
  self.policy=dict(policy)
  self.base=Catalog(spec)
 def initial(self,role):
  if role!='maker':raise ValueError('Operations owns Maker only; use base catalog for Breaker')
  return dict(super().initial(role),damage=self.zero,maintenance_spent=0,raid_rng=1)
 def profile(self,role):
  if role!='maker':raise ValueError('Operations owns Maker only')
  p=self.base.profile(role)
  p['ruleset']='ops_v1_'+digest({'catalog':self.hash,'policy':self.policy})[:40]
  p['domains'][role].update(damage={'type':'text','max_bytes':self.width},maintenance_spent={'type':'integer','min':0,'max':99999},raid_rng={'type':'integer','min':1,'max':MOD-1})
  return p
 def valid(self,role,s):
  try:
   check_values(self.profile(role)['domains'][role],s)
   if not self.build_valid(s):return False
   a=self.unmask(s['active']);r=self.unmask(s['reserve']);d=self.unmask(s['damage'])
   return d<=a|r and s['maintenance_spent']%self.policy['repair_cost']==0 and self.base.totals(s)['remaining']>=s['maintenance_spent']
  except (ValueError,TypeError,KeyError):return False
 def operational(self,s):
  if not self.valid('maker',s):raise ValueError('Invalid operational state')
  available=self.unmask(s['active'])-self.unmask(s['damage']);reached=set()
  while True:
   new={i for i in available-reached if self.eligible(self.items[i],reached)}
   if not new:return reached
   reached|=new
 def totals(self,s):
  operational=self.operational(s);q=self.base.totals(s);q['remaining']-=s['maintenance_spent'];q['spent']+=s['maintenance_spent']
  q.update(danger=sum(self.items[i]['danger'] for i in operational),worth=sum(self.items[i]['worth'] for i in operational))
  return q
 def status(self,s):
  op=self.operational(s);active=self.unmask(s['active']);damaged=self.unmask(s['damage'])
  return {'totals':self.totals(s),'operational_ids':sorted(op),'damaged_ids':sorted(damaged),'offline_ids':sorted(active-op),'repairable_ids':sorted(damaged) if self.totals(s)['remaining']>=self.policy['repair_cost'] else [],'native_verified':False}
 def blueprint(self,s):
  op=self.operational(s);a=self.unmask(s['active']);r=self.unmask(s['reserve'])
  return self.base.blueprint({'budget':s['budget'],'active':self.mask(op),'reserve':self.mask(r|(a-op))})
 def step(self,role,s,message):
  if not self.valid(role,s) or not isinstance(message,str):return s
  m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) (raid|repair(?: [1-9][0-9]{0,3}))',message)
  if m:
   if int(m[1])!=s['seq']+1:return s
   t=dict(s,seq=int(m[1]));damaged=self.unmask(s['damage'])
   if m[2]=='raid':
    targets=sorted(self.operational(s))
    if not targets:return s
    t['raid_rng']=s['raid_rng']*48271%MOD;damaged.add(targets[t['raid_rng']%len(targets)])
   else:
    i=int(m[2].split()[1]);cost=self.policy['repair_cost']
    if i not in damaged or self.totals(s)['remaining']<cost:return s
    damaged.remove(i);t['maintenance_spent']+=cost
   t['damage']=self.mask(damaged)
   return t if self.valid(role,t) else s
  return super().step(role,s,message)

GUIDE=' Operations mode: /dc N raid runs a deterministic neutral incident against one operational installation; /dc N repair ID restores a damaged purchased installation for the configured fixed DP cost. Damage persists in reserve. Offline dependencies do not operate until restored. Danger and Worth describe only operational content; active_count still counts installed slots. /blueprint exports an operational DBP1 snapshot (offline installations moved to reserve in the snapshot); /save preserves full maintenance state. Never claim the snapshot preserves maintenance expenditure or damage.'
