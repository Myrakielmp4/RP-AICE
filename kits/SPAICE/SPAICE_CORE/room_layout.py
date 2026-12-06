"""Bounded, neutral room-topology policies for catalog games.
Room assignments are authoring data; the player chooses the connectivity mode
per sector. This models reachability, not coordinates or an actor's movement.
"""
import copy,re
from .catalog_economy import OperatingEconomy
from .catalog_engine import Catalog,integer
from .game_save import exact,digest

GUIDE=(' Select a nondefault starting budget before any layout change. /layout reports the chosen topology for every sector (0=open, 1=linear, 2=fork). '
       '/dc N layout SECTOR MODE changes one sector topology in Master. Three abstract rooms per sector, assigned by the reviewed authoring policy; '
       '0 makes all rooms accessible, 1 requires clearing room 1 before 2 before 3, 2 requires room 1 before either 2 or 3. '
       'Empty and nonoperational rooms never block progress. Room access depends only on actual operational encounters and completed encounters. '
       'No coordinates, arbitrary player-created geometry or tracked physical position. The selected modes persist in the text save.')

class LayoutEconomy(OperatingEconomy):
 def __init__(self,spec,operations_policy,economy_policy,layout_policy):
  base=Catalog(spec);exact(layout_policy,('rooms',));r=layout_policy['rooms']
  if not isinstance(r,dict) or set(r)!={str(i) for i in base.ids} or not all(integer(x,1,3) for x in r.values()):raise ValueError('Complete canonical room assignment (1..3) required')
  if 'room_topology' in spec['source']:raise ValueError('Layout already compiled')
  self.original_spec=copy.deepcopy(spec);self.layout_policy=copy.deepcopy(layout_policy);self.rooms={int(k):v for k,v in r.items()}
  compiled=copy.deepcopy(spec);compiled['source']['room_topology']={'version':1,'policy_hash':digest(layout_policy)}
  super().__init__(compiled,operations_policy,economy_policy)
 def initial(self,role):return dict(super().initial(role),layout='0'*len(self.spec['sectors']))
 def profile(self,role):
  p=super().profile(role);p['ruleset']='layout_v1_'+digest(p)[:35];p['domains'][role]['layout']={'type':'text','max_bytes':len(self.spec['sectors'])};return p
 def valid(self,role,s):
  return isinstance(s,dict) and isinstance(s.get('layout'),str) and len(s['layout'])==len(self.spec['sectors']) and re.fullmatch('[012]+',s['layout']) is not None and super().valid(role,s)
 def step(self,role,s,message):
  if not self.valid(role,s) or not isinstance(message,str):return s
  m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) layout ([1-9]) ([012])',message)
  if not m:return super().step(role,s,message)
  seq,sec,mode=int(m[1]),int(m[2]),m[3]
  if seq!=s['seq']+1 or sec>len(s['layout']) or s['layout'][sec-1]==mode:return s
  t=dict(s,seq=seq,layout=s['layout'][:sec-1]+mode+s['layout'][sec:]);return t if self.valid(role,t) else s
 def room_for(self,origin,i):return self.rooms[i]
 def accessible(self,origin,active,visited,sector):
  if sector>len(origin['layout']):return set()
  modes=origin['layout'];pending={i for i in active-visited if self.items[i]['sector']==sector};mode=modes[sector-1]
  if mode=='0':return pending
  rooms={self.room_for(origin,i) for i in pending}
  if not rooms:return set()
  if mode=='1':return {i for i in pending if self.room_for(origin,i)==min(rooms)}
  return {i for i in pending if 1 not in rooms or self.room_for(origin,i)==1}
 def route_valid(self,origin,active,visited,sector,event):
  # A save may not claim a visit in a room whose preceding rooms are uncleared.
  for sec in range(1,len(origin['layout'])+1):
   mode=origin['layout'][sec-1]
   if mode=='0':continue
   pending={self.room_for(origin,i) for i in active-visited if self.items[i]['sector']==sec}
   done={self.room_for(origin,i) for i in visited if self.items[i]['sector']==sec}
   if mode=='1' and pending and done and max(done)>min(pending):return False
   if mode=='2' and 1 in pending and done.intersection({2,3}):return False
  return not event or event in self.accessible(origin,active,visited,sector)
 def layout_report(self,s):return 'layout='+s['layout']+'; 0=open; 1=linear; 2=fork'
