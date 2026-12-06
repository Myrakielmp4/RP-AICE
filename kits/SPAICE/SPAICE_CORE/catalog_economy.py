"""Explicit operating cycles for a catalog owner, with one cash balance.
DBP1 retains its fixed capital limit: accumulated income cannot enlarge it.
Rates are author-reviewed policy, not inferred from Danger or Worth.
"""
import re
from .catalog_operations import Operations
from .catalog_engine import integer
from .game_save import exact, digest, check_values

LIMIT=999999

class OperatingEconomy(Operations):
 def __init__(self,spec,operations_policy,economy_policy):
  super().__init__(spec,operations_policy)
  exact(economy_policy,('rates',))
  raw=economy_policy['rates']
  if not isinstance(raw,dict):raise ValueError('Expected rates map')
  self.rates={}
  for k,v in raw.items():
   if k not in {str(i) for i in self.ids}:raise ValueError('Unknown rate option')
   exact(v,('income','upkeep'))
   if not all(integer(v[x],0,9999) for x in ('income','upkeep')):raise ValueError('Invalid rate')
   self.rates[int(k)]=dict(v)
  self.economy_policy={'rates':{str(i):v for i,v in self.rates.items()}}
 def initial(self,role):
  return dict(super().initial(role),cycles=0,income=0,upkeep_spent=0)
 def profile(self,role):
  p=super().profile(role)
  p['ruleset']='ops_econ_v1_'+digest({'catalog':self.hash,'repair':self.policy,'economy':self.economy_policy})[:34]
  p['domains'][role].update({k:{'type':'integer','min':0,'max':LIMIT} for k in ('cycles','income','upkeep_spent')})
  return p
 def valid(self,role,s):
  try:
   check_values(self.profile(role)['domains'][role],s)
   if not self.build_valid(s):return False
   a,r,d=(self.unmask(s[k]) for k in ('active','reserve','damage'));owned=a|r
   if not d<=owned or s['maintenance_spent']%self.policy['repair_cost'] or s['cycles']>s['seq'] or (s['cycles'] and not owned):return False
   if s['income']>s['cycles']*sum(self.rates.get(i,{}).get('income',0) for i in owned) or s['upkeep_spent']>s['cycles']*sum(self.rates.get(i,{}).get('upkeep',0) for i in owned):return False
   return self.base.totals(s)['remaining']+s['income']-s['maintenance_spent']-s['upkeep_spent']>=0
  except (ValueError,TypeError,KeyError):return False
 def projected(self,s):
  op=self.operational(s);owned=self.unmask(s['active'])|self.unmask(s['reserve'])
  return {'income':sum(self.rates.get(i,{}).get('income',0) for i in op),'upkeep':sum(self.rates.get(i,{}).get('upkeep',0) for i in owned)}
 def totals(self,s):
  q=super().totals(s);q['spent']+=s['upkeep_spent'];q['remaining']+=s['income']-s['upkeep_spent'];q.update(income=s['income'],upkeep_spent=s['upkeep_spent'],cycles=s['cycles'],capital_remaining=self.base.totals(s)['remaining']);return q
 def status(self,s):
  q=super().status(s);q['next_cycle']=self.projected(s);q['cycle_available']=self.step('maker',s,f"/dc {s['seq']+1} cycle")!=s;return q
 def step(self,role,s,message):
  if not self.valid(role,s) or not isinstance(message,str):return s
  m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) cycle',message)
  if not m:return super().step(role,s,message)
  if int(m[1])!=s['seq']+1 or not (self.unmask(s['active'])|self.unmask(s['reserve'])):return s
  q=self.projected(s);t=dict(s,seq=int(m[1]),cycles=s['cycles']+1,income=s['income']+q['income'],upkeep_spent=s['upkeep_spent']+q['upkeep'])
  return t if self.valid(role,t) else s

GUIDE=' Operating economy: /dc N cycle settles one explicit period. Operational installed options generate configured income; all purchased options including reserve incur their configured upkeep. Missing rates are zero. Net settlement is atomic: reject a negative balance or overflow. No passage of time is inferred. Cash is shared by construction, repairs and upkeep; DBP1 retains the original capital cap for owned options. Income, upkeep and cycles persist in Maker RPS1, not DBP1. Danger/Worth and reserve count are no longer separate status variables. Rates are experimental unless explicitly reviewed.'
