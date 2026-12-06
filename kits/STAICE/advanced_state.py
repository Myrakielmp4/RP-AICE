"""Bounded, versioned authoring-side confirmed-event simulator. No native writes."""
from copy import deepcopy
import hashlib, json, re, heapq
LIMIT=1000000
MOD=2147483647

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def fields(x, keys):
    if type(x) is not dict or set(x)!=set(keys.split()): raise ValueError('Expected '+keys)
def integer(x,lo=0,hi=LIMIT):
    if type(x) is not int or not lo<=x<=hi: raise ValueError('Invalid integer')
    return x
def ident(x):
    if type(x) is not str or not re.fullmatch('[a-z][a-z0-9_]{0,31}',x): raise ValueError('Invalid identifier')
    return x
def seq(x,n=128):
    if type(x) is not list or len(x)>n: raise ValueError('Invalid list')
    return x
def ids(x):
    a=[ident(i) for i in seq(x)]
    if len(set(a))!=len(a): raise ValueError('Duplicate ID')
    return set(a)
def mapping(x,n=128):
    if type(x) is not dict or len(x)>n: raise ValueError('Invalid map')
    for i in x: ident(i)
    return x
def req(r):
    fields(r,'all any none')
    for v in r.values(): ids(v)
def allowed(r,flags):
    return set(r['all'])<=flags and (not r['any'] or bool(set(r['any'])&flags)) and not set(r['none'])&flags

def _validate(p):
    fields(p,'scope initial quests places links effects actions events')
    fields(p['scope'],'world branch actor epoch')
    if any(type(x) is not str or not x.strip() or len(x)>128 for x in p['scope'].values()): raise ValueError('Invalid scope')
    s=p['initial']; fields(s,'minute resources flags quests effects deadlines cooldowns location seed')
    now=integer(s['minute']); integer(s['seed'],1,MOD-1); ids(s['flags'])
    for r in mapping(s['resources']).values():
        fields(r,'value capacity unit'); integer(r['value'],0,integer(r['capacity']))
        if type(r['unit']) is not str or not r['unit'].strip() or len(r['unit'])>32: raise ValueError('Invalid unit')
    quests=mapping(p['quests']); done=ids(s['quests'])
    for k,v in quests.items():
        if not ids(v)<=quests.keys(): raise ValueError('Unknown quest dependency')
    remaining=set(quests); ordered=set()
    while remaining:
        ready={k for k in remaining if set(quests[k])<=ordered}
        if not ready: raise ValueError('Quest cycle')
        remaining-=ready; ordered|=ready
    if not done<=quests.keys() or any(not set(quests[k])<=done for k in done): raise ValueError('Invalid initial quests')
    places=ids(p['places']); ident(s['location'])
    if s['location'] not in places: raise ValueError('Unknown initial location')
    pairs=set()
    for l in seq(p['links'],512):
        fields(l,'source target minutes requires'); req(l['requires']); integer(l['minutes'],1)
        pair=(ident(l['source']),ident(l['target']))
        if not set(pair)<=places or pair in pairs: raise ValueError('Unknown or duplicate link')
        pairs.add(pair)
    effects=mapping(p['effects']); counts={}
    for k,v in effects.items():
        fields(v,'max_stacks excludes'); integer(v['max_stacks'],1,16)
        if not ids(v['excludes'])<=effects.keys() or k in v['excludes']: raise ValueError('Invalid exclusion')
    for e in seq(s['effects'],256):
        fields(e,'id expires'); k=ident(e['id']); integer(e['expires'],now+1)
        if k not in effects: raise ValueError('Unknown effect')
        counts[k]=counts.get(k,0)+1
    for k,n in counts.items():
        if n>effects[k]['max_stacks'] or set(effects[k]['excludes'])&counts.keys(): raise ValueError('Invalid initial effects')
    for v in mapping(s['deadlines']).values(): integer(v)
    actions=mapping(p['actions'])
    for k,v in mapping(s['cooldowns']).items():
        if k not in actions: raise ValueError('Unknown cooldown')
        integer(v,now+1)
    for a in actions.values():
        fields(a,'steps requires cooldown'); req(a['requires']); integer(a['cooldown'])
        for step in seq(a['steps'],32):
            if type(step) is not dict: raise ValueError('Invalid step')
            op=step.get('op')
            if op=='advance': fields(step,'op minutes'); integer(step['minutes'],1)
            elif op=='resource':
                fields(step,'op id delta'); integer(step['delta'],-LIMIT,LIMIT)
                if ident(step['id']) not in s['resources']: raise ValueError('Unknown resource')
            elif op in ('flag','quest','clear_deadline'):
                fields(step,'op id'); k=ident(step['id'])
                if op=='quest' and k not in quests: raise ValueError('Unknown quest')
            elif op in ('deadline','effect'):
                fields(step,'op id duration'); integer(step['duration'],1); k=ident(step['id'])
                if op=='effect' and k not in effects: raise ValueError('Unknown effect')
            elif op=='travel':
                fields(step,'op target')
                if ident(step['target']) not in places: raise ValueError('Unknown destination')
            elif op=='roll': fields(step,'op id sides'); ident(step['id']); integer(step['sides'],2,1000)
            else: raise ValueError('Unknown operation')
    for e in seq(p['events'],512):
        fields(e,'id action revision'); ident(e['id']); integer(e['revision'],0,512)
        if ident(e['action']) not in actions: raise ValueError('Unknown action')

def _route(p,source,target,flags):
    edges={k:[] for k in p['places']}
    for e in p['links']:
        if allowed(e['requires'],flags): edges[e['source']].append((e['target'],e['minutes']))
    todo=[(0,(source,),source)]; visited=set()
    while todo:
        cost,path,k=heapq.heappop(todo)
        if k in visited: continue
        visited.add(k)
        if k==target: return {'places':list(path),'minutes':cost}
        for dst,minutes in edges[k]:
            if dst not in visited: heapq.heappush(todo,(cost+minutes,path+(dst,),dst))
    return None

def route(p,source,target,flags):
    _validate(p)
    if ident(source) not in p['places'] or ident(target) not in p['places']: raise ValueError('Unknown endpoint')
    return _route(p,source,target,ids(flags))

class Blocked(Exception): pass

def check(ok,reason):
    if not ok: raise Blocked(reason)
def deadline(now,duration):
    check(now+duration<=LIMIT,'time_bounds'); return now+duration

def advance(s,minutes):
    s['minute']=deadline(s['minute'],minutes)
    s['effects']=[e for e in s['effects'] if e['expires']>s['minute']]
    s['cooldowns']={k:v for k,v in s['cooldowns'].items() if v>s['minute']}

def transition(p,s,event,extension=None):
    tick = advance if extension is None else extension.advance
    a=p['actions'][event['action']]; now=s['minute']
    check(event['revision']==s['revision'],'stale_revision')
    check(allowed(a['requires'],set(s['flags'])),'prerequisite')
    check(s['cooldowns'].get(event['action'],0)<=now,'cooldown')
    travel_log=[]; draw_start=len(s['draws'])
    for step in a['steps']:
        op=step['op']; k=step.get('id'); now=s['minute']
        if op=='advance': tick(s,step['minutes'])
        elif op=='resource':
            r=s['resources'][k]; value=r['value']+step['delta']; check(0<=value<=r['capacity'],'resource_bounds'); r['value']=value
        elif op=='flag': s['flags']=sorted(set(s['flags'])|{k}); check(len(s['flags'])<=128,'flag_limit')
        elif op=='quest':
            check(k not in s['quests'],'quest_completed'); check(set(p['quests'][k])<=set(s['quests']),'quest_prerequisite'); s['quests']=sorted(set(s['quests'])|{k})
        elif op=='deadline':
            check(k not in s['deadlines'],'deadline_exists'); check(len(s['deadlines'])<128,'deadline_limit'); s['deadlines'][k]=deadline(now,step['duration'])
        elif op=='clear_deadline':
            check(k in s['deadlines'],'unknown_deadline'); del s['deadlines'][k]
        elif op=='effect':
            spec=p['effects'][k]; active=[e['id'] for e in s['effects']]; check(active.count(k)<spec['max_stacks'],'stack_limit')
            check(not any(i in spec['excludes'] or k in p['effects'][i]['excludes'] for i in active),'incompatible_effect'); check(len(active)<256,'effect_limit'); s['effects'].append(dict(id=k,expires=deadline(now,step['duration'])))
        elif op=='travel':
            path=_route(p,s['location'],step['target'],set(s['flags'])); check(path is not None,'unreachable'); tick(s,path['minutes']); s['location']=step['target']; travel_log.append(path)
        elif op=='roll':
            # Park-Miller, rejection sampling over its nonzero state space.
            sides=step['sides']; bound=(MOD-1)//sides*sides
            check(len(s['draws'])<4096,'draw_limit')
            check(not any(d['event']==event['id'] and d['id']==k for d in s['draws'][-32:]),'duplicate_draw')
            for _ in range(64):
                s['seed']=(s['seed']*48271)%MOD; raw=s['seed']-1
                if raw<bound: break
            else: raise Blocked('rng_rejection_limit')
            s['draws'].append(dict(event=event['id'],id=k,sides=sides,value=raw%sides+1))
        elif extension is not None: extension.step(p,s,step)
    if extension is not None: extension.finish(s)
    if a['cooldown']: s['cooldowns'][event['action']]=deadline(s['minute'],a['cooldown'])
    s['revision']+=1
    s['overdue']=sorted(k for k,v in s['deadlines'].items() if v<=s['minute'])
    return dict(travel=travel_log,draws=deepcopy(s['draws'][draw_start:]))

def simulate(p):
    return _simulate(p)

def _simulate(p,extension=None):
    (_validate(p) if extension is None else extension.validate(p)); s=deepcopy(p['initial']); s.update(revision=0,draws=[],overdue=sorted(k for k,v in s['deadlines'].items() if v<=s['minute']))
    s['flags'].sort(); s['quests'].sort()
    if extension is not None: extension.initialize(s)
    version='advanced-state/v1' if extension is None else 'dynamic-state/v1'
    base=digest([version,{k:v for k,v in p.items() if k!='events'}]); chain=base; seen={}; history=[]; checkpoints=[]
    def save(i): return dict(prefix=i,baseline_sha256=base,journal_sha256=chain,snapshot_sha256=digest(s))
    checkpoints.append(save(0))
    for i,e in enumerate(p['events'],1):
        k=e['id']
        if k in seen:
            old,result=seen[k]
            if old!=e: raise ValueError('Conflicting event ID')
            result=dict(id=k,status='replayed',original_status=result['status'],reason=result.get('reason'))
        else:
            candidate=deepcopy(s)
            try: details=transition(p,candidate,e,extension)
            except Blocked as error: result=dict(id=k,status='blocked',reason=str(error))
            else: s=candidate; result=dict(id=k,status='committed',**details)
            seen[k]=(e,result)
        history.append(dict(result,revision=s['revision'],minute=s['minute'])); chain=digest([chain,e]); checkpoints.append(save(i))
    return dict(schema='rp-aice.'+version,scope=deepcopy(p['scope']),snapshot=s,events=history,checkpoints=checkpoints,native_verified=False,auto_commit=False,free_release_certified=False)

def restore(p,checkpoint):
    fields(checkpoint,'prefix baseline_sha256 journal_sha256 snapshot_sha256'); _validate(p)
    prefix=integer(checkpoint['prefix'],0,len(p['events'])); r=simulate(dict(p,events=p['events'][:prefix]))
    if r['checkpoints'][-1]!=checkpoint: raise ValueError('Checkpoint mismatch')
    return r['snapshot']
