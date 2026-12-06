"""Optional confirmed-event dynamics. Pure authoring-side model; no native writes."""
from copy import deepcopy
from advanced_state import (_validate, _simulate, fields, integer, ident, seq, ids,
                            mapping, req, allowed, advance, deadline, check, LIMIT)

EXTRA = {'move','transfer','resolve','produce','require_stat'}

def _position(v,g):
    if type(v) is not list or len(v)!=2: raise ValueError('Invalid position')
    integer(v[0],0,g['width']-1); integer(v[1],0,g['height']-1)
    return tuple(v)

class Dynamics:
    def __init__(self,p): self.d=p['dynamics']
    def validate(self,p):
        d=self.d; fields(d,'recurring modifiers grids positions owners objectives failed views')
        base=deepcopy(p); del base['dynamics']
        for a in base['actions'].values():
            seq(a['steps'],32)
            a['steps']=[s for s in a['steps'] if not isinstance(s,dict) or s.get('op') not in EXTRA]
        _validate(base)
        initial=p['initial']; resources=initial['resources']; now=initial['minute']; quests=p['quests']; effects=p['effects']
        for r in mapping(d['recurring'],32).values():
            fields(r,'first interval last resource delta policy'+(' when' if 'when' in r else '')); integer(r['first'],now+1); integer(r['last'],r['first']); integer(r['interval'],1); integer(r['delta'],-LIMIT,LIMIT)
            if ident(r['resource']) not in resources or r['policy'] not in ('clamp','block'): raise ValueError('Invalid recurrence')
            if 'when' in r:
                w=r['when']; fields(w,'resource minimum'); integer(w['minimum']);
                if ident(w['resource']) not in resources: raise ValueError('Unknown recurrence condition')
        for k,m in mapping(d['modifiers']).items():
            if k not in effects: raise ValueError('Unknown modifier effect')
            for k,v in mapping(m).items():
                if k not in resources: raise ValueError('Unknown modifier resource')
                integer(v,-LIMIT,LIMIT)
        if set(mapping(d['positions']))!=set(mapping(d['grids'])): raise ValueError('Missing grid positions')
        for k,g in d['grids'].items():
            if k not in p['places']: raise ValueError('Unknown grid place')
            fields(g,'width height blocked terrain'); integer(g['width'],1,64); integer(g['height'],1,64)
            blocked=[_position(v,g) for v in seq(g['blocked'],512)]
            if len(set(blocked))!=len(blocked) or _position(d['positions'][k],g) in blocked: raise ValueError('Invalid grid blocks')
            seen=set()
            for t in seq(g['terrain'],512):
                fields(t,'x y minutes'); xy=_position([t['x'],t['y']],g); integer(t['minutes'],1,1000)
                if xy in seen or xy in blocked: raise ValueError('Invalid terrain')
                seen.add(xy)
        for k,v in mapping(d['owners']).items():
            if k not in resources: raise ValueError('Unknown owned resource')
            ident(v)
        failed=ids(d['failed']); objectives=mapping(d['objectives']); done=set(initial['quests'])
        if not failed<=objectives.keys() or failed&done: raise ValueError('Invalid failed objectives')
        for k,o in objectives.items():
            if k not in quests: raise ValueError('Unknown objective')
            fields(o,'success failure'); req(o['success']); req(o['failure'])
            # Failure must be positively gated, never an empty default.
            if not (o['failure']['all'] or o['failure']['any']): raise ValueError('Unconditional failure')
        for view in mapping(d['views']).values():
            fields(view,'resources flags quests effects location')
            for key,known in [('resources',resources),('quests',quests),('effects',effects)]:
                if not ids(view[key])<=known.keys(): raise ValueError('Unknown projection key')
            ids(view['flags'])
            if type(view['location']) is not bool: raise ValueError('Invalid location visibility')
        for a in p['actions'].values():
            for st in a['steps']:
                op=st['op']
                if op=='quest' and st['id'] in objectives: raise ValueError('Objective must use resolve')
                if op=='move':
                    fields(st,'op dx dy'); integer(st['dx'],-1,1); integer(st['dy'],-1,1)
                    if abs(st['dx'])+abs(st['dy'])!=1: raise ValueError('Only orthogonal unit move')
                elif op=='transfer':
                    fields(st,'op source target amount'); x=ident(st['source']); y=ident(st['target']); integer(st['amount'],1)
                    if x==y or x not in d['owners'] or y not in d['owners'] or resources[x]['unit']!=resources[y]['unit']: raise ValueError('Invalid transfer')
                elif op=='produce':
                    fields(st,'op inputs outputs');
                    if not st['inputs'] or not st['outputs'] or set(st['inputs'])&set(st['outputs']): raise ValueError('Invalid production recipe')
                    for group in (st['inputs'],st['outputs']):
                        for k,n in mapping(group).items():
                            if k not in resources: raise ValueError('Unknown production resource')
                            integer(n,1)
                elif op=='require_stat':
                    fields(st,'op id minimum'); integer(st['minimum']);
                    if ident(st['id']) not in resources: raise ValueError('Unknown stat')
                elif op=='resolve':
                    fields(st,'op id outcome')
                    if ident(st['id']) not in objectives or st['outcome'] not in ('success','failure'): raise ValueError('Invalid outcome')
    def initialize(self,s):
        s.update(next_due={k:v['first'] for k,v in self.d['recurring'].items()},ticks=[],positions=deepcopy(self.d['positions']),failed=sorted(self.d['failed']))
        self.finish(s)
    def finish(self,s):
        # Effective stat is an additive non-spendable projection, not a balance.
        values={k:r['value'] for k,r in s['resources'].items()}
        for e in s['effects']:
            for k,v in self.d['modifiers'].get(e['id'],{}).items(): values[k]+=v
        s['effective']={k:max(0,min(LIMIT,v)) for k,v in values.items()}
    def advance(self,s,minutes):
        end=deadline(s['minute'],minutes)
        while s['next_due']:
            due,k=min((v,k) for k,v in s['next_due'].items())
            if due>end: break
            check(len(s['ticks'])<4096,'tick_limit'); advance(s,due-s['minute']); rule=self.d['recurring'][k]
            r=s['resources'][rule['resource']]; old=r['value']; w=rule.get('when'); active=w is None or s['resources'][w['resource']]['value']>=w['minimum']; new=old+(rule['delta'] if active else 0)
            if rule['policy']=='block': check(0<=new<=r['capacity'],'recurring_resource_bounds')
            r['value']=min(r['capacity'],max(0,new)); s['ticks'].append(dict(id=k,minute=due,resource=rule['resource'],delta=r['value']-old))
            nxt=due+rule['interval']
            if nxt<=rule['last']: s['next_due'][k]=nxt
            else: del s['next_due'][k]
        advance(s,end-s['minute'])
    def step(self,p,s,st):
        op=st['op']
        if op=='move':
            place=s['location']; g=self.d['grids'].get(place); check(g is not None,'grid_missing')
            x,y=s['positions'][place]; x+=st['dx']; y+=st['dy']; check(0<=x<g['width'] and 0<=y<g['height'] and [x,y] not in g['blocked'],'collision')
            minutes=next((t['minutes'] for t in g['terrain'] if t['x']==x and t['y']==y),1)
            self.advance(s,minutes); s['positions'][place]=[x,y]
        elif op=='transfer':
            a=s['resources'][st['source']]; b=s['resources'][st['target']]; n=st['amount']; check(a['value']>=n and b['value']+n<=b['capacity'],'transfer_bounds'); a['value']-=n; b['value']+=n
        elif op=='produce':
            for k,n in st['inputs'].items(): check(s['resources'][k]['value']>=n,'production_bounds')
            for k,n in st['outputs'].items(): check(s['resources'][k]['value']+n<=s['resources'][k]['capacity'],'production_bounds')
            for k,n in st['inputs'].items(): s['resources'][k]['value']-=n
            for k,n in st['outputs'].items(): s['resources'][k]['value']+=n
        elif op=='require_stat':
            self.finish(s); check(s['effective'][st['id']]>=st['minimum'],'stat_prerequisite')
        elif op=='resolve':
            k=st['id']; outcome=st['outcome']; check(k not in s['quests'] and k not in s['failed'],'quest_terminal'); check(allowed(self.d['objectives'][k][outcome],set(s['flags'])),'objective_prerequisite')
            if outcome=='success':
                check(set(p['quests'][k])<=set(s['quests']),'quest_prerequisite'); s['quests']=sorted(s['quests']+[k])
            else: s['failed']=sorted(s['failed']+[k])
        else: raise ValueError('Unknown dynamic operation')

def simulate(p):
    if type(p) is not dict or 'dynamics' not in p: raise ValueError('Missing dynamics')
    return _simulate(p,Dynamics(p))

def restore(p,checkpoint):
    fields(checkpoint,'prefix baseline_sha256 journal_sha256 snapshot_sha256'); Dynamics(p).validate(p)
    prefix=integer(checkpoint['prefix'],0,len(p['events'])); r=simulate(dict(p,events=p['events'][:prefix]))
    if r['checkpoints'][-1]!=checkpoint: raise ValueError('Checkpoint mismatch')
    return r['snapshot']

def fork(p,checkpoint,new_branch):
    restore(p,checkpoint)
    if type(new_branch) is not str or not new_branch.strip() or len(new_branch)>128 or new_branch==p['scope']['branch']: raise ValueError('Invalid branch')
    q=deepcopy(p); q['events']=q['events'][:checkpoint['prefix']]; q['scope']['branch']=new_branch
    return q

def project(p,result,viewer):
    # Compare complete replay, not an attacker-recomputed digest. Caller chooses
    # the authorized viewer outside the helper; this is not access control.
    if simulate(p)!=result: raise ValueError('Unbound result')
    v=p['dynamics']['views'].get(ident(viewer))
    if v is None: raise ValueError('Unknown viewer')
    s=result['snapshot']; r=dict(resources={k:deepcopy(s['resources'][k]) for k in v['resources']},flags=[k for k in s['flags'] if k in v['flags']],quests=[k for k in s['quests'] if k in v['quests']],failed=[k for k in s['failed'] if k in v['quests']],effects=[deepcopy(e) for e in s['effects'] if e['id'] in v['effects']])
    if v['location']: r['location']=s['location']
    return r

def calendar(elapsed,minutes_per_hour,hours_per_day,months,start_year):
    integer(elapsed); integer(minutes_per_hour,1,1000); integer(hours_per_day,1,1000); integer(start_year,1); seq(months,64)
    if not months: raise ValueError('Empty calendar')
    for m in months: integer(m,1,1000)
    hours,minute=divmod(elapsed,minutes_per_hour); days,hour=divmod(hours,hours_per_day); years,day=divmod(days,sum(months)); month=0
    while day>=months[month]: day-=months[month]; month+=1
    return dict(year=start_year+years,month=month+1,day=day+1,hour=hour,minute=minute)
