"""Bounded multi-entity owner: roster, assignments, unique equipment and budget.
All costs and capacities are catalog-owned. Confirmed OOC events only.
"""
import copy
import re
from collections import Counter
from .game_save import exact, ident, textcheck, digest, check_values
from .chat_save import pack, unpack

EXPORTS=('save_a','save_b','save_c')
MAX_SEQ=999999


def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def read_rows(text, width, digits=3):
    if not isinstance(text,str) or len(text)>200:return None
    rows={}
    if not text:return rows
    previous=0
    for row in text.split(','):
        if not re.fullmatch(r'(?:0|[1-9][0-9]{0,2})(?::(?:0|[1-9][0-9]{0,'+str(digits-1)+'})){'+str(width-1)+'}',row):return None
        i,*v=map(int,row.split(':'))
        if not previous<i<=99:return None
        previous=i;rows[i]=v
    return rows


def write_rows(rows):
    return ','.join(':'.join(map(str,[i,*rows[i]])) for i in sorted(rows))


class Roster:
    def __init__(self,spec):
        keys=('domain','budget','members','stations','equipment')
        enabled=isinstance(spec,dict) and 'progression' in spec
        advanced=isinstance(spec,dict) and 'advancement' in spec
        self.teamed=isinstance(spec,dict) and 'teams' in spec
        if advanced and not enabled:raise ValueError('Advancement requires progression')
        exact(spec,(*keys,*(['progression'] if enabled else []),*(['advancement'] if advanced else []),*(['teams'] if self.teamed else [])))
        self.progression=None
        if enabled:
            levels=spec['progression']
            if (not isinstance(levels,list) or not 2<=len(levels)<=100 or
                any(not integer(x,0,999) for x in levels) or levels[0]!=0 or
                any(a>=b for a,b in zip(levels,levels[1:]))):raise ValueError('Invalid progression thresholds')
            self.progression=tuple(levels)
        self.domain=ident(spec['domain'])
        if len(self.domain)>16 or not integer(spec['budget'],0,999999):raise ValueError('Invalid domain length or budget')
        self.budget=spec['budget']; self.spec=copy.deepcopy(spec)
        for key,fields,limit in [('members',{'cost':(0,999999),'max_hp':(1,999)},12),('stations',{'capacity':(1,12)},16),('equipment',{'cost':(0,999999),'durability':(1,999),'repair_cost':(0,999999)},16)]:
            entries=self.spec[key];out={}
            if not isinstance(entries,list) or not 1<=len(entries)<=limit:raise ValueError('Invalid '+key+' count')
            for e in entries:
                exact(e,('id','name',*fields));i=e['id']
                if not integer(i,1,99) or i in out or not textcheck(e['name'],100).strip() or any(ord(c)<32 or ord(c)==127 for c in e['name']):raise ValueError('Invalid '+key+' identity')
                if any(not integer(e[k],*bounds) for k,bounds in fields.items()):raise ValueError('Invalid '+key+' numeric field')
                out[i]=e
            setattr(self,key,out)
        self.advanced=advanced;self.evolutions={i:{} for i in self.members};self.skills={i:{} for i in self.members}
        if advanced:
            a=self.spec['advancement'];exact(a,('evolutions','skills'))
            for kind,extra,target,limit in [('evolutions','parent',self.evolutions,9),('skills','stage',self.skills,9)]:
                entries=a[kind]
                if not isinstance(entries,list) or len(entries)>len(self.members)*limit:raise ValueError('Invalid '+kind+' count')
                for e in entries:
                    exact(e,('member','id',extra,'level','name'))
                    i,j=e['member'],e['id']
                    if not integer(i,1,99) or i not in target or not integer(j,1,limit) or j in target[i] or not integer(e['level'],1,len(self.progression)) or not integer(e[extra],0,9) or not textcheck(e['name'],100).strip() or any(ord(c)<32 or ord(c)==127 for c in e['name']):raise ValueError('Invalid '+kind+' entry')
                    target[i][j]=e
            for i,stages in self.evolutions.items():
                for j,e in stages.items():
                    parent=e['parent']
                    if parent and (parent>=j or parent not in stages or stages[parent]['level']>e['level']):raise ValueError('Invalid evolution parent or level')
                for e in self.skills[i].values():
                    if e['stage'] and (e['stage'] not in stages or e['level']<stages[e['stage']]['level']):raise ValueError('Invalid skill stage or level')
        self.teams={};self.slots={}
        if self.teamed:
            teams=self.spec['teams']
            if not isinstance(teams,list) or not 1<=len(teams)<=12:raise ValueError('Invalid team count')
            def named(e):return textcheck(e['name'],100).strip() and not any(ord(c)<32 or ord(c)==127 for c in e['name'])
            for e in teams:
                exact(e,('id','name','slots'));i=e['id']
                if not integer(i,1,99) or i in self.teams or not named(e) or not isinstance(e['slots'],list) or not 1<=len(e['slots'])<=12:raise ValueError('Invalid team')
                self.teams[i]=e
                for slot in e['slots']:
                    exact(slot,('id','name'));j=slot['id']
                    if not integer(j,1,99) or j in self.slots or not named(slot):raise ValueError('Invalid or duplicate team slot')
                    self.slots[j]=(i,slot['name'])
        self.hash=digest(self.spec)

    def people_rows(self,s):
        if not self.teamed:return read_rows(s,4)
        if not isinstance(s,str) or len(s)>132 or len(s)%11 or not re.fullmatch(r'[0-9]*',s):return None
        rows={};previous=0
        for offset in range(0,len(s),11):
            i,h,station,gear,slot=map(int,(s[offset:offset+2],s[offset+2:offset+5],s[offset+5:offset+7],s[offset+7:offset+9],s[offset+9:offset+11]))
            if i<=previous:return None
            previous=i;rows[i]=[h,station,gear,slot]
        return rows

    def write_people(self,rows):
        if not self.teamed:return write_rows(rows)
        return ''.join(f'{i:02d}{h:03d}{station:02d}{gear:02d}{slot:02d}' for i,(h,station,gear,slot) in sorted(rows.items()))

    def level(self,xp):return sum(v<=xp for v in self.progression)

    def decode_xp(self,value):return divmod(value,10) if self.advanced else (value,0)

    def encode_xp(self,xp,stage):return xp*10+stage if self.advanced else xp

    def xp_rows(self,s):return read_rows(s['xp'],2,4 if self.advanced else 3)

    def valid_progress(self,i,value):
        xp,stage=self.decode_xp(value)
        return xp<=self.progression[-1] and (not stage or (i in self.evolutions and stage in self.evolutions[i] and self.level(xp)>=self.evolutions[i][stage]['level']))

    def ancestry(self,i,stage):
        path={0}
        while stage:
            path.add(stage);stage=self.evolutions[i][stage]['parent']
        return path

    def profile(self):
        p={'game':self.domain,'ruleset':'r_'+self.hash[:44 if self.advanced else 46],'domains':{self.domain:{'seq':{'type':'integer','min':0,'max':MAX_SEQ},'funds':{'type':'integer','min':0,'max':self.budget},'maintenance':{'type':'integer','min':0,'max':self.budget},'people':{'type':'text','max_bytes':132 if self.teamed else 200},'gear':{'type':'text','max_bytes':200}}}}

        if self.progression:p['domains'][self.domain]['xp']={'type':'text','max_bytes':95 if self.advanced else 83}
        return p

    def initial(self):
        s={'seq':0,'funds':self.budget,'maintenance':0,'people':'','gear':''}
        if self.progression:s['xp']=''
        return s

    def valid(self,s):
        if not isinstance(s,dict):return False
        try:check_values(self.profile()['domains'][self.domain],{k:s.get(k) for k in self.initial()})
        except ValueError:return False
        p,g=self.people_rows(s['people']),read_rows(s['gear'],2)
        if p is None or g is None:return False
        if self.progression:
            x=self.xp_rows(s)
            if x is None or set(x)!=set(p) or any(not self.valid_progress(i,v[0]) for i,v in x.items()):return False
        used=set();occupied=set();counts=Counter();spent=s['maintenance']
        for i,(dur,) in g.items():
            if i not in self.equipment or dur>self.equipment[i]['durability']:return False
            spent+=self.equipment[i]['cost']
        for i,v in p.items():
            hp,station,gear=v[:3]
            if self.teamed and v[3]:
                slot=v[3]
                if hp==0 or slot not in self.slots or slot in occupied:return False
                occupied.add(slot)
            if i not in self.members or hp>self.members[i]['max_hp']:return False
            spent+=self.members[i]['cost']
            if station:
                if hp==0 or station not in self.stations:return False
                counts[station]+=1
                if counts[station]>self.stations[station]['capacity']:return False
            if gear:
                if gear not in g or gear in used:return False
                used.add(gear)
        return s['funds']==self.budget-spent

    def step(self,s,message):
        if not self.valid(s) or not isinstance(message,str) or len(message)>240:return {}
        batch=re.fullmatch(r'/ro '+self.domain+r' ([1-9][0-9]{0,5}) batch ([a-z0-9:,]+)',message)
        if batch:
            seq=int(batch[1]);parts=batch[2].split(',')
            if seq!=s['seq']+1 or not 1<=len(parts)<=8:return {}
            t={k:s[k] for k in self.initial()}
            for part in parts:
                if not re.fullmatch(r'[a-z]+:[1-9][0-9]?:(?:0|[1-9][0-9]{0,2})',part):return {}
                # Reuse the single-event validator against a private working copy.
                # Every operation uses the same external sequence; commit it only once.
                t['seq']=s['seq']
                u=self.step(t,f'/ro {self.domain} {seq} '+part.replace(':',' '))
                if not u:return {}
                t.update(u)
            return {k:v for k,v in t.items() if s[k]!=v} if self.valid(t) else {}
        if len(message)>100:return {}
        m=re.fullmatch(r'/ro '+self.domain+r' ([1-9][0-9]{0,5}) ([a-z]+) ([1-9][0-9]?) (0|[1-9][0-9]{0,2})',message)
        if not m:return {}
        seq,op,i,a=int(m[1]),m[2],int(m[3]),int(m[4])
        if seq!=s['seq']+1:return {}
        p,g=self.people_rows(s['people']),read_rows(s['gear'],2);t={k:s[k] for k in self.initial()}
        x=self.xp_rows(s) if self.progression else None
        if op=='hire' and a==0 and i in self.members and i not in p:
            e=self.members[i];p[i]=[e['max_hp'],0,0]+([0] if self.teamed else []);t['funds']-=e['cost']
            if x is not None:x[i]=[0]
        elif op=='buy' and a==0 and i in self.equipment and i not in g:
            e=self.equipment[i];g[i]=[e['durability']];t['funds']-=e['cost']
        elif op=='repair' and a==0 and i in g and g[i][0]<self.equipment[i]['durability']:
            e=self.equipment[i];g[i]=[e['durability']];t['funds']-=e['repair_cost'];t['maintenance']+=e['repair_cost']
        elif op=='wear' and a>0 and i in g and g[i][0]>0:g[i][0]=max(0,g[i][0]-a)
        elif i in p:
            hp,station,gear=p[i][:3]
            if op=='xp' and x is not None and a>0:
                xp,stage=self.decode_xp(x[i][0])
                if xp>=self.progression[-1]:return {}
                x[i][0]=self.encode_xp(min(self.progression[-1],xp+a),stage)
            elif op=='evolve' and self.advanced and a in self.evolutions[i]:
                xp,stage=self.decode_xp(x[i][0]);e=self.evolutions[i][a]
                if e['parent']!=stage or self.level(xp)<e['level']:return {}
                x[i][0]=self.encode_xp(xp,a)
            elif op=='team' and self.teamed and p[i][3]!=a and (a==0 or hp>0 and a in self.slots):p[i][3]=a
            elif op=='assign' and station!=a and (a==0 or hp>0 and a in self.stations):p[i][1]=a
            elif op=='equip' and gear!=a and (a==0 or hp>0 and a in g and g[a][0]>0):p[i][2]=a
            elif op=='damage' and a>0 and hp>0:
                p[i][0]=max(0,hp-a)
                if p[i][0]==0:
                    p[i][1]=0
                    if self.teamed:p[i][3]=0
            elif op=='heal' and a>0 and hp<self.members[i]['max_hp']:p[i][0]=min(self.members[i]['max_hp'],hp+a)
            else:return {}
        else:return {}
        t.update(seq=seq,people=self.write_people(p),gear=write_rows(g))
        if x is not None:t['xp']=write_rows(x)
        return {k:v for k,v in t.items() if s[k]!=v} if self.valid(t) else {}

    def save(self,s,checkpoint):
        if not self.valid(s):raise ValueError('Invalid roster state')
        return pack(self.profile(),{self.domain:{k:s[k] for k in self.initial()}},checkpoint)

    def load(self,message):
        try:s=unpack(self.profile(),message)['state'][self.domain]
        except (ValueError,TypeError,AttributeError,KeyError):return None
        return s if self.valid(s) else None

    def turn(self,s,message):
        if not isinstance(s,dict) or not isinstance(message,str):return {}
        updates={}
        if len(message)<=600:
            if message.startswith('/load\n'):
                updates=self.load(message) or {}
            elif re.fullmatch(r'/save [a-z][a-z0-9_]{0,47}',message) and self.valid(s):
                saved=self.save(s,message[6:]);updates={k:saved[i*200:(i+1)*200] for i,k in enumerate(EXPORTS)}
            else:updates=self.step(s,message)
        for k in EXPORTS:
            if k not in updates and isinstance(s.get(k),str) and s[k]:updates[k]=''
        return updates

    def status(self,s):
        if not self.valid(s):raise ValueError('Invalid roster state')
        p,g=self.people_rows(s['people']),read_rows(s['gear'],2)
        out={'funds':s['funds'],'maintenance':s['maintenance'],'seq':s['seq'],'people':[{'id':i,'name':self.members[i]['name'],'hp':hp,'max_hp':self.members[i]['max_hp'],'station':station,'gear':gear} for i,v in p.items() for hp,station,gear in [v[:3]]],'equipment':[{'id':i,'name':self.equipment[i]['name'],'durability':d,'max_durability':self.equipment[i]['durability']} for i,(d,) in g.items()]}

        if self.teamed:
            occupants={v[3]:i for i,v in p.items() if v[3]}
            for person in out['people']:
                slot=p[person['id']][3];person.update(slot=slot,team=self.slots[slot][0] if slot else 0)
            out['teams']=[{'id':i,'name':e['name'],'slots':[dict(slot,member=occupants.get(slot['id'])) for slot in e['slots']]} for i,e in sorted(self.teams.items())]
        if self.progression:
            x=self.xp_rows(s)
            for person in out['people']:
                i=person['id'];xp,stage=self.decode_xp(x[i][0]);level=self.level(xp);person.update(xp=xp,level=level)
                if self.advanced:
                    path=self.ancestry(i,stage)
                    person.update(stage=stage,stage_name=self.evolutions[i][stage]['name'] if stage else None,skills=[{'id':j,'name':e['name']} for j,e in sorted(self.skills[i].items()) if e['stage'] in path and level>=e['level']],available_evolutions=[{'id':j,'name':e['name']} for j,e in sorted(self.evolutions[i].items()) if e['parent']==stage and level>=e['level']])
        return out
