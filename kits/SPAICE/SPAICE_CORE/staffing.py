"""Optional, compact same-owner placement of recruited catalog personnel.
Assignment affects room reachability, not consent, loyalty or a character's decisions.
"""
import copy,re
from .room_layout import LayoutEconomy
from .catalog_engine import Catalog
from .game_save import exact,digest
from .chat_save import row
GUIDE=(' /dc N assign ID ROOM assigns an active configured personnel entry to room 1, 2 or 3 of its original sector. Room 0 clears the assignment and restores the authored default. '
       'A configured staff entry is recruited by the ordinary catalog purchase; there is no second charge. This is an abstract assignment, not ownership of a person. '
       'Clear an assignment before moving the entry into reserve. Damage does not erase assignment. Multiple personnel may share a room. /staff reports live assignment digits as ID:room. '
       'Placement affects the copied dungeon and route access; no health, wages, loyalty or staff-capacity simulation is implied.')
class StaffedEconomy(LayoutEconomy):
 def __init__(self,spec,operations_policy,economy_policy,layout_policy,staffing_policy):
  c=Catalog(spec);exact(staffing_policy,('staff_ids',));ids=staffing_policy['staff_ids']
  if not isinstance(ids,list) or not 1<=len(ids)<=24 or any(type(i) is not int or i not in c.items or c.items[i]['review_required'] for i in ids) or len(set(ids))!=len(ids):raise ValueError('Invalid staff IDs')
  if 'staffing_policy' in spec['source']:raise ValueError('Already compiled staffing policy')
  self.staff_ids=sorted(ids);self.staff_index={i:k for k,i in enumerate(self.staff_ids)};self.staffing_policy={'staff_ids':self.staff_ids}
  self.unstaffed_spec=copy.deepcopy(spec);spec=copy.deepcopy(spec);spec['source']['staffing_policy']={'version':1,'policy_hash':digest(self.staffing_policy)}
  super().__init__(spec,operations_policy,economy_policy,layout_policy)
  # Guarantee even a syntactically maximal row fits the immutable origin field.
  p=self.profile('maker');maximal={k:(v['max'] if v['type']=='integer' else '0'*v['max_bytes']) for k,v in p['domains']['maker'].items()}
  if len(row(p,'maker',maximal,'abcdefghijkl'))>200:raise ValueError('Staffing profile exceeds 200-byte origin row')
 def initial(self,role):return dict(super().initial(role),staffing='0'*len(self.staff_ids))
 def profile(self,role):
  p=super().profile(role);p['ruleset']='staff_v1_'+digest(p)[:39];p['domains'][role]['staffing']={'type':'text','max_bytes':len(self.staff_ids)};return p
 def valid(self,role,s):
  if not super().valid(role,s):return False
  v=s.get('staffing');a=self.unmask(s['active'])
  return isinstance(v,str) and len(v)==len(self.staff_ids) and re.fullmatch('[0123]+',v) is not None and all(x=='0' or i in a for i,x in zip(self.staff_ids,v))
 def step(self,role,s,message):
  if not self.valid(role,s) or not isinstance(message,str):return s
  m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) assign ([1-9][0-9]{0,3}) ([0123])',message)
  if not m:return super().step(role,s,message)
  seq,i,r=int(m[1]),int(m[2]),m[3];k=self.staff_index.get(i)
  if seq!=s['seq']+1 or k is None or i not in self.unmask(s['active']) or s['staffing'][k]==r:return s
  t=dict(s,seq=seq,staffing=s['staffing'][:k]+r+s['staffing'][k+1:]);return t if self.valid(role,t) else s
 def room_for(self,s,i):
  k=self.staff_index.get(i);return int(s['staffing'][k]) or self.rooms[i] if k is not None else self.rooms[i]
 def staff_report(self,s):return 'staff id:assigned-room='+','.join(f'{i}:{v}' for i,v in zip(self.staff_ids,s['staffing']))+'; 0=default'
