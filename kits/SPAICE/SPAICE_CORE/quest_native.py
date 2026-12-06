"""Opt-in single-owner v3 quest candidate. Reuses the v2 resource/roll template.
No native persistence, authentication, or silent migration is implied.
"""
import re
from copy import deepcopy
from advanced_state import digest
from dynamic_state import simulate
from . import confirmed_native as base
from .editor_plan import audit_editor_plan


def _prepare(p):
    if p.get('events') != []: raise ValueError('Fresh baseline required')
    simulate(p)
    i,d=p['initial'],p['dynamics']
    if p['links'] or p['effects'] or i['effects'] or i['deadlines'] or i['cooldowns'] or d['modifiers'] or d['grids'] or d['positions'] or len(p['places'])!=1:
        raise ValueError('Unsupported quest-owner domain')
    flags=set(i['flags']); quests=sorted(p['quests'])
    def add_req(r):
        for values in r.values(): flags.update(values)
    for a in p['actions'].values():
        add_req(a['requires'])
        if a['cooldown']: raise ValueError('Unsupported cooldown')
        for s in a['steps']:
            if s['op']=='flag': flags.add(s['id'])
            if s['op'] not in {'advance','resource','transfer','produce','roll','flag','quest','resolve'}: raise ValueError('Unsupported action')
    for o in d['objectives'].values():
        for r in o.values(): add_req(r)
    flags=sorted(flags)
    if not quests or len(quests)>16 or len(flags)>16: raise ValueError('Quest owner limit: 1–16 quests and up to 16 flags')
    q=deepcopy(p);q['quests']={};q['initial']['flags']=[];q['initial']['quests']=[];q['dynamics']['failed']=[];q['dynamics']['objectives']={};q['dynamics']['views']={}
    for a in q['actions'].values():
        a['requires']=dict(all=[],any=[],none=[]);a['steps']=[s for s in a['steps'] if s['op'] not in {'flag','quest','resolve'}]
    base._validate(q)
    return q,flags,quests


def _tag(p): return digest(['saucepan-quest/v3', {k:v for k,v in p.items() if k!='events'}])[:24]

def _initial(p,flags,quests):
    i=p['initial'];values={k:v['value'] for k,v in i['resources'].items()}
    f='0'+''.join('1' if k in i['flags'] else '0' for k in flags)
    q='0'+''.join('1' if k in i['quests'] else '2' if k in p['dynamics']['failed'] else '0' for k in quests)
    return '|'.join(['v3',_tag(p),'0','0',str(i['minute']),'i',','.join(str(values[k]) for k in sorted(values)),str(i['seed']),'0',f,q])


def decode(p,s):
    clean,flags,quests=_prepare(p)
    if not isinstance(s,str) or len(s)>200: raise ValueError('Invalid packed state')
    parts=s.split('|')
    if len(parts)!=11 or parts[:2]!=['v3',_tag(p)]: raise ValueError('Invalid scope/state')
    fm,qm=parts[-2:]
    if not re.fullmatch('0[01]{%d}'%len(flags),fm) or not re.fullmatch('0[012]{%d}'%len(quests),qm): raise ValueError('Invalid masks')
    # Reuse the existing scalar decoder without creating an artificial action.
    if base._dice(clean):
        o=base.decode(clean,'|'.join(['v2',base._token(clean),*parts[2:9]]))
    else:
        if parts[7:9]!=[str(p['initial']['seed']),'0']: raise ValueError('Unexpected random state')
        o=base.decode(clean,'|'.join(['v1',base._token(clean),*parts[2:7]]))
        o.update(seed=p['initial']['seed'],last_draw=None)
    fs=[k for k,x in zip(flags,fm[1:]) if x=='1'];done=[k for k,x in zip(quests,qm[1:]) if x=='1'];failed=[k for k,x in zip(quests,qm[1:]) if x=='2']
    if not set(p['initial']['flags'])<=set(fs) or not set(p['initial']['quests'])<=set(done) or not set(p['dynamics']['failed'])<=set(failed) or any(k not in p['dynamics']['objectives'] for k in failed) or any(not set(p['quests'][k])<=set(done) for k in done): raise ValueError('Invalid quest state')
    if o['revision']==0 and (fm,qm)!=tuple(_initial(p,flags,quests).split('|')[-2:]): raise ValueError('Invalid quest baseline')
    o.update(flags=fs,quests=done,failed=failed);return o


def _replace(s,old,new):
    if s.count(old)!=1: raise RuntimeError('Quest template anchor mismatch: '+old)
    return s.replace(old,new,1)


def _source():
    s=base.DICE_LUA
    patches=[
        ('local function encode(n,r,t,status,v,seed,last)', 'local function encode(n,r,t,status,v,seed,last,f,q)'),
        ('return "v2|"','return "v3|"'),
        ('..string.format("|%d|%d",seed,last)', '..string.format("|%d|%d",seed,last).."|"..f.."|"..q'),
        ('local tag,n,r,t,status,raw,seed,last=state.rpa_state:match("^v2|([0-9a-f]+)|([0-9]+)|([0-9]+)|([0-9]+)|([icb])|([0-9,]+)|([0-9]+)|([0-9]+)$")','local tag,n,r,t,status,raw,seed,last,f,q=state.rpa_state:match("^v3|([0-9a-f]+)|([0-9]+)|([0-9]+)|([0-9]+)|([icb])|([0-9,]+)|([0-9]+)|([0-9]+)|(0[01]*)|(0[012]*)$")'),
        ('encode(n,r,t,status,v,seed,last)~=state.rpa_state','encode(n,r,t,status,v,seed,last,f,q)~=state.rpa_state'),
        ('encode(0,0,t,"i",v,seed,last)~=p.initial','encode(0,0,t,"i",v,seed,last,f,q)~=p.initial'),
        ('local seq,rev,action=user_message:match', '''if p.dice==0 and (seed~=p.seed or last~=0) then return {} end
local function get(mask,index,key) local j=index[key];if not j then return "0" end;return mask:sub(j,j) end
local function put(mask,index,key,value) local j=index[key];return mask:sub(1,j-1)..value..mask:sub(j+1) end
local function allowed(req)
 for _,k in ipairs(req.all) do if get(f,p.fi,k)~="1" then return false end end
 for _,k in ipairs(req.none) do if get(f,p.fi,k)=="1" then return false end end
 if #req.any==0 then return true end
 for _,k in ipairs(req.any) do if get(f,p.fi,k)=="1" then return true end end
 return false
end
local function prerequisites(k)
 for _,x in ipairs(p.quests[k]) do if get(q,p.qi,x)~="1" then return false end end
 return true
end
if #f~=p.flen or #q~=p.qlen then return {} end
for k,j in pairs(p.fi) do if p.f0:sub(j,j)=="1" and f:sub(j,j)~="1" then return {} end end
for k,j in pairs(p.qi) do
 local x,y=q:sub(j,j),p.q0:sub(j,j)
 if (y~="0" and x~=y) or (x=="2" and not p.objectives[k]) or (x=="1" and not prerequisites(k)) then return {} end
end
local seq,rev,action=user_message:match'''),
        ('local oldseed,oldlast=seed,last','local oldseed,oldlast=seed,last;local oldf,oldq=f,q'),
        ('local ok=rev==r','local ok=rev==r and allowed(p.requires[action])'),
        (' elseif a.op=="roll" then',''' elseif a.op=="flag" then f=put(f,p.fi,a.id,"1")
 elseif a.op=="quest" then
  ok=get(q,p.qi,a.id)=="0" and prerequisites(a.id);if ok then q=put(q,p.qi,a.id,"1") end
 elseif a.op=="resolve" then
  ok=get(q,p.qi,a.id)=="0" and allowed(p.objectives[a.id][a.outcome]) and (a.outcome=="failure" or prerequisites(a.id))
  if ok then q=put(q,p.qi,a.id,a.outcome=="success" and "1" or "2") end
 elseif a.op=="roll" then'''),
        ('encode(seq,r+1,t,"c",v,seed,last) or encode(seq,r,oldt,"b",old,oldseed,oldlast)','encode(seq,r+1,t,"c",v,seed,last,f,q) or encode(seq,r,oldt,"b",old,oldseed,oldlast,oldf,oldq)')]
    for old,new in patches: s=_replace(s,old,new)
    return s

LUA=_source()


def pack(p,*,public_only=False):
    if public_only is not True: raise ValueError('Review all state and rules as model-visible')
    clean,flags,quests=_prepare(p);i=p['initial'];d=p['dynamics'];initial=_initial(p,flags,quests)
    out=base.pack(clean,public_only=True);tag=_tag(p)
    f0,q0=initial.split('|')[-2:]
    payload={'tag':tag,'dice':int(base._dice(clean)),'keys':sorted(i['resources']),'caps':{k:v['capacity'] for k,v in i['resources'].items()},'initial':initial,'minute':i['minute'],'seed':i['seed'],'actions':{k:a['steps'] for k,a in p['actions'].items()},'requires':{k:a['requires'] for k,a in p['actions'].items()},'rules':[v for _,v in sorted(d['recurring'].items())],'fi':{k:j for j,k in enumerate(flags,2)},'qi':{k:j for j,k in enumerate(quests,2)},'quests':p['quests'],'objectives':d['objectives'],'flen':len(f0),'qlen':len(q0),'f0':f0,'q0':q0}
    code=LUA.replace('PAYLOAD',base._lua(payload),1)
    out['token']=tag;out['initial_state']['rpa_state']=initial
    plan=out['portfolio_row']['plan'];plan['variables'][0]['default']=initial;plan['rules']['before'][0]['code']=code
    draft=out['playbook_request']['draft'];draft['definition']['variables'][0]['default']=initial;draft['definition']['rules']['phase_1'][0]['actions'][0]['code']=code
    draft['description']='Reviewed numbered actions, time, resources, flags and quest outcomes.';out['ready']=audit_editor_plan(plan)['ready']
    return out
