"""Read-only differential checks for the exact bounded native-shaped output contracts.
Supplied observations are not authenticated; a matching receipt is not a state observation.
"""
from advanced_state import digest, fields, integer, seq
from dynamic_state import simulate
from dynamic_migration import _pointer

TOOLS={'JAICE','SPAICE','VFAICE','STAICE'}
JS_OPS={'advance','resource','flag','quest','deadline','clear_deadline','effect','roll','transfer','produce','require_stat','resolve'}

def _check(plan,tool):
    if tool not in TOOLS or len(plan['events'])>64:raise ValueError('Unsupported tool or journal size')
    # JAICE and SPAICE use numbered commands; repeated commands are not extra attempts.
    if tool in {'JAICE','SPAICE'} and any(e['id']!=f'e{i}' or e['revision']>64 for i,e in enumerate(plan['events'],1)):raise ValueError('Numbered unique command journal required')
    ops={s['op'] for a in plan['actions'].values() for s in a['steps']}
    i=plan['initial'];d=plan['dynamics']
    if tool=='JAICE' and (plan['links'] or d['grids'] or d['positions'] or ops-JS_OPS):raise ValueError('Unsupported Janitor domain')
    if tool=='VFAICE' and (plan['links'] or ops-(JS_OPS|{'move'})):raise ValueError('Unsupported vFlip domain')
    if tool=='SPAICE':
        if not 1<=len(i['resources'])<=6 or len(d['recurring'])>8 or len(plan['places'])!=1 or any([plan['links'],plan['quests'],plan['effects'],i['flags'],i['quests'],i['effects'],i['deadlines'],i['cooldowns'],d['modifiers'],d['grids'],d['positions'],d['objectives'],d['failed']]) or ops-{'advance','resource','transfer','produce','roll'}:raise ValueError('Unsupported Saucepan domain')
        for a in plan['actions'].values():
            draws=[s['id'] for s in a['steps'] if s['op']=='roll']
            if a['cooldown'] or any(a['requires'].values()) or len(draws)!=len(set(draws)):raise ValueError('Unsupported Saucepan action')

def expected_payload(plan,tool,prefix):
    _check(plan,tool);integer(prefix,0,len(plan['events']));r=simulate(dict(plan,events=plan['events'][:prefix]));s=r['snapshot'];e=r['events'][-1] if prefix else None
    if tool=='STAICE':
        cp=r['checkpoints'][-1];return 'rpa.v1.'+str(prefix)+'.'+cp['baseline_sha256']+'.'+cp['journal_sha256']+'.'+cp['snapshot_sha256']
    balances={k:v['value'] for k,v in s['resources'].items()};status=e['status'] if e else 'initialized'
    common=dict(revision=s['revision'],minute=s['minute'],resources=balances)
    if tool=='SPAICE':
        dice=any(x['op']=='roll' for a in plan['actions'].values() for x in a['steps'])
        tag=digest(['saucepan-packed/v1',{k:v for k,v in plan.items() if k!='events'}])[:24]
        if status not in ('initialized','blocked','committed'):raise ValueError('Unsupported packed attempt')
        parts=['v2' if dice else 'v1',tag,str(prefix),str(s['revision']),str(s['minute']),status[0],','.join(str(balances[k]) for k in sorted(balances))]
        if dice:parts.extend([str(s['seed']),str(s['draws'][-1]['value'] if s['draws'] else 0)])
        out='|'.join(parts)
        if len(out)>200:raise ValueError('Packed budget')
        return out
    common.update({k:s[k] for k in ('flags','quests','failed','effects','effective','deadlines','overdue','cooldowns')})
    if tool=='JAICE':return dict(common,status=status,reason=e.get('reason') if e else None,draws=s['draws'])
    last={k:e[k] for k in ('id','status','revision','minute')} if e else None
    return dict(common,mode='confirmed_projection',scope=plan['scope'],location=s['location'],position=s['positions'].get(s['location']),last_draw=s['draws'][-1] if s['draws'] else None,last_event=last)

# Strict JSON equality including nested boolean vs integer and ordered arrays.
def _diff(a,b,path=''):
    if type(a) is not type(b):return [dict(path=path,kind='type')]
    if type(a) is dict:
        out=[]
        for k in sorted(a.keys()|b.keys()):
            p=path+'/'+_pointer(k)
            if k not in a:out.append(dict(path=p,kind='added'))
            elif k not in b:out.append(dict(path=p,kind='removed'))
            else:out.extend(_diff(a[k],b[k],p))
        return out
    if type(a) is list:return [] if digest(a)==digest(b) else [dict(path=path,kind='ordered_sequence')]
    return [] if a==b else [dict(path=path,kind='value')]

def compare(plan,observations):
    simulate(plan);sha=digest(plan);seen={};cases=[];matched=[];state_matched=[];missing=[]
    for o in seq(observations,4):
        fields(o,'tool basis plan_sha256 observations');t=o['tool']
        if t in seen or o['basis'] not in ('local_simulation','declared_native') or o['plan_sha256']!=sha:raise ValueError('Invalid or unbound observation set')
        _check(plan,t);seen[t]={}
        for row in seq(o['observations'],65):
            fields(row,'prefix payload');p=integer(row['prefix'],0,len(plan['events']))
            if p in seen[t]:raise ValueError('Duplicate prefix')
            payload=row['payload'];expected=expected_payload(plan,t,p)
            if len(str(payload))>64000:raise ValueError('Observation budget')
            unavailable=type(payload) is dict and (payload.get('mode')=='unavailable' or payload.get('status')=='unavailable')
            differences=None if unavailable else _diff(expected,payload)
            seen[t][p]=(o['basis'],differences)
            cases.append(dict(tool=t,prefix=p,basis=o['basis'],differences=differences,coverage='receipt_only' if t=='STAICE' else 'partial_state',unavailable=unavailable))
    if len(seen)<2:raise ValueError('At least two distinct tools')
    observed=set().union(*(set(x) for x in seen.values()))
    for p in sorted(observed):
        absent=sorted(t for t,x in seen.items() if p not in x)
        if absent:missing.append(dict(prefix=p,tools=absent));continue
        rows=[x[p] for x in seen.values()]
        if all(d==[] for _,d in rows) and len({b for b,_ in rows})==1:
            matched.append(p)
            if len(set(seen)-{"STAICE"})>=2:state_matched.append(p)
    return dict(plan_sha256=sha,observations_sha256=digest(observations),cases=cases,matched_prefixes=matched,matched_state_prefixes=state_matched,unobserved_prefixes=sorted(set(range(len(plan["events"])+1))-observed),missing=missing,status='BLOCKED' if any(c['differences'] for c in cases) else 'PROVISIONAL',native_verified=False,full_equivalence=False,free_release_certified=False)
