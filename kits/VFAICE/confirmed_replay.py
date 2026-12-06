"""Disabled vFlip ES6+ replay of a reviewed public confirmed journal.
No native state mutations or inference from messages. Local Node parity only.
Transition arithmetic adapted from JAICE confirmed_native in V 1.22.0.
"""
import json
from dynamic_state import simulate

SUPPORTED={'advance','resource','flag','quest','deadline','clear_deadline','effect','roll','transfer','produce','require_stat','resolve','move'}

def build(plan, *, public_only=False, diagnostic=False):
    if public_only is not True: raise ValueError('All baseline, actions, state and journal must be approved model-visible')
    if type(diagnostic) is not bool: raise ValueError('Diagnostic must be boolean')
    if len(plan['events'])>64: raise ValueError('Replay limit: 64 rows')
    if plan['links'] or any(s['op'] not in SUPPORTED for a in plan['actions'].values() for s in a['steps']): raise ValueError('Unsupported domain; no silent degradation')
    expected=simulate(plan)
    if diagnostic and len(json.dumps(expected['snapshot'],ensure_ascii=True))>24000: raise ValueError('Diagnostic projection too large')
    raw=json.dumps(plan,ensure_ascii=True,separators=(',',':'),sort_keys=True)
    script=JS.replace('/*DIAGNOSTIC*/','true' if diagnostic else 'false',1).replace('/*PLAN*/',json.dumps(raw),1)
    if len(script.encode('utf-8'))>200000: raise ValueError('Local source budget exceeded')
    entry=dict(title='Confirmed event replay',content='',contentKind='script',scriptSource=script,activation='constant',keys=[],probability=100,minMessages=0,priority=3,revealMinCloseness=0,position=0,enabled=False)
    return dict(schema='vflip_lorebook_v1',schema_version=1,name='RP-AICE confirmed event replay',description='Disabled public-only fixed journal; no automatic event capture or state writes.',scan_depth=None,token_budget=None,min_activations=None,max_recursion_steps=None,entries=[entry])

JS=r'''function run(context) {
  const diagnostic=/*DIAGNOSTIC*/, p=JSON.parse(/*PLAN*/);
  const state=context && typeof context.state!=="undefined" ? context.state : null;
  const has=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const copy=o=>JSON.parse(JSON.stringify(o));
  const check=(ok,reason)=>{if(!ok)throw reason;};
  const allowed=(r,f)=>r.all.every(k=>f.includes(k))&&(!r.any.length||r.any.some(k=>f.includes(k)))&&!r.none.some(k=>f.includes(k));
  const finish=s=>{
    const v=Object.create(null);for(const k of Object.keys(s.resources))v[k]=s.resources[k].value;
    for(const e of s.effects) if(has(p.dynamics.modifiers,e.id))for(const k of Object.keys(p.dynamics.modifiers[e.id]))v[k]+=p.dynamics.modifiers[e.id][k];
    for(const k of Object.keys(v))v[k]=Math.max(0,Math.min(1000000,v[k]));return v;
  };
  const endTime=(n,d)=>{check(n+d<=1000000,"time_bounds");return n+d;};
  const clock=(s,n)=>{s.minute=n;s.effects=s.effects.filter(e=>e.expires>n);for(const k of Object.keys(s.cooldowns))if(s.cooldowns[k]<=n)delete s.cooldowns[k];};
  const advance=(s,minutes)=>{
    const end=endTime(s.minute,minutes);
    while(Object.keys(s.next_due).length){
      const k=Object.keys(s.next_due).sort((a,b)=>s.next_due[a]-s.next_due[b]||(a<b?-1:a>b?1:0))[0],due=s.next_due[k];
      if(due>end)break;check(s.ticks.length<4096,"tick_limit");clock(s,due);
      const r=p.dynamics.recurring[k], v=s.resources[r.resource], active=!r.when||s.resources[r.when.resource].value>=r.when.minimum, next=v.value+(active?r.delta:0);
      if(r.policy==="block")check(next>=0&&next<=v.capacity,"recurring_resource_bounds");const old=v.value;v.value=Math.max(0,Math.min(v.capacity,next));s.ticks.push({id:k,minute:due,resource:r.resource,delta:v.value-old});
      if(due+r.interval<=r.last)s.next_due[k]=due+r.interval;else delete s.next_due[k];
    }clock(s,end);
  };
  const setKey=(o,k,v)=>Object.defineProperty(o,k,{value:v,writable:true,enumerable:true,configurable:true});
  const transition=(s,aKey,rev,event)=>{
    const a=p.actions[aKey];check(rev===s.revision,"stale_revision");check(allowed(a.requires,s.flags),"prerequisite");check(!has(s.cooldowns,aKey)||s.cooldowns[aKey]<=s.minute,"cooldown");
    for(const st of a.steps){
      const k=st.id, r=has(s.resources,k)?s.resources[k]:null;
      switch(st.op){
        case "advance":advance(s,st.minutes);break;
        case "resource":{const n=r.value+st.delta;check(n>=0&&n<=r.capacity,"resource_bounds");r.value=n;break;}
        case "flag":if(!s.flags.includes(k))s.flags.push(k);s.flags.sort();check(s.flags.length<=128,"flag_limit");break;
        case "quest":check(!s.quests.includes(k),"quest_completed");check(p.quests[k].every(x=>s.quests.includes(x)),"quest_prerequisite");s.quests.push(k);s.quests.sort();break;
        case "deadline":check(!has(s.deadlines,k),"deadline_exists");check(Object.keys(s.deadlines).length<128,"deadline_limit");setKey(s.deadlines,k,endTime(s.minute,st.duration));break;
        case "clear_deadline":check(has(s.deadlines,k),"unknown_deadline");delete s.deadlines[k];break;
        case "effect":{const spec=p.effects[k];check(s.effects.filter(e=>e.id===k).length<spec.max_stacks,"stack_limit");check(!s.effects.some(e=>spec.excludes.includes(e.id)||p.effects[e.id].excludes.includes(k)),"incompatible_effect");check(s.effects.length<256,"effect_limit");s.effects.push({id:k,expires:endTime(s.minute,st.duration)});break;}
        case "roll":{check(s.draws.length<4096,"draw_limit");check(!s.draws.slice(-32).some(d=>d.event===event&&d.id===k),"duplicate_draw");const bound=Math.floor(2147483646/st.sides)*st.sides;let raw=-1;for(let i=0;i<64;i++){s.seed=s.seed*48271%2147483647;raw=s.seed-1;if(raw<bound)break;}check(raw>=0&&raw<bound,"rng_rejection_limit");s.draws.push({event:event,id:k,sides:st.sides,value:raw%st.sides+1});break;}
        case "move":{const place=s.location,g=has(p.dynamics.grids,place)?p.dynamics.grids[place]:null;check(g!==null,"grid_missing");const x=s.positions[place][0]+st.dx,y=s.positions[place][1]+st.dy;check(x>=0&&x<g.width&&y>=0&&y<g.height&&!g.blocked.some(b=>b[0]===x&&b[1]===y),"collision");const terrain=g.terrain.find(t=>t.x===x&&t.y===y);advance(s,terrain?terrain.minutes:1);s.positions[place]=[x,y];break;}
        case "transfer":{const x=s.resources[st.source],y=s.resources[st.target],n=st.amount;check(x.value>=n&&y.value+n<=y.capacity,"transfer_bounds");x.value-=n;y.value+=n;break;}
        case "produce":for(const x of Object.keys(st.inputs))check(s.resources[x].value>=st.inputs[x],"production_bounds");for(const x of Object.keys(st.outputs))check(s.resources[x].value+st.outputs[x]<=s.resources[x].capacity,"production_bounds");for(const x of Object.keys(st.inputs))s.resources[x].value-=st.inputs[x];for(const x of Object.keys(st.outputs))s.resources[x].value+=st.outputs[x];break;
        case "require_stat":check(finish(s)[k]>=st.minimum,"stat_prerequisite");break;
        case "resolve":check(!s.quests.includes(k)&&!s.failed.includes(k),"quest_terminal");check(allowed(p.dynamics.objectives[k][st.outcome],s.flags),"objective_prerequisite");if(st.outcome==="success"){check(p.quests[k].every(x=>s.quests.includes(x)),"quest_prerequisite");s.quests.push(k);s.quests.sort();}else{s.failed.push(k);s.failed.sort();}break;
        default:throw "unsupported_operation";
      }
    }
    if(a.cooldown)setKey(s.cooldowns,aKey,endTime(s.minute,a.cooldown));s.revision++;s.effective=finish(s);s.overdue=Object.keys(s.deadlines).filter(k=>s.deadlines[k]<=s.minute).sort();
  };
  let s=copy(p.initial);s.flags.sort();s.quests.sort();s.revision=0;s.draws=[];s.ticks=[];s.failed=p.dynamics.failed.slice().sort();s.positions=copy(p.dynamics.positions);s.next_due=Object.create(null);
  for(const k of Object.keys(p.dynamics.recurring))s.next_due[k]=p.dynamics.recurring[k].first;
  s.effective=finish(s);s.overdue=Object.keys(s.deadlines).filter(k=>s.deadlines[k]<=s.minute).sort();
  const seen=new Set(), events=[];
  for(const e of p.events){
    let status="replayed";
    if(!seen.has(e.id)){
      seen.add(e.id);const c=copy(s);
      try{transition(c,e.action,e.revision,e.id);s=c;status="committed";}
      catch(err){if(typeof err!=="string")return {text:JSON.stringify({mode:"unavailable",reason:"internal_error"}),state:state};status="blocked";}
    }
    events.push({id:e.id,status:status,revision:s.revision,minute:s.minute});
  }
  const resources=Object.create(null);for(const k of Object.keys(s.resources))resources[k]=s.resources[k].value;
  const projection={mode:"confirmed_projection",scope:p.scope,revision:s.revision,minute:s.minute,location:s.location,position:has(s.positions,s.location)?s.positions[s.location]:null,resources:resources,effective:s.effective,flags:s.flags,quests:s.quests,failed:s.failed,effects:s.effects,deadlines:s.deadlines,overdue:s.overdue,cooldowns:s.cooldowns,last_draw:s.draws.length?s.draws[s.draws.length-1]:null,last_event:events.length?events[events.length-1]:null};
  const text=JSON.stringify(diagnostic?{mode:"confirmed_replay",scope:p.scope,snapshot:s,events:events}:projection);
  if(text.length>(diagnostic?32000:8000))return {text:JSON.stringify({mode:"unavailable",reason:"projection_limit"}),state:state};
  return {text:text,state:state};
}
'''
