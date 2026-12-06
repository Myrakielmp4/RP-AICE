"""Optional fictional, discrete world simulation on the confirmed-event journal."""
from copy import deepcopy
from advanced_state import fields, integer, ident, seq, mapping, req, allowed, check, _simulate, LIMIT
from dynamic_state import Dynamics

OPS={'buy','react','civic'}
MAX_TICKS=512

def vector(v,lo,hi):
    if type(v) is not list or len(v)!=3: raise ValueError('Expected 3D vector')
    return [integer(n,lo,hi) for n in v]

def price(rule,stock):
    return max(rule['minimum'],min(rule['maximum'],rule['base_price']+(rule['target']-stock)*rule['sensitivity']))

class Systems(Dynamics):
    def __init__(self,p):
        super().__init__(p); self.sys=p['systems']
    def validate(self,p):
        q=deepcopy(p); del q['systems']
        for a in q['actions'].values():
            seq(a['steps'],32)
            a['steps']=[s for s in a['steps'] if not isinstance(s,dict) or s.get('op') not in OPS]
        super().validate(q)
        z=self.sys; fields(z,'climate bodies bounds needs markets reactions civic npcs'); res=p['initial']['resources']; owners=self.d['owners']; player=p['scope']['actor']; places=set(p['places'])
        for k,cycle in mapping(z['climate'],32).items():
            if k not in places or not seq(cycle,128): raise ValueError('Invalid climate cycle')
            for x in cycle: integer(x,-1000,1000)
        for k,b in mapping(z['bounds'],32).items():
            if k not in places: raise ValueError('Unknown physics place')
            fields(b,'size blocked gravity'); size=vector(b['size'],1,64); vector(b['gravity'],-4,4)
            points=[]
            for x in seq(b['blocked'],512):
                point=vector(x,0,63)
                if any(point[i]>=size[i] for i in range(3)): raise ValueError('Obstacle out of bounds')
                points.append(tuple(point))
            if len(set(points))!=len(points): raise ValueError('Duplicate obstacle')
        occupied=set()
        for k,b in mapping(z['bodies'],32).items():
            fields(b,'place position velocity acceleration'); ident(b['place']); g=z['bounds'].get(b['place'])
            if not g: raise ValueError('Missing body bounds')
            pos=vector(b['position'],0,63); vector(b['velocity'],-8,8);vector(b['acceleration'],-4,4)
            pair=(b['place'],tuple(pos))
            if any(pos[i]>=g['size'][i] for i in range(3)) or pos in g['blocked'] or pair in occupied: raise ValueError('Initial collision')
            occupied.add(pair)
        used=set()
        for k,n in mapping(z['needs'],32).items():
            fields(n,'place resource minimum_temp maximum_temp normal_delta stress_delta'); ident(n['place']); r=ident(n['resource'])
            if n['place'] not in z['climate'] or r not in res or owners.get(r)!=k or r in used: raise ValueError('Invalid need owner or climate')
            used.add(r); integer(n['minimum_temp'],-1000,1000); integer(n['maximum_temp'],n['minimum_temp'],1000)
            for key in ('normal_delta','stress_delta'): integer(n[key],-LIMIT,LIMIT)
        for m in mapping(z['markets'],32).values():
            fields(m,'stock base_price target sensitivity minimum maximum'); r=ident(m['stock'])
            if r not in owners or owners[r]==player: raise ValueError('Unknown seller stock')
            integer(m['minimum'],1);integer(m['maximum'],m['minimum']);integer(m['base_price'],m['minimum'],m['maximum']);integer(m['target'],0,res[r]['capacity']);integer(m['sensitivity'],0,1000)
        for reaction in mapping(z['reactions'],32).values():
            fields(reaction,'inputs outputs'); a=mapping(reaction['inputs']); b=mapping(reaction['outputs'])
            if not a or not b or set(a)&set(b): raise ValueError('Invalid reaction')
            for group in (a,b):
                for r,n in group.items():
                    if r not in res or res[r]['unit']!='fictional_mass': raise ValueError('Reaction needs fictional_mass')
                    integer(n,1)
            if sum(a.values())!=sum(b.values()): raise ValueError('Unbalanced abstract reaction')
        for c in mapping(z['civic'],32).values():
            fields(c,'resource minimum requires');r=ident(c['resource']);req(c['requires'])
            if r not in res: raise ValueError('Unknown civic resource')
            integer(c['minimum'],0,res[r]['capacity'])
        for k,rules in mapping(z['npcs'],32).items():
            if k==player: raise ValueError('Player cannot be autonomous')
            for rule in seq(rules,16):
                fields(rule,'resource minimum delta'); r=ident(rule['resource'])
                if r not in res or owners.get(r)!=k: raise ValueError('NPC cannot change another owner')
                integer(rule['minimum'],0,res[r]['capacity']);integer(rule['delta'],-LIMIT,LIMIT)
        for a in p['actions'].values():
            for s in a['steps']:
                op=s['op']
                if op=='buy':
                    fields(s,'op market buyer_goods buyer_money seller_money quantity');market=z['markets'].get(ident(s['market'])); integer(s['quantity'],1)
                    if market is None: raise ValueError('Unknown market')
                    stock=market['stock']; g,m,b=[ident(s[k]) for k in ('buyer_goods','buyer_money','seller_money')]
                    if len({stock,g,m,b})!=4 or not {stock,g,m,b}<=owners.keys() or owners[g]!=player or owners[m]!=player or owners[b]!=owners[stock] or res[g]['unit']!=res[stock]['unit'] or res[m]['unit']!=res[b]['unit']: raise ValueError('Invalid trade custody or units')
                elif op in ('react','civic'):
                    fields(s,'op id'); group=z['reactions'] if op=='react' else z['civic']
                    if ident(s['id']) not in group: raise ValueError('Unknown system rule')
    def initialize(self,s):
        s.update(bodies=deepcopy(self.sys['bodies']),collisions=[],npc_log=[],system_ticks=0,temperature={},prices={})
        super().initialize(s)
    def finish(self,s):
        super().finish(s)
        s['temperature']={k:v[s['minute']%len(v)] for k,v in self.sys['climate'].items()}
        s['prices']={k:price(v,s['resources'][v['stock']]['value']) for k,v in self.sys['markets'].items()}
    def advance(self,s,minutes):
        if not any(self.sys[k] for k in ('bodies','needs','npcs')):
            super().advance(s,minutes); self.finish(s); return
        check(s['system_ticks']+minutes<=MAX_TICKS,'system_tick_limit')
        for _ in range(minutes):
            super().advance(s,1);s['system_ticks']+=1
            self.finish(s)
            self.motion(s)
            for k,n in sorted(self.sys['needs'].items()):
                temp=s['temperature'][n['place']];r=s['resources'][n['resource']]
                delta=n['normal_delta'] if n['minimum_temp']<=temp<=n['maximum_temp'] else n['stress_delta']
                r['value']=min(r['capacity'],max(0,r['value']+delta))
            for k,rules in sorted(self.sys['npcs'].items()):
                for i,rule in enumerate(rules):
                    r=s['resources'][rule['resource']]; new=r['value']+rule['delta']
                    if r['value']>=rule['minimum'] and 0<=new<=r['capacity']:
                        r['value']=new;s['npc_log'].append(dict(actor=k,rule=i,minute=s['minute']));break
            self.finish(s)
    def motion(self,s):
        for k,b in sorted(s['bodies'].items()):
            g=self.sys['bounds'][b['place']]; occupied={tuple(v['position']) for j,v in s['bodies'].items() if j!=k and v['place']==b['place']};occupied.update(map(tuple,g['blocked']))
            for axis in range(3):
                speed=max(-8,min(8,b['velocity'][axis]+b['acceleration'][axis]+g['gravity'][axis]));b['velocity'][axis]=speed
                for _ in range(abs(speed)):
                    nxt=b['position'].copy();nxt[axis]+=1 if speed>0 else -1
                    if not 0<=nxt[axis]<g['size'][axis] or tuple(nxt) in occupied:
                        b['velocity'][axis]=0;s['collisions'].append(dict(actor=k,axis=axis,minute=s['minute'],attempt=nxt));break
                    b['position']=nxt
    def step(self,p,s,st):
        op=st['op']
        if op=='buy':
            rule=self.sys['markets'][st['market']]; stock=rule['stock']; n=st['quantity']; amount=n*price(rule,s['resources'][stock]['value']);res=s['resources']; changes={stock:-n,st['buyer_goods']:n,st['buyer_money']:-amount,st['seller_money']:amount}
            check(all(0<=res[k]['value']+v<=res[k]['capacity'] for k,v in changes.items()),'trade_bounds')
            for k,v in changes.items():res[k]['value']+=v
        elif op=='react':
            r=self.sys['reactions'][st['id']];super().step(p,s,dict(op='produce',**r))
        elif op=='civic':
            r=self.sys['civic'][st['id']];check(s['resources'][r['resource']]['value']>=r['minimum'] and allowed(r['requires'],set(s['flags'])),'civic_prerequisite')
        else: super().step(p,s,st)

def simulate(p):
    if type(p) is not dict or 'systems' not in p: raise ValueError('Missing systems')
    return _simulate(p,Systems(p))

def restore(p,checkpoint):
    fields(checkpoint,'prefix baseline_sha256 journal_sha256 snapshot_sha256'); Systems(p).validate(p)
    i=integer(checkpoint['prefix'],0,len(p['events'])); r=simulate(dict(p,events=p['events'][:i]))
    if r['checkpoints'][-1]!=checkpoint: raise ValueError('Checkpoint mismatch')
    return r['snapshot']
