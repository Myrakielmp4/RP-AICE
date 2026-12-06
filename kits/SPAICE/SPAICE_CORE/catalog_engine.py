"""Portable catalog construction and neutral expedition engine (local reference model).
Bit masks are ASCII hex in catalog ID order, low bit first in each nibble.
Only reviewed explicit numeric mechanics; no implicit narrative or player decisions.
"""
import copy,json,re,zlib
from pathlib import Path
from .game_save import digest,ident,check_values,exact
from .chat_save import pack,unpack

ROOT=Path(__file__).resolve().parent.parent
MOD=2147483647

def integer(n,lo,hi):return type(n) is int and lo<=n<=hi

def sum8(s):return '%08x'%(zlib.adler32(s.encode('ascii'))&0xffffffff)

class Catalog:
 def __init__(self,spec):
  self.spec=copy.deepcopy(spec); exact(spec,('game','source','sectors','caps','budgets','default_budget','items'));ident(spec['game'])
  if not isinstance(spec['source'],dict):raise ValueError('Source metadata required')
  sectors=spec['sectors'];caps=spec['caps'];budgets=spec['budgets'];items=spec['items']
  if not isinstance(sectors,list) or not 1<=len(sectors)<=9 or not all(isinstance(x,str) and x.strip() for x in sectors) or not isinstance(caps,list) or len(caps)!=len(sectors) or not all(integer(x,1,160) for x in caps):raise ValueError('Invalid sectors/caps')
  if not isinstance(budgets,list) or not budgets or not all(integer(x,1,99999) for x in budgets) or len(set(budgets))!=len(budgets) or spec['default_budget'] not in budgets or type(spec['default_budget']) is not int:raise ValueError('Invalid budgets')
  if not isinstance(items,list) or not 1<=len(items)<=160:raise ValueError('Expected 1–160 options')
  self.items={}
  for e in items:
   exact(e,('id','name','sector','cost','danger','worth','kind','requires','groups','major','review_required'))
   i=e['id']
   if not integer(i,1,9999) or i in self.items or not isinstance(e['name'],str) or not e['name'].strip() or not integer(e['sector'],1,len(sectors)) or not integer(e['cost'],1,99999) or not integer(e['danger'],-100,100) or not integer(e['worth'],-100,100) or e['kind'] not in ('reward','trap','staff','encounter') or type(e['major']) is not bool or type(e['review_required']) is not bool or not isinstance(e['requires'],list) or not isinstance(e['groups'],list):raise ValueError('Invalid catalog entry')
   self.items[i]=copy.deepcopy(e)
  for i,e in self.items.items():
   def refs(a):
    if not isinstance(a,list) or not all(type(x) is int and x in self.items and x!=i for x in a) or len(set(a))!=len(a):raise ValueError('Invalid prerequisite references')
   refs(e['requires'])
   for g in e['groups']:
    exact(g,('ids','min'));refs(g['ids'])
    if not integer(g['min'],1,len(g['ids'])):raise ValueError('Invalid group minimum')
  self.ids=sorted(self.items);self.width=(len(self.ids)+3)//4;self.zero='0'*self.width
  self.hash=digest(self.spec)
 def mask(self,ids):
  bits=set(ids)
  if not bits<=self.items.keys():raise ValueError('Unknown option')
  return ''.join(format(sum(1<<j for j,i in enumerate(self.ids[k:k+4]) if i in bits),'x') for k in range(0,len(self.ids),4))
 def unmask(self,text):
  if not isinstance(text,str) or len(text)!=self.width or not re.fullmatch('[0-9a-f]+',text):raise ValueError('Invalid mask')
  s={i for k,i in enumerate(self.ids) if int(text[k//4],16)&(1<<(k%4))}
  if self.mask(s)!=text:raise ValueError('Noncanonical padding')
  return s
 def eligible(self,e,active):
  return not e['review_required'] and set(e['requires'])<=active and all(len(set(g['ids'])&active)>=g['min'] for g in e['groups'])
 def build_valid(self,s):
  try:
   if type(s['budget']) is not int or s['budget'] not in self.spec['budgets']:return False
   a=self.unmask(s['active']);r=self.unmask(s['reserve'])
   if a&r or any(self.items[i]['review_required'] for i in a|r) or sum(self.items[i]['cost'] for i in a|r)>s['budget']:return False
   for sector,cap in enumerate(self.spec['caps'],1):
    q=[self.items[i] for i in a if self.items[i]['sector']==sector]
    if len(q)>cap or sum(x['major'] for x in q)>1:return False
   reached=set()
   while True:
    new={i for i in a-reached if self.eligible(self.items[i],reached)}
    if not new:return reached==a
    reached|=new
  except (ValueError,TypeError,KeyError):return False
 def review(self):
  """Conservative prerequisite closure, not a proof of jointly feasible builds."""
  reached=set()
  while True:
   new={i for i in self.ids if i not in reached and self.eligible(self.items[i],reached)}
   if not new:break
   reached|=new
  direct_capacity=[];direct_major=[];direct_budget=[]
  for i,e in self.items.items():
   required={i,*e['requires']}
   if sum(self.items[j]['cost'] for j in required)>max(self.spec['budgets']):direct_budget.append(i)
   for sector,cap in enumerate(self.spec['caps'],1):
    rows=[self.items[j] for j in required if self.items[j]['sector']==sector]
    if len(rows)>cap:direct_capacity.append(i);break
   for sector in range(1,len(self.spec['caps'])+1):
    if sum(self.items[j]['major'] for j in required if self.items[j]['sector']==sector)>1:direct_major.append(i);break
  return {'catalog_hash':self.hash,'potentially_reachable_ids':sorted(reached),'unreachable_ids':sorted(set(self.ids)-reached),'review_required_ids':sorted(i for i in self.ids if self.items[i]['review_required']),'direct_capacity_conflict_ids':sorted(direct_capacity),'direct_major_conflict_ids':sorted(direct_major),'direct_budget_conflict_ids':sorted(direct_budget),'joint_feasibility_verified':False,'native_verified':False}
 def available(self,s):
  """List exact single-action availability; not a batch search or live state read."""
  if not self.valid('maker',s):raise ValueError('Invalid Maker state')
  a=self.unmask(s['active']);r=self.unmask(s['reserve']);seq=s['seq']+1;rows=[]
  for i in self.ids:
   e=self.items[i];ownership='active' if i in a else 'reserve' if i in r else 'unowned'
   ops={'active':('store',),'reserve':('activate',),'unowned':('buy','reserve')}[ownership]
   allowed=[op for op in ops if self.step('maker',s,f'/dc {seq} {op} {i}')!=s]
   rows.append({'id':i,'name':e['name'],'sector':e['sector'],'cost':e['cost'],'ownership':ownership,'allowed':allowed,'review_required':e['review_required']})
  return {'next_seq':seq,'totals':self.totals(s),'options':rows,'native_verified':False}
 def quote(self,s,message):
  """Dry run a numbered Maker transaction. Never authorize or mutate a live chat."""
  if not self.valid('maker',s):raise ValueError('Invalid Maker state')
  if not isinstance(message,str) or not message.startswith('/dc '):raise ValueError('Expected numbered Maker command')
  t=self.step('maker',s,message)
  return {'accepted':t!=s,'before':self.totals(s),'after':self.totals(t),'state':copy.deepcopy(t),'native_verified':False}
 def _batch(self,s,message):
  # Only distinct IDs; operation preconditions refer to the original state.
  # Dependency, budget and capacity checks use the final proposed state.
  m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) batch ([a-z0-9:,]+)',message) if len(message)<=640 else None
  if not m or int(m[1])!=s['seq']+1:return s
  parts=m[2].split(',')
  if not 1<=len(parts)<=32:return s
  a=self.unmask(s['active']);r=self.unmask(s['reserve']);seen=set()
  for part in parts:
   op=re.fullmatch(r'(buy|reserve|store|activate):([1-9][0-9]{0,3})',part)
   if not op:return s
   verb,i=op[1],int(op[2])
   if i in seen or i not in self.items:return s
   seen.add(i)
   if verb=='buy' and i not in a|r:a.add(i)
   elif verb=='reserve' and i not in a|r:r.add(i)
   elif verb=='store' and i in a:a.remove(i);r.add(i)
   elif verb=='activate' and i in r:r.remove(i);a.add(i)
   else:return s
  t=dict(s,seq=int(m[1]),active=self.mask(a),reserve=self.mask(r))
  return t if self.valid('maker',t) else s
 def totals(self,s):
  if not self.build_valid(s):raise ValueError('Invalid build')
  a=self.unmask(s['active']);r=self.unmask(s['reserve']);spent=sum(self.items[i]['cost'] for i in a|r)
  return {'spent':spent,'remaining':s['budget']-spent,'danger':sum(self.items[i]['danger'] for i in a),'worth':sum(self.items[i]['worth'] for i in a),'active_count':len(a),'reserve_count':len(r),'sector_counts':[sum(self.items[i]['sector']==n for i in a) for n in range(1,len(self.spec['sectors'])+1)]}
 def initial(self,role):
  s={'budget':self.spec['default_budget'],'active':self.zero,'reserve':self.zero,'seq':0}
  if role=='maker':return s
  if role!='breaker':raise ValueError('Unknown role')
  return dict(s,loaded=False,visited=self.zero,integrity=5,supplies=6,alertness=5,loot=0,ring=1,event=0,rng=1)
 def profile(self,role):
  base={'budget':(1,99999),'seq':(0,999999),'integrity':(0,5),'supplies':(0,6),'alertness':(0,5),'loot':(0,99999),'ring':(1,len(self.spec['sectors'])+1),'event':(0,9999),'rng':(1,MOD-1)}
  fields={k:({'type':'boolean'} if isinstance(v,bool) else {'type':'text','max_bytes':self.width} if isinstance(v,str) else {'type':'integer','min':base[k][0],'max':base[k][1]}) for k,v in self.initial(role).items()}
  return {'game':self.spec['game'],'ruleset':role+'_v1_'+self.hash[:36],'domains':{role:fields}}
 def valid(self,role,s):
  try:
   check_values(self.profile(role)['domains'][role],s)
   if not self.build_valid(s):return False
   if role=='maker':return True
   a=self.unmask(s['active']);v=self.unmask(s['visited'])
   if not s['loaded']:return s==self.initial(role)
   if not v<=a or any(self.items[i]['sector']>s['ring'] for i in v):return False
   if any(self.items[i]['sector']<s['ring'] for i in a-v):return False
   return not s['event'] or (s['integrity']>0 and s['event'] in a-v and self.items[s['event']]['sector']==s['ring'])
  except (ValueError,TypeError,KeyError):return False
 def blueprint(self,s):
  if not self.build_valid(s):raise ValueError('Invalid build')
  b='|'.join(('DBP1',self.hash,str(s['budget']),s['active'],s['reserve']))
  return '/blueprint '+b+'|'+sum8(b)
 def decode_blueprint(self,b):
  if not isinstance(b,str) or not b.startswith('/blueprint '):raise ValueError('Expected blueprint')
  p=b[11:].split('|')
  if len(p)!=6 or p[0]!='DBP1' or p[1]!=self.hash or not re.fullmatch('[1-9][0-9]{0,4}',p[2]) or not re.fullmatch('[0-9a-f]{8}',p[-1]) or sum8('|'.join(p[:-1]))!=p[-1]:raise ValueError('Invalid blueprint')
  s={'budget':int(p[2]),'active':p[3],'reserve':p[4]}
  if not self.build_valid(s):raise ValueError('Invalid blueprint build')
  return s
 def save(self,role,s,checkpoint):
  if not self.valid(role,s):raise ValueError('Invalid state')
  if not re.fullmatch('[a-z][a-z0-9_]{0,11}',checkpoint):raise ValueError('Invalid checkpoint')
  text=pack(self.profile(role),{role:s},checkpoint)
  if any(len(line)>200 for line in text.split('\n')):raise ValueError('Save row overflow')
  return text
 def load(self,role,text):
  data=unpack(self.profile(role),text);s=data['state'][role]
  if not self.valid(role,s) or self.save(role,s,data['checkpoint'])!=text:raise ValueError('Invalid save state')
  return s
 def step(self,role,s,message):
  if not self.valid(role,s) or not isinstance(message,str):return s
  if message.startswith('/load\n'):
   try:return self.load(role,message)
   except ValueError:return s
  if role=='breaker' and not s['loaded']:
   try:return dict(s,**self.decode_blueprint(message),loaded=True)
   except ValueError:return s
  if role=='maker' and ' batch ' in message:return self._batch(s,message)
  m=re.fullmatch(r'/dc ([1-9][0-9]{0,5}) ([a-z]+)(?: ([1-9][0-9]{0,4}))?',message)
  if not m or int(m[1])!=s['seq']+1:return s
  op=m[2];i=int(m[3]) if m[3] else None;t=dict(s,seq=int(m[1]));a=self.unmask(s['active']);r=self.unmask(s['reserve'])
  if role=='maker':
   if op=='budget' and not(a or r) and s['seq']==0 and i in self.spec['budgets']:t['budget']=i
   elif i not in self.items:return s
   elif op=='buy' and i not in a|r:a.add(i)
   elif op=='reserve' and i not in a|r:r.add(i)
   elif op=='store' and i in a:a.remove(i);r.add(i)
   elif op=='activate' and i in r:r.remove(i);a.add(i)
   else:return s
   t.update(active=self.mask(a),reserve=self.mask(r))
  else:
   if i is not None or s['integrity']==0:return s
   v=self.unmask(s['visited']);available=sorted(i for i in a-v if self.items[i]['sector']==s['ring'])
   if op=='explore' and not s['event'] and available:
    t['rng']=s['rng']*48271%MOD;t['event']=available[t['rng']%len(available)]
   elif op=='next' and not s['event'] and not available and s['ring']<=len(self.spec['sectors']):t['ring']+=1
   elif op in ('resolve','avoid') and s['event']:
    e=self.items[s['event']];v.add(s['event']);t['visited']=self.mask(v);t['event']=0
    if op=='resolve':
     t['integrity']=max(0,s['integrity']-max(0,e['danger']));t['loot']=min(99999,s['loot']+max(0,e['worth'])) if t['integrity'] else s['loot']
    else:t['alertness']=max(0,s['alertness']-1)
   elif op=='heal' and not s['event'] and s['supplies']>0 and s['integrity']<5:t['supplies']-=1;t['integrity']+=1
   else:return s
  return t if self.valid(role,t) else s
