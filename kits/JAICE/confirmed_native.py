"""Bounded Janitor ES6+ candidate for public confirmed-event replay, not persistent storage."""
import json
from copy import deepcopy
from advanced_state import digest
from dynamic_state import simulate

SUPPORTED={'advance','resource','flag','quest','deadline','clear_deadline','effect','roll','transfer','produce','require_stat','resolve','move','travel'}

def token(plan):
    return digest(['janitor-confirmed-replay/v1',{k:v for k,v in plan.items() if k!='events'}])[:24]

def build(plan, *, public_only=False):
    if public_only is not True: raise ValueError('All baseline, actions and observations must be approved model-visible')
    if plan.get('events') != []: raise ValueError('Fresh baseline required; do not silently discard events')
    simulate(plan)
    if any(s['op'] not in SUPPORTED or (s['op']=='move' and not plan['dynamics']['grids']) for a in plan['actions'].values() for s in a['steps']):
        raise ValueError('Unsupported spatial mechanics; review separately')
    # JSON.parse avoids object-literal special keys and code injection. No imported code.
    raw=json.dumps(plan,ensure_ascii=True,separators=(',',':'),sort_keys=True)
    source=JS.replace('/*TOKEN*/',json.dumps(token(plan))).replace('/*PLAN*/',json.dumps(raw))
    if len(source.encode('utf-8'))>400000: raise ValueError('Project script byte ceiling')
    return source

JS=r'''"use worker";
(() => {
  const p=JSON.parse(/*PLAN*/), tag=/*TOKEN*/;
  if(typeof context!=="object" || !context || !context.character || typeof context.character.scenario!=="string") return;
  const chat=context.chat||{}, original=context.character.scenario;
  const A="[[URE::confirmed_"+tag+"::BEGIN]]", B="[[URE::confirmed_"+tag+"::END]]";
  const i=original.indexOf(A), j=original.indexOf(B);
  let base=original;
  if(i>=0 || j>=0){
    if(i<0||j<i+A.length||original.indexOf(A,i+A.length)>=0||original.indexOf(B,j+B.length)>=0||/\[\[URE::/.test(original.slice(i+A.length,j))) return;
    base=original.slice(0,i>=2&&original.slice(i-2,i)==="\n\n"?i-2:i)+original.slice(j+B.length);
  }
  const prefix="[rpa:"+tag+":", start=prefix+"start]";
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
      if(due>end)break;check(s.ticks<4096,"tick_limit");clock(s,due);
      const r=p.dynamics.recurring[k], v=s.resources[r.resource], active=!r.when||s.resources[r.when.resource].value>=r.when.minimum, next=v.value+(active?r.delta:0);
      if(r.policy==="block")check(next>=0&&next<=v.capacity,"recurring_resource_bounds");v.value=Math.max(0,Math.min(v.capacity,next));s.ticks++;
      if(due+r.interval<=r.last)s.next_due[k]=due+r.interval;else delete s.next_due[k];
    }clock(s,end);
  };
  const setKey=(o,k,v)=>Object.defineProperty(o,k,{value:v,writable:true,enumerable:true,configurable:true});
  const spatial=Object.keys(p.dynamics.grids).length>0||p.places.length>1||p.links.length>0||Object.values(p.actions).some(a=>a.steps.some(st=>st.op==="travel"));
  // Only distance matters for the state projection; the path itself is not exposed.
  const distance=(from,to,flags)=>{
    const dist=Object.create(null),done=new Set();dist[from]=0;
    while(true){
      const available=Object.keys(dist).filter(k=>!done.has(k)).sort((a,b)=>dist[a]-dist[b]||(a<b?-1:a>b?1:0));
      if(!available.length)return null;const k=available[0];if(k===to)return dist[k];done.add(k);
      for(const l of p.links)if(l.source===k&&!done.has(l.target)&&allowed(l.requires,flags)){
        const n=dist[k]+l.minutes;if(!has(dist,l.target)||n<dist[l.target])dist[l.target]=n;
      }
    }
  };
  const transition=(s,aKey,rev,event)=>{
    const a=p.actions[aKey];check(rev===s.revision,"stale_revision");check(allowed(a.requires,s.flags),"prerequisite");check(!has(s.cooldowns,aKey)||s.cooldowns[aKey]<=s.minute,"cooldown");
    for(const st of a.steps){
      const k=st.id, r=has(s.resources,k)?s.resources[k]:null;
      switch(st.op){
        case "advance":advance(s,st.minutes);break;
        case "move":{const g=p.dynamics.grids[s.location];check(has(p.dynamics.grids,s.location),"grid_missing");
          const pos=s.positions[s.location],x=pos[0]+st.dx,y=pos[1]+st.dy;
          check(x>=0&&x<g.width&&y>=0&&y<g.height&&!g.blocked.some(b=>b[0]===x&&b[1]===y),"collision");
          const terrain=g.terrain.find(t=>t.x===x&&t.y===y);advance(s,terrain?terrain.minutes:1);s.positions[s.location]=[x,y];break;}
        case "travel":{const n=distance(s.location,st.target,s.flags);check(n!==null,"unreachable");advance(s,n);s.location=st.target;break;}
        case "resource":{const n=r.value+st.delta;check(n>=0&&n<=r.capacity,"resource_bounds");r.value=n;break;}
        case "flag":if(!s.flags.includes(k))s.flags.push(k);s.flags.sort();check(s.flags.length<=128,"flag_limit");break;
        case "quest":check(!s.quests.includes(k),"quest_completed");check(p.quests[k].every(x=>s.quests.includes(x)),"quest_prerequisite");s.quests.push(k);s.quests.sort();break;
        case "deadline":check(!has(s.deadlines,k),"deadline_exists");check(Object.keys(s.deadlines).length<128,"deadline_limit");setKey(s.deadlines,k,endTime(s.minute,st.duration));break;
        case "clear_deadline":check(has(s.deadlines,k),"unknown_deadline");delete s.deadlines[k];break;
        case "effect":{const spec=p.effects[k];check(s.effects.filter(e=>e.id===k).length<spec.max_stacks,"stack_limit");check(!s.effects.some(e=>spec.excludes.includes(e.id)||p.effects[e.id].excludes.includes(k)),"incompatible_effect");check(s.effects.length<256,"effect_limit");s.effects.push({id:k,expires:endTime(s.minute,st.duration)});break;}
        case "roll":{check(s.draws.length<4096,"draw_limit");check(!s.draws.slice(-32).some(d=>d.event===event&&d.id===k),"duplicate_draw");const bound=Math.floor(2147483646/st.sides)*st.sides;let raw=-1;for(let i=0;i<64;i++){s.seed=s.seed*48271%2147483647;raw=s.seed-1;if(raw<bound)break;}check(raw>=0&&raw<bound,"rng_rejection_limit");s.draws.push({event:event,id:k,sides:st.sides,value:raw%st.sides+1});break;}
        case "transfer":{const x=s.resources[st.source],y=s.resources[st.target],n=st.amount;check(x.value>=n&&y.value+n<=y.capacity,"transfer_bounds");x.value-=n;y.value+=n;break;}
        case "produce":for(const x of Object.keys(st.inputs))check(s.resources[x].value>=st.inputs[x],"production_bounds");for(const x of Object.keys(st.outputs))check(s.resources[x].value+st.outputs[x]<=s.resources[x].capacity,"production_bounds");for(const x of Object.keys(st.inputs))s.resources[x].value-=st.inputs[x];for(const x of Object.keys(st.outputs))s.resources[x].value+=st.outputs[x];break;
        case "require_stat":check(finish(s)[k]>=st.minimum,"stat_prerequisite");break;
        case "resolve":check(!s.quests.includes(k)&&!s.failed.includes(k),"quest_terminal");check(allowed(p.dynamics.objectives[k][st.outcome],s.flags),"objective_prerequisite");if(st.outcome==="success"){check(p.quests[k].every(x=>s.quests.includes(x)),"quest_prerequisite");s.quests.push(k);s.quests.sort();}else{s.failed.push(k);s.failed.sort();}break;
        default:throw "unsupported_operation";
      }
    }
    if(a.cooldown)setKey(s.cooldowns,aKey,endTime(s.minute,a.cooldown));s.revision++;
  };
  const publish=cue=>{
    let out=JSON.stringify(cue);if(out.length>12000)out=JSON.stringify({status:"unavailable",reason:"projection_limit"});
    const next=base+"\n\n"+A+"\n"+out+"\n"+B;
    if(next.length<=180000)context.character.scenario=next;
  };
  const unavailable=reason=>publish({status:"unavailable",reason:reason});
  const rows=chat.last_messages;
  const current=typeof chat.last_message==="string"?chat.last_message:"";
  const relevant=current.startsWith(prefix)||i>=0;
  if(!Array.isArray(rows)||rows.length>512||!rows.length){if(relevant)unavailable("history_unavailable");return;}
  const commands=[];
  for(const row of rows){
    if(!row||typeof row.message!=="string"||!row.message.startsWith(prefix))continue;
    if(row.is_bot===true)continue;
    if(row.is_bot!==false){unavailable("unknown_speaker");return;}
    commands.push(row.message);
  }
  if(!commands.length){if(relevant)unavailable("missing_anchor");return;}
  const last=rows[rows.length-1];if(!last||last.is_bot!==false||last.message!==current){unavailable("latest_mismatch");return;}
  if(commands[0]!==start||commands.length>129){unavailable("missing_anchor_or_limit");return;}
  let s=copy(p.initial);s.flags.sort();s.quests.sort();s.revision=0;s.draws=[];s.ticks=0;s.failed=p.dynamics.failed.slice().sort();s.positions=copy(p.dynamics.positions);s.next_due=Object.create(null);
  for(const k of Object.keys(p.dynamics.recurring))s.next_due[k]=p.dynamics.recurring[k].first;
  const seen=[];let status="initialized",reason=null;
  const re=/^([1-9][0-9]?):(0|[1-9][0-9]?):([a-z][a-z0-9_]{0,31})\]$/;
  for(const cmd of commands.slice(1)){
    const tail=cmd.slice(prefix.length),m=re.exec(tail);
    if(!m||m[0]!==tail||!has(p.actions,m[3])){unavailable("invalid_command");return;}
    const n=Number(m[1]),rev=Number(m[2]);if(n>64||rev>64||n>seen.length+1){unavailable("sequence_gap_or_limit");return;}
    if(n<=seen.length){if(seen[n-1]!==cmd){unavailable("conflicting_event");return;}status="replayed";reason=null;continue;}
    seen.push(cmd);const candidate=copy(s);
    try{transition(candidate,m[3],rev,"e"+n);s=candidate;status="committed";reason=null;}
    catch(e){if(typeof e!=="string"){unavailable("internal_error");return;}status="blocked";reason=e;}
  }
  const resources=Object.create(null);for(const k of Object.keys(s.resources))resources[k]=s.resources[k].value;
  const projection={status:status,reason:reason,revision:s.revision,minute:s.minute,resources:resources,flags:s.flags,quests:s.quests,failed:s.failed,effects:s.effects,effective:finish(s),deadlines:s.deadlines,overdue:Object.keys(s.deadlines).filter(k=>s.deadlines[k]<=s.minute).sort(),cooldowns:s.cooldowns,draws:s.draws};
  if(spatial){projection.location=s.location;projection.positions=s.positions;}publish(projection);
})();
'''
