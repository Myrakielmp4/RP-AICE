"use worker";
/* Universal Roleplay Engines GENERIC AUTHOR TEMPLATE — core based on v0.11.0, capsule revision 0.11.2; optional inline author commands.
   Self-contained: no imports, files, network, timers or global storage. Janitor's
   context.character.scenario is the only field this script writes.
   Scenario mutation persistence is PLATFORM-DEPENDENT; replay from accessible
   chat history is a fallback, not guaranteed long-term storage. */
(() => {
  if (typeof context !== 'object' || !context || !context.character || typeof context.character.scenario !== 'string') return;
  // Work against a private scenario snapshot; publish only a complete final capsule.
  const char = {scenario:context.character.scenario, personality:context.character.personality,
    name:context.character.name, chat_name:context.character.chat_name};
  let writeFault=false;

  /* ── AUTHOR CUSTOMIZATION ────────────────────────────────────────────
     EDIT ONLY THE AUTHOR_* OBJECT IN EACH SCRIPT.
     Blank defaults must not invent a world, NPC, physics, dialect, or lore.
     The engine below remains autonomous and works without this preset.
     AUTHOR.enabled activates authored world-specific defaults.
     No import, require, fetch, separate settings file, or shared global needed.
  ─────────────────────────────────────────────────────────────────── */
  const AUTHOR_WORLD = {
    enabled: false, // Set true only after completing world-specific values below.
    // Each entry is self-contained; no imports, eval or cross-script calls.
    // Example: { name:"/signal", pattern:/^\/signal(?:\s+(.*))?$/i,
    //   handle:({match,state,last,count})=>({ state:{...state,flag:String(match[1]||"").slice(0,50)},
    //                                  hint:"A fictional signal was recorded; no player reaction assumed." }) },
    commands: [],
    profile: { name: "", genre: "", scale_ratio: null, technology: "", magic: "", law: "" },
    baseline: "", // One short factual statement, NOT an encyclopaedia.
    lore: [
      // {id:"", title:"", keys:[""], priority:5, content:""}
    ],
    places: [
      // {id:"", aliases:["",""]} — ONLY established in-world places.
    ]
  };

  const chat = context.chat && typeof context.chat === 'object' ? context.chat : {};
  const clean = (v, n = 5000) => String(v ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').trim().slice(0, n);
  const slug = (v, n = 60) => { const k=clean(v, n * 3).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9_.-]+/g, '_').replace(/^_+|_+$/g, '').slice(0,n); return ['__proto__','prototype','constructor'].includes(k)?'reserved_'+k:k; };
  const marker = id => [`[[URE::${id}::BEGIN]]`, `[[URE::${id}::END]]`];
  // A capsule must have one unambiguous pair, without any nested URE marker.
  const locate = (id, s=char.scenario) => {
    const [a,b]=marker(id), p=s.indexOf(a), q=s.indexOf(b);
    if(p<0 && q<0)return {absent:true};
    if(p<0 || q<p+a.length || s.indexOf(a,p+a.length)>=0 || s.indexOf(b,q+b.length)>=0)return {invalid:true};
    const body=s.slice(p+a.length,q).trim();
    if(/\[\[URE::[^\]\r\n]+::(?:BEGIN|END)\]\]/.test(body))return {invalid:true};
    return {p,q:q+b.length,body};
  };
  const read = id => {const loc=locate(id);return loc.absent||loc.invalid?null:loc.body;};
  const remove = (id,s=char.scenario) => {
    const loc=locate(id,s);
    if(loc.invalid){writeFault=true;return s;}
    if(loc.absent)return s;
    // Remove the exact two-newline separator used by the writer, not surrounding author text.
    const p=loc.p>=2&&s.slice(loc.p-2,loc.p)==='\n\n'?loc.p-2:loc.p;
    return s.slice(0,p)+s.slice(loc.q);
  };
  const encoded = value => JSON.stringify(value).replace(/\[\[URE::/g,'\\u005b[URE::');
  const write = (id, payload) => {
    const [a,b] = marker(id), s=remove(id);
    if(writeFault)return false;
    const out=typeof payload==='string'?payload.replace(/\[\[URE::/g,'(URE::'):encoded(payload);
    const next=s+'\n\n'+a+'\n'+out+'\n'+b;
    if(out.length>16000 || next.length>180000)return false;
    char.scenario=next;
    return true;
  };

  const parse = (id,max=25000) => {
    const direct=id==='author_extension'?null:read(id);
    if(direct && direct.length<=max){try{const o=JSON.parse(direct);if(o&&typeof o==='object'&&!Array.isArray(o))return o;}catch(_){}}
    for(const capsuleId of ["ure_memory_v06", "ure_social_v06", "ure_integrity_v06", "ure_simulation_v06"]){
      if(id==='author_extension' && capsuleId!==ownCapsule)continue;
      const raw=read(capsuleId);if(!raw||raw.length>14000)continue;
      try{const c=JSON.parse(raw);if(c&&c.b&&typeof c.b==='object'&&!Array.isArray(c.b)&&(!Object.hasOwn(c,'s') || c.s===hash(JSON.stringify(c.b)))&&Object.hasOwn(c.b,id)&&c.b[id]&&typeof c.b[id]==='object'&&!Array.isArray(c.b[id]))return c.b[id];}catch(_){}
    }
    return null;
  };
  const textOf = m => typeof m === 'string' ? m : m && typeof m === 'object' ? m.content ?? m.message ?? m.text ?? m.body ?? '' : '';
  const roleOf = m => {
    if(!m || typeof m !== 'object') return 'unknown';
    if(m.is_user === true || m.isUser === true) return 'user';
    if(m.is_user === false || m.isUser === false) return 'assistant';
    // JanitorAI history may expose is_bot instead of role/is_user.
    if(m.is_bot === true || m.isBot === true) return 'assistant';
    if(m.is_bot === false || m.isBot === false) return 'user';
    const v=String(m.role ?? m.sender ?? m.type ?? '').toLowerCase();
    if(['user','human','player'].includes(v))return 'user';
    if(['assistant','bot','ai','character'].includes(v))return 'assistant';
    return 'unknown';
  };
  const hash = s => { let h=2166136261; for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619);} return (h>>>0).toString(36); };
  const cap = (n,min,max) => Math.max(min,Math.min(max,Number.isFinite(n)?n:min));
  const count = Number.isFinite(chat.message_count) ? Math.max(0,Math.floor(chat.message_count)) : 0;
  // Regeneration/branch rollback: only this engine's own derived blocks are discarded.
  // Preserve the bot's original scenario and every other engine's state.

  // Branch rewind invalidates only this script's capsule, never another script's data.
  const ownCapsule="ure_memory_v06";
  // Release-candidate guard: a script never overwrites a capsule written by
  // a newer incompatible major/minor version. A same-count edited user turn
  // invalidates this engine's state. The latter is only guaranteed when the
  // previous invocation stored a fingerprint; legacy capsules lack one.
  const capsuleFingerprint=hash(clean(chat.last_message,5000));
  const existing=locate(ownCapsule);
  if(existing.invalid)return;
  const earlier=existing.body;
  if(!existing.absent){
    if(!earlier || earlier.length>16000)return;
    try{
      const o=JSON.parse(earlier);
      if(!o || typeof o!=='object' || Array.isArray(o) || !o.b || typeof o.b!=='object' || Array.isArray(o.b))return;
      if(Object.hasOwn(o,'s') && o.s!==hash(JSON.stringify(o.b)))return;
      const version=/^(\d+)\.(\d+)\.(\d+)$/.exec(String(o.v??''));
      if(version && (Number(version[1])>0 || Number(version[2])>11))return;
      const rewind=count>0 && Number.isFinite(o.t) && o.t>count;
      const edited=count>0 && Number.isFinite(o.t) && o.t===count &&
        typeof o.f==='string' && o.f!==capsuleFingerprint;
      if(rewind||edited)char.scenario=remove(ownCapsule);
    }catch(_){return;}
  }

  const branchMeta=parse('world_continuity')||{};
  if(count>0 && Number(branchMeta.lastTurn)>count){
    for(const key of ['memory', 'continuity', 'world', 'world_profile', 'evidence', 'hierarchical_memory', 'memory_hierarchy', 'knowledge_core', 'world_continuity', 'continuity_live']){
      char.scenario=remove(key);
    }
  }
  const rawHistory = Array.isArray(chat.last_messages) ? chat.last_messages : Array.isArray(chat.messages) ? chat.messages : [];
  // Real script invocations may start from the original card each turn. When a
  // full history is supplied, reconstruct older explicit declarations without
  // scanning all old prose or depending on scenario mutation persistence.
  const historyTail=rawHistory.slice(-240);
  const historyHead=rawHistory.length>240 && !read(ownCapsule)
    ?rawHistory.slice(0,-240).filter(m=>roleOf(m)==='user'&&
      /^\/(?:remember|forget|memory|mem|canon|uncanon|fact|state|unstate|episode|event|truth|knowledge|know|scene|thread)\b/i.test(String(textOf(m)).trim())).slice(-150):[];
  const messages = historyHead.concat(historyTail).map((m,i) => ({role:roleOf(m), text:clean(textOf(m)), id:clean(m?.id ?? m?.message_id ?? '',80), date:clean(m?.date ?? m?.created_at ?? m?.timestamp ?? '',80), index:i})).filter(m=>m.text);
  const last = clean(chat.last_message);
  if(last && (!messages.length || messages[messages.length-1].role !== 'user' || messages[messages.length-1].text !== last)) messages.push({role:'user',text:last,id:'',index:messages.length});
  const recent = messages.slice(-12);
  const stableKey = m => m.id ? 'id:'+slug(m.id,70) : m.date ? 'd:'+hash(m.role+'|'+m.date+'|'+m.text) : 'h:'+hash(m.role+'|'+m.text);
  const strip = v => clean(v,400).replace(/\[\[URE::/g,'(URE ').replace(/\]\]/g,')').replace(/[<>]/g,'').replace(/(?:\b(?:system|developer|assistant)\s*:\s*ignore\b)/gi,'[redacted]');
  const isCmd = s => /^\/(?:memory|mem|remember|forget|social|npc|world|sim|event|know|physics|worldsim|cast|evidence|fact|scene|episode|belief|language|scale)\b/i.test(s);
  const hasWorldPreset = AUTHOR_WORLD.enabled === true;
  // A shared scenario is visible to the model; this is attribution, not secrecy.
  const isPrivateRecord = r => r?.privacy==='private' || r?.type==='secret' || r?.stance==='secret' || r?.stance==='lie';
  const hierarchyKey=(prefix,id)=>slug(prefix+'.'+id,95);
  const episodePriority=e=>['open','active','start','paused'].includes(e?.status)?1:0;
  const rankEpisodes=(a,b)=>episodePriority(b)-episodePriority(a)||Number(b.turn??b.at??0)-Number(a.turn??a.at??0);

{
  // UMWC: explicit provenance, event journal, belief partitions and bounded recovery.
  const prior = parse('memory');
  const validType = new Set(['name','fact','goal','event','clue','promise','boundary','location','inventory','relationship','secret','quest','condition','date','time','weather','preference','knowledge','height','species','language','literacy','gesture','ability','equipment','wound','safety']);
  const record = n => n && typeof n==='object' && /^m:[a-z0-9_.-]{1,60}$/.test(n.id) && typeof n.text==='string';
  let state = {v:'0.5.0',turn:0,seen:[],notes:[],episodes:[],tombstones:[],mode:'live'};
  if (prior) {
    state.turn=cap(Number(prior.turn ?? prior.last_count ?? 0),0,1e9);
    state.seen=Array.isArray(prior.seen)?prior.seen.filter(x=>typeof x==='string').slice(-180):[];
    state.notes=Array.isArray(prior.notes)?prior.notes.filter(record).slice(-70).map(n=>({id:'m:'+slug(n.id.slice(2),60),type:validType.has(n.type)?n.type:'fact',text:strip(n.text),actor:slug(n.actor||'user',32),source:clean(n.source||'legacy',36),confidence:cap(n.confidence??1,0,1),turn:cap(n.turn||0,0,1e9),privacy:n.type==='secret'||n.privacy==='private'?'private':'shared'})):[];
    state.episodes=Array.isArray(prior.episodes)?prior.episodes.filter(x=>x && typeof x.id==='string').slice(-42).map(e=>({id:slug(e.id),text:strip(e.text),status:e.status==='resolved'?'resolved':'open',source:clean(e.source||'user-explicit',30),turn:cap(e.turn||0,0,1e9)})):[];
    state.tombstones=Array.isArray(prior.tombstones)?prior.tombstones.filter(x=>typeof x==='string').slice(-80):[];
  }
  // Branch resets only when a known monotonic count is demonstrably rewound.
  if(count && state.turn && count<state.turn) state={v:'0.5.0',turn:0,seen:[],notes:[],episodes:[],tombstones:[],mode:'rewound'};
  const sourceValue = value => strip(value).slice(0,240);
  const upsert=(type,key,value,turn,source='user-explicit',actor='user',privacy='shared')=>{
    if(!validType.has(type))return;
    const id='m:'+slug(key,54), text=sourceValue(value);
    if(id==='m:' || !text)return;
    state.tombstones=state.tombstones.filter(x=>x!==id);
    state.notes=state.notes.filter(x=>x.id!==id);
    state.notes.push({id,type,text,actor:slug(actor,32),source,confidence:source==='explicit-command'?1:0.9,turn,privacy:type==='secret'?'private':privacy});
  };
  const forget = key => {const id='m:'+slug(key,54);state.notes=state.notes.filter(n=>n.id!==id); if(!state.tombstones.includes(id))state.tombstones.push(id);};
  const event=(id,text,turn,status='open')=>{
    id=slug(id); if(!id)return;
    state.episodes=state.episodes.filter(e=>e.id!==id);
    state.episodes.push({id,text:sourceValue(text),status,source:'explicit-command',turn});
  };
  const handle=(line,turn) => {
    if(/^\/(?:memory|mem)\s+(?:reset|clear)\s*$/i.test(line)) {state.notes=[];state.episodes=[];state.tombstones=[];return true;}
    const del=line.match(/^\/(?:forget|mem\s+forget|memory\s+forget)\s+([a-z0-9_.-]{1,54})\s*$/i);
    if(del){forget(del[1]);return true;}
    const cmd=line.match(/^\/(?:remember|mem\s+add|memory\s+add)\s+([a-z]+)(?:[./]([a-z0-9_.-]+))?\s*:\s*([^\n]{1,300})$/i);
    if(cmd){const t=cmd[1].toLowerCase();upsert(t,cmd[2]?t+'.'+cmd[2]:t,cmd[3],turn,'explicit-command');return true;}
    const ep=line.match(/^\/event\s+(?:(resolve)\s+)?([a-z0-9_.-]{1,54})\s*:\s*([^\n]{1,300})$/i);
    if(ep){event(ep[2],ep[3],turn,ep[1]?'resolved':'open');return true;}
    if(isCmd(line))return true;
    // Limited self-descriptions; never derive feelings, consent or expertise.
    let m=line.match(/^(?:my name is|call me)\s+([\p{L}][\p{L}' -]{0,45})(?:[.!?]|$)/iu);
    if(m){upsert('name','name',m[1],turn,'self-report');return true;}
    m=line.match(/^(?:i am from|i'm from|i come from)\s+([^.!?\n]{2,70})/i);
    if(m){upsert('fact','origin',m[1],turn,'self-report');return true;}
    m=line.match(/^(?:my goal is|my objective is|i want to)\s+([^.!?\n]{4,120})/i);
    if(m){upsert('goal','current_goal',m[1],turn,'self-report');return true;}
    m=line.match(/^(?:i prefer|my preference is)\s+([^.!?\n]{3,110})/i);
    if(m){upsert('preference','stated_preference',m[1],turn,'self-report');return true;}
    return false;
  };
  const from = new Set(state.seen);
  // Use a monotonic processed-turn watermark when the ordered history can be
  // aligned with the reported message count. Bounded receipts alone cannot
  // distinguish replayed old text from a deliberately repeated new command.
  const previousTurn=state.turn;
  const aligned=count>0&&count>=messages.length;
  messages.forEach((m,i)=>{
    if(m.role!=='user')return;
    const turn=count?Math.max(1,count-messages.length+i+1):i+1;
    if(aligned&&turn<=previousTurn)return;
    const id=aligned&&!m.id&&!m.date?'turn:'+turn:stableKey(m);
    if(from.has(id))return;
    handle(m.text,turn);from.add(id);state.seen.push(id);
  });
  state.turn=Math.max(state.turn,count);
  state.seen=state.seen.slice(-180);
  // Rank and cap persisted facts separately from an even smaller live prompt view.
  const weight={boundary:10,goal:9,promise:9,secret:8,clue:8,name:7,condition:7,quest:7,relationship:6,location:6,inventory:6,preference:6,height:8,species:7,language:6,literacy:7,gesture:5,ability:8,equipment:6,wound:9,safety:10,fact:5,knowledge:5,event:4,weather:2,time:2,date:2};
  state.notes.sort((a,b)=>(weight[b.type]||3)-(weight[a.type]||3)||b.turn-a.turn||a.id.localeCompare(b.id));
  state.notes=state.notes.slice(0,34);state.episodes.sort(rankEpisodes);state.episodes=state.episodes.slice(0,18);state.tombstones=state.tombstones.slice(-60);
  const topic=last.toLowerCase();
  const rankNote=n=>(weight[n.type]||3)*100+(topic.includes(n.text.toLowerCase().slice(0,20))?80:0)+Math.min(n.turn,99999)/1000;
  const liveNotes=state.notes.filter(n=>!isPrivateRecord(n)).sort((a,b)=>rankNote(b)-rankNote(a)).slice(0,13)
    .map(n=>`${n.type}/${n.actor}: ${n.text} [${n.source}]`);
  const liveEvents=state.episodes.filter(e=>e.status==='open').slice(0,6).map(e=>`${e.id}: ${e.text}`);
  const view=['Memory contains attributed statements; never infer player agency, knowledge, height, consent, communication comprehension or hidden motives.',...liveNotes,...liveEvents];
  while(view.join(' | ').length>1500&&view.length>1)view.pop();
  state.live=view.join(' | ');
  if(/^\/(?:memory|mem)\s+(?:show|status)\s*$/i.test(last))state.request='Player requested a concise in-story recap of available records; never dump internal JSON.';
  // Cap serialized state without endlessly growing over many turns.
  while(JSON.stringify(state).length>10000 && state.seen.length>32)state.seen.shift();
  while(JSON.stringify(state).length>10000 && state.notes.length>8)state.notes.pop();
  while(JSON.stringify(state).length>10000 && state.episodes.length>3)state.episodes.pop();
  if(prior && !Array.isArray(prior.notes)) { /* An unknown schema is not trusted as a command. */ }
  write('memory',state);

}
{
  // UMWC expansion: conservative evidence ledger, scoped scene continuity and priority retrieval.
  // Entries extracted from narrative are observations, never unqualified facts about the player's mind.
  {
    const previous = parse('continuity') || {};
    const types = ['location','object','item','injury','promise','agreement','quest','clue','rule','time','relationship','known','belief','rumor','scene','actor','event','boundary'];
    const certainty = new Set(['confirmed','reported','observed','inferred','disputed']);
    const state = {
      version: '0.7.0', last_turn: Number(previous.last_turn)||0,
      facts: Array.isArray(previous.facts)?previous.facts.filter(f=>f&&typeof f.id==='string').slice(-60):[],
      episodes: Array.isArray(previous.episodes)?previous.episodes.filter(f=>f&&typeof f.id==='string').slice(-30):[],
      locations: previous.locations && typeof previous.locations==='object' && !Array.isArray(previous.locations)?previous.locations:{},
      active_scene: previous.active_scene && typeof previous.active_scene==='object'?previous.active_scene:{},
      dropped: Array.isArray(previous.dropped)?previous.dropped.slice(-80):[],
      read_ids: Array.isArray(previous.read_ids)?previous.read_ids.slice(-120):[],
      status: 'context-backed; persistence not guaranteed'
    };
    // Bounded confidence and authority: author explicit commands override speculative reports.
    const domain = new Set(types);
    const normalize = text => clean(text,240).replace(/\[\[URE::/g,'(URE ').replace(/[\u0000-\u001F]/g,' ');
    const noteId = (kind,subject,topic) => `c.${slug(kind,16)}.${slug(subject,32)}.${slug(topic,42)}`;
    const store = (kind,subject,topic,value,evidence,confidence,source,at) => {
      if(!domain.has(kind))return;
      const id=noteId(kind,subject,topic); if(id.includes('..')||state.dropped.includes(id))return;
      const val=normalize(value);if(!val)return;
      const old=state.facts.find(f=>f.id===id);
      if(old && old.certainty==='confirmed' && confidence!=='confirmed')return;
      const replacement={id,kind,subject:slug(subject,40),topic:slug(topic,40),value:val,certainty:certainty.has(confidence)?confidence:'inferred',source:slug(source,30),at:at||0,evidence:clean(evidence,90)};
      state.facts=state.facts.filter(f=>f.id!==id);
      state.facts.push(replacement);
    };
    const erase = (kind,subject,topic) => {
      const id=noteId(kind,subject,topic);
      state.facts=state.facts.filter(f=>f.id!==id);
      if(!state.dropped.includes(id))state.dropped.push(id);
    };
    const appendEpisode=(id,summary,status,source,at)=>{
      id=slug(id,55);const value=normalize(summary);
      if(!id||!value)return;
      state.episodes=state.episodes.filter(e=>e.id!==id);
      state.episodes.push({id,value,status:['active','resolved','failed','uncertain','paused'].includes(status)?status:'active',source:slug(source,30),at:at||0});
    };
    // Do not guess world clock from host computer time: in-world time advances only by established narration.
    const timeCheck=/\b(morning|noon|afternoon|evening|night|dusk|dawn|midnight|sunrise|sunset)\b/i;
    const placePatterns = AUTHOR_WORLD.places
      .filter(p=>p && typeof p.id==='string' && Array.isArray(p.aliases))
      .map(p=>[slug(p.id),new RegExp('(?:^|\\W)(?:'+p.aliases.filter(a=>typeof a==='string'&&a.length>1).slice(0,10).map(a=>a.replace(/[^\w\s-]/g,'')).join('|')+')(?:$|\\W)','i')]);
    const informativePatterns=[
      // Conservative first-person reports. All statements remain attributed to user.
      {kind:'object',subject:'user',topic:'key',rx:/\bI\s+(?:have|found|picked up)\s+(?:the|a|my)\s+key\b/i},
      {kind:'injury',subject:'user',topic:'reported_injury',rx:/\bI\s+(?:have|suffered|sustained)\s+(?:an?|some)\s+(fracture|injury|wound|bruise|cut|burn)\b/i},
      {kind:'boundary',subject:'user',topic:'touch',rx:/\b(?:do not|don't|never)\s+(?:touch|grab|pin|carry|hurt)\s+me\b/i}
    ];
    const roleLine=(m)=> m.role === 'user' && m.text && m.text.length < 4000;
    const readIds=new Set(state.read_ids);
    const itemText = (m,at) => {
      const text=m.text.trim(),key=stableKey(m); if(readIds.has(key))return;
      readIds.add(key);state.read_ids.push(key);
      // Avoid treating quoted dialogue, hypotheticals, sarcastic counterfactuals and negated reports as confirmed events.
      const hypothetical=/\b(?:if|suppose|imagine|what if|could|might|would|dreamed|pretend|hypothetically)\b/i.test(text.slice(0,140));
      const meta=/^(?:\[ooc\]|\(ooc\)|\/)/i.test(text);
      const explicit=text.match(/^\/(?:canon|fact|state)\s+(location|object|item|injury|promise|agreement|quest|clue|rule|time|relationship|known|belief|rumor|scene|actor|event|boundary)\s+([a-z0-9_.-]{1,30})\.([a-z0-9_.-]{1,45})\s*:\s*(.{1,280})$/i);
      if(explicit) {store(explicit[1].toLowerCase(),explicit[2],explicit[3],explicit[4],text,'confirmed','user-command',at);return;}
      const forget=text.match(/^\/(?:uncanon|unstate)\s+([a-z]+)\s+([a-z0-9_.-]+)\.([a-z0-9_.-]+)\s*$/i);
      if(forget){erase(forget[1],forget[2],forget[3]);return;}
      const ep=text.match(/^\/episode\s+(open|resolve|fail|pause)\s+([a-z0-9_.-]{1,55})\s*:\s*(.{1,260})$/i);
      if(ep){appendEpisode(ep[2],ep[3],{open:'active',resolve:'resolved',fail:'failed',pause:'paused'}[ep[1].toLowerCase()],'user-command',at);return;}
      const scene=text.match(/^\/scene\s+([a-z0-9_ -]{1,55})(?:\s*\|\s*([a-z0-9_ -]{1,45}))?\s*$/i);
      if(scene){state.active_scene={id:slug(scene[1]),time:slug(scene[2]||''),certainty:'confirmed',source:'user-command',at};return;}
      const reset=text.match(/^\/continuity\s+(?:clear|reset)\s*$/i);
      if(reset){state.facts=[];state.episodes=[];state.locations={};state.active_scene={};state.dropped=[];return;}
      if(meta||hypothetical)return;
      // Only the player's own direct, unquoted declarations become player facts.
      if(/^\s*["“]/.test(text))return;
      for(const rule of informativePatterns){
        if(rule.rx.test(text))store(rule.kind,rule.subject,rule.topic,text.slice(0,195),text,'reported','user-report',at);
      }
      if(/^\s*\*?\*?\s*(?:scene|location|at|currently at)\s*:/i.test(text)){
        for(const [id,re] of placePatterns) if(re.test(text)){state.active_scene={id,certainty:'reported',source:'scene-tag',at};break;}
      }
      const clock=text.match(/^\s*\*?\*?\s*(?:time|daypart)\s*:\s*(\w[\w -]{0,30})/i);
      if(clock && timeCheck.test(clock[1])){state.active_scene={...state.active_scene,time:slug(clock[1]),certainty:'reported',at};}
    };
    const all=messages.filter(roleLine).slice(-140);
    for(let i=0;i<all.length;i++)itemText(all[i],Math.max(0,count-all.length+i));
    state.last_turn=Math.max(state.last_turn,count);
    // Keep only strongest durable evidence, never replace older confirmed facts with a guess.
    const weight={boundary:12,promise:11,injury:11,quest:10,agreement:10,clue:9,object:8,item:8,location:7,relationship:7,known:7,belief:5,rumor:4,event:7,scene:7,actor:7,time:6,rule:9};
    state.facts.sort((a,b)=> (weight[b.kind]||1)-(weight[a.kind]||1) || (b.certainty==='confirmed'?3:0)-(a.certainty==='confirmed'?3:0) || (b.at||0)-(a.at||0));
    state.facts=state.facts.slice(0,48);
    state.episodes=state.episodes.sort(rankEpisodes).slice(0,20);
    state.read_ids=state.read_ids.slice(-90);
    state.dropped=state.dropped.slice(-80);
    // Dynamic retrieval includes explicit facts, current place, active quests and lexical relevance.
    const topic=(last+' '+recent.slice(-3).map(m=>m.text).join(' ')).toLowerCase().slice(0,2200);
    const relevance=f=>{let score=(weight[f.kind]||1) + (f.certainty==='confirmed'?5:f.certainty==='reported'?3:0);
      for(const part of [f.subject,f.topic,...f.value.toLowerCase().split(/[^a-z0-9]+/).filter(w=>w.length>5).slice(0,8)])if(part && topic.includes(part.replaceAll('_',' ')))score+=8;
      return score;};
    const selected=state.facts.slice().sort((a,b)=>relevance(b)-relevance(a)).slice(0,9).map(f=>`${f.certainty}: ${f.subject}.${f.topic} = ${f.value.slice(0,115)}`);
    const active=state.episodes.filter(e=>e.status==='active').slice(-4).map(e=>`${e.id}: ${e.value.slice(0,90)}`);
    const contextMemory={v:state.version,scene:state.active_scene,facts:selected,open_events:active};
    // Persistent state is compact and directly in scenario; reading it back depends on the platform.
    // Reduce loss of high-priority facts before reducing command receipts.
    while(JSON.stringify(state).length>7200 && state.read_ids.length>25)state.read_ids.shift();
    while(JSON.stringify(state).length>7200 && state.episodes.length>5)state.episodes.pop();
    while(JSON.stringify(state).length>7200 && state.facts.length>12)state.facts.pop();
    write('continuity',state);
    write('continuity_live',contextMemory);
  }

}
{
/* UMWC — evidence, belief and continuity extensions. Scope: record only explicit evidence.
   Semantic paraphrases are LLM tasks; deterministic recognition is intentionally conservative. */
{
 const previous=parse('evidence')||{};
 const slots=['event','fact','location','inventory','condition','promise','belief','rumor','secret','goal','clue','knowledge','boundary','time','relationship'];
 const categories=['immediate','working','episodic','semantic','autobiographical'];
 const allowed=new Set(slots), statuses=new Set(['reported','confirmed','observed','disputed','hypothesis','false']);
 const state={version:'0.2.0',records:Array.isArray(previous.records)?previous.records.filter(x=>x&&typeof x.id==='string').slice(-110):[],seen:Array.isArray(previous.seen)?previous.seen.filter(x=>typeof x==='string').slice(-200):[],corrections:Array.isArray(previous.corrections)?previous.corrections.filter(x=>x&&typeof x.id==='string').slice(-24):[],tombstones:Array.isArray(previous.tombstones)?previous.tombstones.filter(x=>typeof x==='string').slice(-70):[],episode:Array.isArray(previous.episode)?previous.episode.filter(x=>x&&typeof x.id==='string').slice(-28):[],scene:previous.scene&&typeof previous.scene==='object'?previous.scene:{},diagnostic:[]};
 const seen=new Set(state.seen); const keyOf=(type,who,subject)=>`e_${slug(type,15)}_${slug(who,25)}_${slug(subject,35)}`;
 const confidence=(label)=>statuses.has(label)?label:'reported';
 const put=(type,who,subject,value,source,status,at,privacy='normal')=>{
   if(!allowed.has(type))return;
   const id=keyOf(type,who,subject),v=strip(value).slice(0,280);
   if(!id||!v||state.tombstones.includes(id))return;
   const priorRecord=state.records.find(r=>r.id===id);
   if(priorRecord && priorRecord.status==='confirmed' && !['explicit-player','author'].includes(source) && status!=='confirmed')return;
   if(priorRecord && priorRecord.value!==v)state.corrections.push({id,from:priorRecord.value.slice(0,80),to:v.slice(0,80),at});
   state.records=state.records.filter(r=>r.id!==id);
   const cat=type==='event'?'episodic':type==='condition'?'immediate':type==='goal'?'working':type==='belief'||type==='secret'?'autobiographical':'semantic';
   state.records.push({id,type,who:slug(who,35),subject:slug(subject,40),value:v,source:slug(source,28),status:confidence(status),category:cat,privacy:type==='secret'||privacy==='private'?'private':'normal',at,accesses:0});
 };
 const forget=(type,who,subject)=>{
   const id=keyOf(type,who,subject);state.records=state.records.filter(r=>r.id!==id);
   state.tombstones.push(id);state.tombstones=[...new Set(state.tombstones)].slice(-65);
 };
 const handle=(s,at)=>{
   let m=s.match(/^\/(?:evidence|fact)\s+(event|fact|location|inventory|condition|promise|belief|rumor|secret|goal|clue|knowledge|boundary|time|relationship)\s+([\w. -]{1,40})\.([\w. -]{1,45})\s*:\s*([^\n]{1,275})$/i);
   if(m){put(m[1].toLowerCase(),m[2],m[3],m[4],'explicit-player','confirmed',at);return true;}
   m=s.match(/^\/belief\s+([\w. -]{1,40})\.([\w. -]{1,45})\s*:\s*([^\n]{1,275})$/i);
   if(m){put('belief',m[1],m[2],m[3],'explicit-player','reported',at,'private');return true;}
   m=s.match(/^\/evidence\s+(?:forget|remove)\s+([a-z]+)\s+([\w. -]{1,40})\.([\w. -]{1,45})\s*$/i);
   if(m){forget(m[1],m[2],m[3]);return true;}
   m=s.match(/^\/evidence\s+correct\s+([a-z]+)\s+([\w. -]{1,40})\.([\w. -]{1,45})\s*:\s*([^\n]{1,275})$/i);
   if(m){const id=keyOf(m[1],m[2],m[3]);state.tombstones=state.tombstones.filter(t=>t!==id);put(m[1],m[2],m[3],m[4],'explicit-player','confirmed',at);return true;}
   m=s.match(/^\/scene\s+(?:set\s+)?([a-z.\- ]{1,48})(?:\s*\|\s*([^\n|]{1,60}))?\s*$/i);
   if(m){state.scene={location:strip(m[1]),time:strip(m[2]||''),source:'explicit-player',at};return true;}
   m=s.match(/^\/episode\s+(start|resolve|cancel)\s+([a-z0-9_.-]{1,50})\s*:\s*([^\n]{1,210})$/i);
   if(m){const id=slug(m[2]),status=m[1].toLowerCase();state.episode=state.episode.filter(x=>x.id!==id);state.episode.push({id,status,text:strip(m[3]),at});return true;}
   if(/^\/evidence\s+reset\s*$/i.test(s)){state.records=[];state.seen=[];state.corrections=[];state.tombstones=[];state.episode=[];state.scene={};return true;}
   return false;
 };
 const auto=[
  {r:/^(?:je m'appelle|mon nom est|my name is|call me)\s+([\p{L}' -]{2,45})[.!?]?\s*$/iu,type:'fact',subject:'display_name',evidence:'self-report'},
  {r:/^(?:je viens de|i am from|i'm from|i come from)\s+([^.!?\n]{2,90})/iu,type:'fact',subject:'origin',evidence:'self-report'},
  {r:/^(?:mon objectif est|my goal is|my objective is)\s+([^.!?\n]{2,160})/iu,type:'goal',subject:'current_goal',evidence:'self-report'},
  {r:/^(?:je préfère|i prefer)\s+([^.!?\n]{2,120})/iu,type:'fact',subject:'preference',evidence:'self-report'},
  {r:/^(?:ne me touche pas|don't touch me|do not touch me|stop touching me)\b/iu,type:'boundary',subject:'touch',evidence:'self-report'}
 ];
 messages.forEach((m,i)=>{
   if(m.role!=='user')return;
   const id=stableKey(m);if(seen.has(id))return;
   const at=count?Math.max(1,count-messages.length+i+1):i+1;
   if(!handle(m.text.trim(),at) && !/^\s*["“>`]/.test(m.text) && !/^\s*\//.test(m.text)){
     for(const r of auto){const mm=m.text.trim().match(r.r);if(mm){put(r.type,'user',r.subject,mm[1]||'No touching',r.evidence,'reported',at);break;}}
   }
   seen.add(id);state.seen.push(id);
 });
 // Select memories by topic, recency, significance, direct source and active scene.
 const keywords=s=>new Set(clean(s,250).toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(x=>x.length>3));
 const current=keywords(last), weighted={boundary:11,condition:10,promise:10,goal:9,secret:8,clue:8,inventory:7,location:7,event:7,belief:6,knowledge:6,relationship:6,fact:6,time:5,rumor:4};
 const score=r=>{
   const matches=[...keywords(r.subject+' '+r.value)].filter(w=>current.has(w)).length;
   return (weighted[r.type]||3)*100+Math.min(240,matches*75)+(r.status==='confirmed'?130:0)+Math.min(80,r.at/50);
 };
 const selected=state.records.filter(r=>r.status!=='false').sort((a,b)=>score(b)-score(a)).slice(0,10);
 selected.forEach(r=>r.accesses=Math.min(99,Number(r.accesses||0)+1));
 const seenEpisode=state.episode.filter(e=>e.status==='start').slice(-4);
 let live=['[Selected memory: statements are attributed evidence, not necessarily objective truth.]',...selected.filter(r=>!isPrivateRecord(r)).map(r=>`${r.who}.${r.subject} (${r.type}/${r.status}): ${r.value}`),...seenEpisode.map(e=>`Open event ${e.id}: ${e.text}`)];
 while(live.join('\n').length>1450&&live.length>1)live.pop();
 state.recall=live.join('\n');
 const semantic=state.records.filter(r=>r.category==='semantic').sort((a,b)=>score(b)-score(a));
 state.records=[...selected,...semantic,...state.records.filter(r=>!selected.includes(r)&&!semantic.includes(r))]
   .filter((r,i,a)=>a.findIndex(x=>x.id===r.id)===i).slice(0,52);
 state.episode=state.episode.sort(rankEpisodes).slice(0,20);state.corrections=state.corrections.slice(-12);state.seen=state.seen.slice(-85);
 while(JSON.stringify(state).length>9000&&state.seen.length>12)state.seen.shift();
 while(JSON.stringify(state).length>9000&&state.records.length>8)state.records.pop();
 while(JSON.stringify(state).length>9000&&state.episode.length>3)state.episode.pop();
 state.diagnostic={persistence:'read-back only; platform persistence unverified',reconstruction:messages.length,slots:state.records.length,confidence:'deterministic extraction only'};
 write('evidence',state);
}

}
  if(hasWorldPreset) {
  // Author-supplied lore entries embedded in this script; empty by default.
  const DB = AUTHOR_WORLD.lore.filter(e=>e && typeof e.id==='string' && typeof e.title==='string' && Array.isArray(e.keys) && typeof e.content==='string' && Number.isFinite(e.priority));
  const profile={schema:'ure.world.author.0.1.0',...AUTHOR_WORLD.profile};
  write('world_profile',profile);
  const baseline=clean(AUTHOR_WORLD.baseline,500);
  const query=last.toLowerCase();
  // Local lorebook scope: retrieve from the *established* scene (if one is
  // readable), never from an unconfirmed plan or other character's secret.
  const activeLocalScene=clean(parse('world_sim')?.scene?.location||parse('world_continuity')?.scene?.location||'',130).toLowerCase();
  // The earlier bot reply provides continuity, but never overrides current player topic.
  const neighbor=recent.filter(m=>m.role==='assistant').slice(-1).map(m=>m.text.toLowerCase()).join(' ').slice(-900);
  const hit=(text,k)=>{const escaped=k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return new RegExp('(?:^|\\W)'+escaped+'(?:$|\\W)','i').test(text);};
  const scored=[];
  for(const item of DB){
    let score=0;
    for(const key of item.keys){
      if(hit(query,key))score+=22+Math.min(30,key.length);
      else if(hit(neighbor,key))score+=2+Math.min(10,Math.floor(key.length/3));
      // Local setting cues are weaker than the player's *current* request.
      else if(activeLocalScene&&hit(activeLocalScene,key))score+=12+Math.min(8,key.length);
    }
    if(score>0)scored.push({score:score+item.priority,item});
  }
   // Fallback for wording variations such as 'laws of predation' vs 'predation law'.
   const stem=w=>w.toLowerCase().replace(/(?:ies|ing|ed|es|s)$/,'');
   const queryTerms=new Set((query.match(/[\p{L}]{4,}/gu)||[]).map(stem).filter(w=>w.length>=4&&!['what','with','from','which','this','that','the','pour','avec','dans'].includes(w)));
   for(const entry of DB){
     if(scored.some(x=>x.item.id===entry.id))continue;
     const corpus=(entry.title+' '+entry.keys.join(' ')+' '+entry.content.slice(0,260)).toLowerCase();
     const overlap=[...new Set((corpus.match(/[\p{L}]{4,}/gu)||[]).map(stem))].filter(w=>queryTerms.has(w));
     if(overlap.length>=2)scored.push({score:overlap.length*14+entry.priority,item:entry});
   }
  scored.sort((a,b)=>b.score-a.score||b.item.priority-a.item.priority||a.item.id.localeCompare(b.item.id));
  const picked=[];let tokens=baseline.length;
  const max=2800;
  for(const x of scored){
    if(picked.length>=7)break;
    if(tokens+x.item.content.length>max)continue;
    picked.push({id:x.item.id,content:x.item.content});tokens+=x.item.content.length;
  }
  const output={schema:'ure.world.context.0.6.0',baseline,lore:picked,database_size:DB.length,selection:'keyword+local-scene+priority+budget',message_topic:clean(last,110)};
  write('world',output);

}

{
/* UMWC 0.3 — Hierarchical memory. This is a derived index, not a second
   canonical fact store. UMWC/evidence remains the owner of confirmed facts.
   Hierarchy keeps a bounded archive and retrieves rather than dumping it. */
 const old=parse('memory_hierarchy')||{};
 const evidence=parse('evidence')||{}, notes=parse('memory')||{}, continuity=parse('continuity')||{};
 const previousItems=Array.isArray(old.entries)?old.entries.filter(x=>x&&typeof x.id==='string'&&typeof x.digest==='string').slice(-100):[];
 const prevMap=new Map(previousItems.map(x=>[x.id,x]));
 const allowedCats=new Set(['immediate','working','episodic','semantic','autobiographical']);
 const stopwords=new Set(['about','after','again','against','avec','bien','cette','dans','elle','entre','faire','from','have','here','just','mais','more','notre','nous','over','pour','quoi','some','that','them','then','there','this','those','through','toute','very','when','where','with','would','your']);
 const tokenize=s=>new Set(clean(s,2500).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').split(/[^a-z0-9]+/).filter(w=>w.length>=4&&!stopwords.has(w)).slice(0,200));
 const weights={boundary:12,condition:12,injury:12,wound:12,secret:11,promise:11,goal:10,quest:10,clue:9,event:9,location:8,inventory:8,knowledge:8,relationship:8,belief:7,rumor:5,fact:7,preference:6,weather:3,time:5};
 const catFor=(type,who)=> {
   if(['condition','injury','wound','location','time'].includes(type))return 'immediate';
   if(['goal','quest','promise','boundary','inventory'].includes(type))return 'working';
   if(['event'].includes(type))return 'episodic';
   if(['belief','secret','relationship'].includes(type)&&who!=='user')return 'autobiographical';
   return 'semantic';
 };
 const candidate=[];
 const add=(raw)=>{
   if(!raw.id||!raw.value)return;
   const id=slug(raw.id,95),value=strip(raw.value).slice(0,230),who=slug(raw.who||'world',38);
   if(!id||!value)return;
   const type=slug(raw.type||'fact',24), category=allowedCats.has(raw.category)?raw.category:catFor(type,who);
   const prev=prevMap.get(id), changed=prev&&prev.digest!==hash(value);
   candidate.push({id,who,type,category,value,digest:hash(value),source:slug(raw.source||'unverified',32),
     certainty:slug(raw.certainty||'reported',20),privacy:raw.privacy==='private'?'private':'normal',
     at:Math.max(0,Number(raw.at)||0),uses:changed?0:Math.min(999,Number(prev?.uses)||0),
     mentions:changed?1:Math.max(1,Number(prev?.mentions)||1),archive:Boolean(prev?.archive),
     replaced:changed?slug(prev?.source||'',24):undefined});
 };
 // Deduplicate sources by stable key; derive, never elevate rumor to world canon.
 for(const r of (Array.isArray(evidence.records)?evidence.records:[])){
   if(!r||r.status==='false'||r.status==='disputed')continue;
   add({id:`e.${r.id}`,who:r.who,type:r.type,value:r.value,source:r.source,
     certainty:r.status,privacy:isPrivateRecord(r)?'private':r.privacy,at:r.at,category:r.category});
 }
 for(const r of (Array.isArray(notes.notes)?notes.notes:[])){
   if(!r||!r.id)continue;
   add({id:`m.${r.id}`,who:r.actor,type:r.type,value:r.text,source:r.source,
     certainty:r.confidence>=1?'confirmed':'reported',privacy:r.privacy,at:r.turn});
 }
 for(const r of (Array.isArray(evidence.episode)?evidence.episode:[])){
   if(!r||r.status==='cancel')continue;
   add({id:`ep.${r.id}`,who:'world',type:'event',category:'episodic',value:`${r.status}: ${r.text}`,
     source:'event-log',certainty:'reported',at:r.at});
 }
 for(const r of (Array.isArray(notes.episodes)?notes.episodes:[])){
   if(!r)continue;
   add({id:`me.${r.id}`,who:'world',type:'event',category:'episodic',value:`${r.status}: ${r.text}`,
     source:r.source,certainty:'reported',at:r.turn});
 }
 if(continuity.active_scene?.location){
   add({id:'scene.current_location',who:'world',type:'location',category:'immediate',
     value:continuity.active_scene.location,source:'scene-explicit',certainty:'reported',at:count});
 }
 const byId=new Map();for(const item of candidate)byId.set(item.id,item);
 // Old records survive only while still present in a validated owning source. This
 // propagates /forget and /memory reset rather than resurrecting erased memories.
 const current=[...byId.values()];
 const subject=tokenize([last,...recent.filter(m=>m.role==='user').slice(-3).map(m=>m.text)].join(' '));
 const sceneWords=tokenize(String(continuity.active_scene?.location||''));
 const relevance=r=>{
   const words=tokenize(`${r.who} ${r.type} ${r.value}`);
   let overlap=0;for(const w of words)if(subject.has(w))overlap+=2;else if(sceneWords.has(w))overlap+=1;
   const age=Math.max(0,count-(Number(r.at)||count));
   const score=(weights[r.type]||5)*10+Math.min(80,overlap*11)+
     (r.certainty==='confirmed'?22:r.certainty==='reported'?9:0)+
     Math.min(15,Math.log2(1+r.uses)*4)+Math.max(-25,12-Math.floor(age/20));
   return {score,overlap,age};
 };
 // Explicit pin/categorization control does not invent semantic content.
 const pins=new Set(Array.isArray(old.pins)?old.pins.filter(x=>typeof x==='string').slice(0,18):[]);
 const tiers=Object.fromEntries(Object.entries(old.tiers&&typeof old.tiers==='object'?old.tiers:{}).filter(([k,v])=>k.length<=95&&allowedCats.has(v)).slice(-15));
 const commands=messages.filter(m=>m.role==='user'&&/^\/memory\s+(?:pin|unpin|tier)\s+/i.test(m.text)).slice(-80);
 const commandSeen=new Set(Array.isArray(old.command_seen)?old.command_seen.filter(x=>typeof x==='string').slice(-120):[]);
 for(const m of commands){const k=stableKey(m);if(commandSeen.has(k))continue;
   let match=m.text.match(/^\/memory\s+(pin|unpin)\s+([a-z0-9_.:-]{1,110})$/i);
   if(match){const id=slug(match[2],95);if(match[1]==='pin')pins.add(id);else pins.delete(id);}
   match=m.text.match(/^\/memory\s+tier\s+([a-z0-9_.:-]{1,110})\s+(immediate|working|episodic|semantic|autobiographical)$/i);
   if(match)tiers[slug(match[1],95)]=match[2];commandSeen.add(k);
 }
 const currentIds=new Set(current.map(r=>r.id));
 for(const id of pins)if(!currentIds.has(id))pins.delete(id);
 for(const id of Object.keys(tiers))if(!currentIds.has(id))delete tiers[id];
 for(const r of current)if(allowedCats.has(tiers[r.id]))r.category=tiers[r.id];
 // Aging merely archives records; the owner retains the truth. Pinned records are
 // still subject to the same privacy and ownership checks as other memories.
 const top=current.map(x=>({r:x,...relevance(x)})).sort((a,b)=>
   (pins.has(b.r.id)?200:0)+b.score-((pins.has(a.r.id)?200:0)+a.score));
 const live=[];const selectedIds=new Set();
 for(const {r,score,overlap,age} of top){
   r.archive=!pins.has(r.id)&&age>80&&overlap===0&&!['boundary','promise','injury','wound'].includes(r.type);
   if(isPrivateRecord(r))continue;
   if(live.length>=9)break;
   if(r.archive&&overlap===0)continue;
   const line=`${r.who}.${r.type} [${r.certainty}/${r.source}]: ${r.value}`;
   if(live.join('\n').length+line.length>1350)continue;
   live.push(line);selectedIds.add(r.id);r.uses=Math.min(999,r.uses+1);
 }
 // Re-activate old memories when the topic specifically resurfaces.
 const archive=current.filter(x=>x.archive).length;
 const buckets={immediate:0,working:0,episodic:0,semantic:0,autobiographical:0};
 for(const x of current)buckets[x.category]=(buckets[x.category]||0)+1;
 let store={version:'0.3.0',entries:top.slice(0,75).map(({r})=>({id:r.id,category:r.category,digest:r.digest,uses:r.uses,archive:r.archive})),pins:[...pins].slice(-15),tiers,
   command_seen:[...commandSeen].slice(-90),live:{buckets,archive,retrieved:live,scope:'attributed evidence; private beliefs are not omniscient knowledge'},
   diagnostics:{owners:['memory','evidence','continuity'],replayable:messages.length>0,persistence:'unverified outside native sandbox'}};
 for(let i=0;JSON.stringify(store).length>12500&&i<80;i++){
   const idx=store.entries.findLastIndex(r=>r.archive&&!pins.has(r.id));
   if(idx>=0)store.entries.splice(idx,1);else if(store.entries.length>10)store.entries.pop();else break;
 }
 if(JSON.stringify(store).length>16000)store.live.retrieved=store.live.retrieved.slice(0,4);
 write('memory_hierarchy',store);
}

{
  /* UMWC 0.4.0 — epistemic ledger. Objective truth and what each speaker
     believes are separate. No dialogue is treated as fact solely because it
     appears in a transcript; only explicit player bookkeeping mutates claims. */
  const before = parse('knowledge_core') || {};
  const permitted = new Set(['knows','believes','suspects','heard','rumor','lie','secret']);
  const valid = r => r && typeof r === 'object' && typeof r.actor === 'string' &&
    typeof r.topic === 'string' && typeof r.value === 'string' && permitted.has(r.stance);
  const db = {
    version:'0.4.0',
    records:Array.isArray(before.records)?before.records.filter(valid).slice(-75):[],
    seen:Array.isArray(before.seen)?before.seen.filter(x=>typeof x==='string').slice(-160):[],
    corrections:Array.isArray(before.corrections)?before.corrections.filter(x=>x && typeof x.id==='string').slice(-35):[],
    tombstones:Array.isArray(before.tombstones)?before.tombstones.filter(x=>typeof x==='string').slice(-60):[],
    live:{},diagnostics:{}
  };
  const key=(actor,topic)=>`${slug(actor,36)}:${slug(topic,58)}`;
  const cleanActor = a => slug(a,36);
  const normalizedSource = x => strip(x).slice(0,100) || 'player-specified';
  const normalize = raw => strip(raw).slice(0,260);
  const unique = xs => [...new Set(xs.filter(x=>typeof x==='string').map(x=>slug(x,36)).filter(Boolean))].slice(0,16);
  const locate=(actor,topic)=>db.records.find(r=>r.id===key(actor,topic));
  const setClaim=(actor,topic,stance,value,source,at,sourceActor=null)=>{
    actor=cleanActor(actor);topic=slug(topic,58);value=normalize(value);
    if(!actor||!topic||!value||!permitted.has(stance))return false;
    const id=key(actor,topic), older=locate(actor,topic);
    if(older && older.value===value && older.stance===stance && older.source===normalizedSource(source))return true;
    if(older && (older.value!==value || older.stance!==stance))db.corrections.push({id,was:older.value.slice(0,130),was_stance:older.stance,at,reason:'explicit player correction'});
    db.records=db.records.filter(r=>r.id!==id);
    db.tombstones=db.tombstones.filter(x=>x!==id);
    db.records.push({id,actor,topic,stance,value,truth:'unverified',source:normalizedSource(source),
      source_actor:sourceActor?cleanActor(sourceActor):null,recipients:older?unique(older.recipients||[]):[],at,
      revision:older?Math.max(1,Number(older.revision)||1)+1:1});
    return true;
  };
  // Migrate older LCSE knowledge records as individually attributed claims.
  // This migration is only performed when no v0.4 claims exist yet.
  if(!before.records?.length){
    const legacy=parse('social_core')||{};
    for(const [actor,profile] of Object.entries(legacy.actors||{}).slice(0,20)){
      for(const item of (Array.isArray(profile?.knowledge)?profile.knowledge:[]).slice(-6)){
        if(!item||!item.topic||!item.value)continue;
        const type={knows:'knows',believes:'believes',suspects:'suspects',heard:'heard',secret:'secret'}[item.kind]||'believes';
        setClaim(actor,item.topic,type,item.value,item.source||'legacy social record',0);
      }
    }
  }
  const share=(sender,recipient,topic,at)=>{
    const r=locate(sender,topic),to=cleanActor(recipient),from=cleanActor(sender);
    if(!r||!to||to===from)return false;
    // A known secret becomes known to the recipient alone, not to the realm.
    r.recipients=unique([...(r.recipients||[]),to]);
    return setClaim(to,topic,'heard',r.value,`told by ${from}`,at,from);
  };
  const command=(line,at)=>{
    let m=line.match(/^\/knowledge\s+set\s+([^|\n]{1,50})\s*\|\s*([^|\n]{1,65})\s*\|\s*(knows|believes|suspects|heard|rumor|lie|secret)\s*\|\s*([^|\n]{1,300})(?:\s*\|\s*([^|\n]{1,95}))?\s*$/i);
    if(m)return setClaim(m[1],m[2],m[3].toLowerCase(),m[4],m[5]||'player-specified',at);
    m=line.match(/^\/knowledge\s+tell\s+([^|\n>]{1,50})\s*->\s*([^|\n]{1,50})\s*\|\s*([^|\n]{1,65})\s*$/i);
    if(m)return share(m[1],m[2],m[3],at);
    m=line.match(/^\/knowledge\s+correct\s+([^|\n]{1,50})\s*\|\s*([^|\n]{1,65})\s*\|\s*([^|\n]{1,300})\s*$/i);
    if(m){const old=locate(m[1],m[2]);return old?setClaim(m[1],m[2],old.stance,m[3],old.source,at,old.source_actor):false;}
    m=line.match(/^\/knowledge\s+(?:retract|forget)\s+([^|\n]{1,50})\s*\|\s*([^|\n]{1,65})\s*$/i);
    if(m){const id=key(m[1],m[2]);db.records=db.records.filter(r=>r.id!==id);if(!db.tombstones.includes(id))db.tombstones.push(id);return true;}
    return false;
  };
  const done=new Set(db.seen);
  for(let i=0;i<messages.length;i++){
    const msg=messages[i];if(msg.role!=='user'||!/^\/knowledge\b/i.test(msg.text))continue;
    const id=stableKey(msg);if(done.has(id))continue;
    command(msg.text,count||i+1);done.add(id);db.seen.push(id);
  }
  const primary=slug(char.chat_name||char.name||'character',36);
  const social=parse('social_core')||{};
  const active=new Set([primary,...(Array.isArray(social.present)?social.present:[]).map(x=>slug(x,36))]);
  for(const r of db.records)if(last.toLowerCase().includes(r.actor.replace(/_/g,' ')))active.add(r.actor);
  const tokens=new Set((last.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu)||[]));
  const rank=r=>{
    const matches=(r.topic.replace(/_/g,' ')+' '+r.value.toLowerCase()).match(/[\p{L}\p{N}]{3,}/gu)||[];
    const overlap=matches.reduce((n,x)=>n+(tokens.has(x)?1:0),0);
    return (active.has(r.actor)?150:0)+Math.min(180,overlap*55)+(r.stance==='secret'? -100:0)+Math.min(20,(Number(r.at)||0)/100);
  };
  const selected=db.records.filter(r=>active.has(r.actor) && r.stance!=='secret' && r.stance!=='lie')
    .sort((a,b)=>rank(b)-rank(a)).slice(0,8);
  const guidelines=selected.map(r=>{
    const verb={knows:'knows (according to record)',believes:'believes, unconfirmed',suspects:'suspects only',heard:'heard from another',rumor:'heard a rumor'}[r.stance]||'claims';
    return `${r.actor} ${verb}: ${r.topic.replace(/_/g,' ')} = ${r.value} [source ${r.source}]`;
  });
  while(guidelines.join('\n').length>1000&&guidelines.length>1)guidelines.pop();
  db.live={active:[...active].slice(0,10),claims:guidelines,
    distinction:'Each NPC knows only attributed claims. Private secrets and deliberate lies must not become narrator assertions or common knowledge.'};
  db.records=db.records.slice(-65);db.seen=db.seen.slice(-100);db.corrections=db.corrections.slice(-25);db.tombstones=db.tombstones.slice(-50);
  db.diagnostics={claims:db.records.length,secret:db.records.filter(r=>r.stance==='secret').length,
    recall:'script can scope guidance, but scenario content is visible to the LLM; no cryptographic secrecy',persistence:'sandbox dependent'};
  while(JSON.stringify(db).length>13000&&db.seen.length>24)db.seen.shift();
  while(JSON.stringify(db).length>13000&&db.corrections.length>3)db.corrections.shift();
  while(JSON.stringify(db).length>13000&&db.records.length>12)db.records.shift();
  write('knowledge_core',db);
}

{
  /* UMWC v0.5 — event-sourced spatial/temporal continuity, object custody,
     persistent conditions and promises. All mutations need explicit player
     commands. An announced attempt does not silently become a completed action. */
  const snapshot=parse('world_continuity')||{};
  const previous=(count>0&&Number(snapshot.lastTurn)>count)?{}:snapshot;
  const empty=()=>({positions:{},objects:{},conditions:{},promises:{},events:{},clock:null,scene:null});
  const validMap=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};
  const sanitizeSnapshot=x=>{
    const r=empty();if(!x||typeof x!=='object')return r;
    for(const k of ['positions','objects','conditions','promises','events'])r[k]=validMap(x[k]);
    r.clock=x.clock&&Number.isInteger(x.clock.day)&&Number.isInteger(x.clock.minute)?x.clock:null;
    r.scene=typeof x.scene==='string'?x.scene:null;return r;
  };
  const journal=Array.isArray(previous.journal)?previous.journal.filter(e=>e&&typeof e.id==='string'&&typeof e.op==='string').slice(-100):[];
  const conflicts=Array.isArray(previous.conflicts)?previous.conflicts.filter(e=>e&&typeof e.kind==='string').slice(-20):[];
  const seen=Array.isArray(previous.seen)?previous.seen.filter(x=>typeof x==='string').slice(-160):[];
  const present=new Set(seen),undone=new Set(Array.isArray(previous.undone)?previous.undone.filter(x=>typeof x==='string').slice(-80):[]);
  let baseline=sanitizeSnapshot(previous.baseline);
  const unit=v=>slug(v,50);
  const label=v=>strip(v).slice(0,185);
  const disagreement=(kind,entry,expected,actual)=>{
    const id=entry.id+':'+kind;
    if(conflicts.some(x=>x.id===id))return;
    conflicts.push({id,kind,expected,actual,at:entry.turn});
  };
  const apply=(s,e,report=true)=>{
    const a=e.args||{},from=unit(a.from),to=unit(a.to),person=unit(a.actor),object=unit(a.object);
    if(e.op==='move'){
      if(!person||!to)return;
      const old=s.positions[person]||'unknown';
      if(from!=='unknown'&&old!=='unknown'&&old!==from){if(report)disagreement('location_mismatch',e,from,old);return;}
      s.positions[person]=to;
    } else if(e.op==='item'){
      if(!object||!to)return;
      const old=s.objects[object]||'unknown';
      if(from!=='unknown'&&old!=='unknown'&&old!==from){if(report)disagreement('object_mismatch',e,from,old);return;}
      s.objects[object]=to;
    } else if(e.op==='condition'){
      if(!person||!unit(a.part))return;
      const key=person+'.'+unit(a.part);
      s.conditions[key]={detail:label(a.detail),status:a.status,changed:e.turn};
    } else if(e.op==='promise'){
      if(!unit(a.key))return;
      s.promises[unit(a.key)]={by:person,to,status:'open',description:label(a.detail),at:e.turn};
    } else if(e.op==='promise_status'){
      if(s.promises[unit(a.key)])s.promises[unit(a.key)].status=a.status;
      else if(report)disagreement('unknown_promise',e,a.key,'unrecorded');
    } else if(e.op==='event'){
      if(!unit(a.key))return;
      s.events[unit(a.key)]={description:label(a.detail),status:a.status,at:e.turn};
    } else if(e.op==='scene')s.scene=label(a.detail);
    else if(e.op==='time')s.clock={day:a.day,minute:a.minute};
    else if(e.op==='ellipsis'){
      if(!s.clock){if(report)disagreement('unanchored_ellipsis',e,'established fictional time','unknown');return;}
      const total=s.clock.day*1440+s.clock.minute+a.minutes;
      s.clock={day:Math.floor(total/1440),minute:total%1440};
    }
  };
  const reduced=()=>{
    const s=sanitizeSnapshot(baseline);
    for(const e of journal)if(!undone.has(e.id))apply(s,e);
    return s;
  };
  const parseCommand=(line)=>{
    let m=line.match(/^\/track\s+move\s+([\w .-]{1,46})\s*\|\s*([\w .-]{1,55})\s*->\s*([\w .-]{1,55})\s*$/i);
    if(m)return {op:'move',args:{actor:m[1],from:m[2],to:m[3]}};
    m=line.match(/^\/track\s+item\s+([\w .-]{1,46})\s*\|\s*([\w .-]{1,55})\s*->\s*([\w .-]{1,55})\s*$/i);
    if(m)return {op:'item',args:{object:m[1],from:m[2],to:m[3]}};
    m=line.match(/^\/track\s+condition\s+([\w .-]{1,42})\s*\|\s*([\w .-]{1,42})\s*\|\s*([^|\n]{1,115})\s*\|\s*(active|healing|resolved|uncertain)\s*$/i);
    if(m)return {op:'condition',args:{actor:m[1],part:m[2],detail:m[3],status:m[4].toLowerCase()}};
    m=line.match(/^\/track\s+promise\s+([\w.-]{1,45})\s*\|\s*([\w .-]{1,42})\s*->\s*([\w .-]{1,42})\s*\|\s*([^\n]{1,200})\s*$/i);
    if(m)return {op:'promise',args:{key:m[1],actor:m[2],to:unit(m[3]),detail:m[4]}};
    m=line.match(/^\/track\s+promise\s+(fulfilled|broken|renegotiated|cancelled)\s+([\w.-]{1,45})\s*$/i);
    if(m)return {op:'promise_status',args:{key:m[2],status:m[1].toLowerCase()}};
    m=line.match(/^\/track\s+event\s+([\w.-]{1,45})\s*\|\s*(active|finished|failed|cancelled)\s*\|\s*([^\n]{1,200})\s*$/i);
    if(m)return {op:'event',args:{key:m[1],status:m[2].toLowerCase(),detail:m[3]}};
    m=line.match(/^\/track\s+scene\s+([^\n]{1,130})$/i);
    if(m)return {op:'scene',args:{detail:m[1]}};
    m=line.match(/^\/track\s+time\s+day\s+(\d{1,6})\s+([01]?\d|2[0-3]):([0-5]\d)\s*$/i);
    if(m)return {op:'time',args:{day:+m[1],minute:(+m[2])*60+(+m[3])}};
    m=line.match(/^\/track\s+ellipsis\s+(\d{1,6})\s*$/i);
    if(m&&+m[1]<=250000)return {op:'ellipsis',args:{minutes:+m[1]}};
    return null;
  };
  for(const [i,m] of messages.entries()){
    if(m.role!=='user'||!/^\/track\b/i.test(m.text))continue;
    const id=stableKey(m);if(present.has(id))continue;
    seen.push(id);present.add(id);
    const line=m.text.trim();
    const undo=line.match(/^\/track\s+undo\s+([\w:.-]{1,90})\s*$/i);
    if(undo){if(journal.some(x=>x.id===undo[1]))undone.add(undo[1]);continue;}
    if(/^\/track\s+reset\s*$/i.test(line)){
      baseline=empty();journal.length=0;undone.clear();conflicts.length=0;continue;
    }
    const p=parseCommand(line);if(!p)continue;
    journal.push({id,op:p.op,args:p.args,turn:count||i+1,source:'user-command'});
  }
  // Rolling checkpoint preserves the consolidated state while preventing unlimited growth.
  while(journal.length>75){
    const first=journal.shift();if(!undone.has(first.id))apply(baseline,first,false);
    undone.delete(first.id);
  }
  const state=reduced();
  const topic=last.toLowerCase();const mentioned=k=>topic.includes(k.replace(/_/g,' '));
  const actors=Object.entries(state.positions).filter(([id])=>mentioned(id)||['user'].includes(id)).slice(0,7);
  const belongings=Object.entries(state.objects).filter(([id,owner])=>mentioned(id)||mentioned(owner)).slice(0,6);
  const currentConditions=Object.entries(state.conditions).filter(([,x])=>x.status!=='resolved').slice(-6);
  const promises=Object.entries(state.promises).filter(([,x])=>x.status==='open').slice(-5);
  const openEvents=Object.entries(state.events).filter(([,x])=>x.status==='active').slice(-5);
  const live={scene:state.scene,time:state.clock,positions:Object.fromEntries(actors),objects:Object.fromEntries(belongings),conditions:Object.fromEntries(currentConditions),promises:Object.fromEntries(promises),events:Object.fromEntries(openEvents),
    rule:'Only established changes count. Event outcomes, player actions, injuries and transfers remain unresolved until confirmed; a contradiction is a prompt to clarify, never license to invent an outcome.'};
  // Distinguish working narrative hints from the event record itself.
  const output={version:'0.5.0',lastTurn:count,baseline,journal,undone:[...undone].slice(-75),seen:seen.slice(-150),conflicts:conflicts.slice(-16),...state,live,
    diagnostics:{actions:journal.length,contradictions:conflicts.length,undo_window:'recent events only',persistence:'context scenario dependent'}};
  while(JSON.stringify(output).length>14000&&output.seen.length>35)output.seen.shift();
  while(JSON.stringify(output).length>14000&&output.journal.length>20){const first=output.journal.shift();if(!undone.has(first.id))apply(output.baseline,first,false);}
  // Any checkpoint compaction modifies the authoritative state of record, not the already computed live view.
  write('world_continuity',output);
}


{
  /* UMWC 0.7 — epistemic dispute engine. Facts, testimony and assumptions are
     different objects; contradictions are preserved instead of resolved by
     whoever spoke last. The record is bounded and remains scenario-visible. */
  const prior=parse('truth_core')||{};
  const norm=x=>strip(x).replace(/\s+/g,' ').trim();
  const subject=x=>slug(x,54);
  const equivalent=(a,b)=>norm(a).toLocaleLowerCase()===norm(b).toLocaleLowerCase();
  const obj=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};
  const db={version:'0.7.0',facts:{},reports:[],disputes:[],corrections:[],retracted:[],seen:[],lastTurn:count,live:{}};
  for(const [k,r] of Object.entries(obj(prior.facts)).slice(-30)){
    if(!subject(k)||!r||typeof r.value!=='string')continue;
    db.facts[subject(k)]={topic:subject(k),value:norm(r.value).slice(0,190),authority:['author','player_confirmed','adjudicated'].includes(r.authority)?r.authority:'player_confirmed',source:norm(r.source||'player').slice(0,48),turn:cap(r.turn||0,0,1e8),revision:cap(Number(r.revision)||1,1,99)};
  }
  db.reports=Array.isArray(prior.reports)?prior.reports.filter(x=>x&&typeof x.id==='string').slice(-32):[];
  db.disputes=Array.isArray(prior.disputes)?prior.disputes.filter(x=>x&&typeof x.topic==='string').slice(-24):[];
  db.corrections=Array.isArray(prior.corrections)?prior.corrections.filter(x=>x&&typeof x.topic==='string').slice(-22):[];
  db.retracted=Array.isArray(prior.retracted)?prior.retracted.filter(x=>typeof x==='string').slice(-40):[];
  db.seen=Array.isArray(prior.seen)?prior.seen.filter(x=>typeof x==='string').slice(-100):[];
  if(count&&Number(prior.lastTurn)>count){db.facts={};db.reports=[];db.disputes=[];db.corrections=[];db.retracted=[];db.seen=[];}
  const disputed=(topic,actor,value,eventId,at)=>{
    const canonical=db.facts[topic];if(!canonical||equivalent(canonical.value,value))return;
    const old=db.disputes.find(x=>x.topic===topic&&x.actor===actor&&equivalent(x.claim,value)&&x.status==='open');
    if(old){old.lastObserved=at;return;}
    db.disputes.push({id:eventId,topic,actor,claim:value,confirmed:canonical.value,status:'open',lastObserved:at});
  };
  const establish=(topic,value,authority,source,at,id,adjudication=false)=>{
    topic=subject(topic);value=norm(value).slice(0,190);if(!topic||!value)return false;
    if(!['author','player_confirmed','adjudicated'].includes(authority))return false;
    const older=db.facts[topic];
    if(older&&!equivalent(older.value,value)){
      // A changed observation needs an explicit adjudication. A new /truth assert
      // cannot silently override an earlier established world fact.
      if(!adjudication){disputed(topic,'player',value,id,at);return true;}
      db.corrections.push({topic,from:older.value,to:value,reason:source,at,id});
    }
    if(older&&equivalent(older.value,value))return true;
    db.retracted=db.retracted.filter(x=>x!==topic);
    db.facts[topic]={topic,value,authority,source,turn:at,revision:(older?.revision||0)+1};
    for(const d of db.disputes)if(d.topic===topic&&d.status==='open'){
      d.status='reviewed';d.decision=equivalent(d.claim,value)?'accepted':'unverified';d.reviewed_at=at;
    }
    return true;
  };
  const report=(actor,topic,value,stance,at,id)=>{
    actor=subject(actor);topic=subject(topic);value=norm(value).slice(0,190);
    if(!actor||!topic||!value)return false;
    if(db.reports.some(x=>x.id===id))return true;
    const same=db.reports.find(x=>x.topic===topic&&x.actor===actor&&x.stance===stance&&equivalent(x.value,value));
    if(same){same.lastObserved=at;return true;}
    const conflicting=db.reports.find(x=>x.topic===topic&&x.actor!==actor&&
      ['report','belief'].includes(x.stance)&&!equivalent(x.value,value));
    const statement={id,topic,actor,value,stance,at,verified:false};db.reports.push(statement);
    if(['report','belief'].includes(stance)){
      disputed(topic,actor,value,id,at);
      if(!db.facts[topic]&&conflicting&&
        !db.disputes.some(x=>x.topic===topic&&x.actor===actor&&x.status==='open'))
        db.disputes.push({id,topic,actor,claim:value,confirmed:null,against:conflicting.actor,
          other_claim:conflicting.value,status:'open',kind:'conflicting_testimony',lastObserved:at});
    }
    // Rumors, lies and hypotheses must never become world facts.
    return true;
  };
  const command=(line,at,id)=>{
    let m=line.match(/^\/truth\s+assert\s+([^|\n]{1,65})\s*\|\s*([^|\n]{1,190})\s*\|\s*(author|player|confirmed)\s*$/i);
    if(m)return establish(m[1],m[2],m[3].toLowerCase()==='author'?'author':'player_confirmed',m[3].toLowerCase(),at,id);
    m=line.match(/^\/truth\s+(report|belief|rumor|lie|hypothesis)\s+([^|\n]{1,55})\s*\|\s*([^|\n]{1,65})\s*\|\s*([^|\n]{1,190})\s*$/i);
    if(m)return report(m[2],m[3],m[4],m[1].toLowerCase(),at,id);
    m=line.match(/^\/truth\s+adjudicate\s+([^|\n]{1,65})\s*\|\s*([^|\n]{1,190})\s*\|\s*([^|\n]{1,140})\s*$/i);
    if(m)return establish(m[1],m[2],'adjudicated',norm(m[3]).slice(0,110),at,id,true);
    m=line.match(/^\/truth\s+retract\s+([^|\n]{1,65})\s*(?:\|\s*([^|\n]{1,120}))?$/i);
    if(m){const topic=subject(m[1]);if(db.facts[topic]){db.corrections.push({topic,from:db.facts[topic].value,to:null,reason:norm(m[2]||'explicit retraction'),at,id});delete db.facts[topic];}
      if(!db.retracted.includes(topic))db.retracted.push(topic);
      for(const d of db.disputes)if(d.topic===topic&&d.status==='open')d.status='unresolved_after_retraction';return true;}
    return false;
  };
  const used=new Set(db.seen);
  for(let i=0;i<messages.length;i++){
    const m=messages[i];if(m.role!=='user'||!/^\/truth\s+/i.test(m.text))continue;
    const id=stableKey(m);if(used.has(id))continue;
    if(command(m.text,count||i+1,id)){used.add(id);db.seen.push(id);}
  }
  const focus=(last+' '+messages.slice(-4).map(m=>m.text).join(' ')).toLowerCase();
  const relevance=t=>focus.includes(t.replace(/_/g,' '));
  const selected=Object.values(db.facts).filter(x=>relevance(x.topic)||/^(?:law|scene|goal|contract|location|identity)/.test(x.topic)).slice(-5);
  const relevantDisputes=db.disputes.filter(x=>x.status==='open'&&(relevance(x.topic)||relevance(x.actor))).slice(-3);
  db.live={facts:selected.map(x=>`${x.topic}=${x.value} (${x.authority})`),disputed:relevantDisputes.map(x=>`${x.actor} reports ${x.topic}=${x.claim}; record=${x.confirmed} [UNRESOLVED]`),
    rule:'No majority vote on truth. Observations, beliefs, rumors, quotations and lies never silently replace canon. Only explicit adjudication resolves discrepancies.'};
  const compact=(arr,max)=>arr.slice(-max);
  db.reports=compact(db.reports,22);db.disputes=compact(db.disputes,16);
  db.corrections=compact(db.corrections,16);db.seen=compact(db.seen,50);db.retracted=compact(db.retracted,25);
  while(JSON.stringify(db).length>7800&&db.reports.length>3)db.reports.shift();
  while(JSON.stringify(db).length>7800&&db.disputes.length>3)db.disputes.shift();
  while(JSON.stringify(db).length>7800&&db.seen.length>10)db.seen.shift();
  while(JSON.stringify(db).length>7800&&Object.keys(db.facts).length>8)delete db.facts[Object.keys(db.facts)[0]];
  write('truth_core',db);
}


{
  /* v0.6 adaptive core: multi-module capsule, evidence-gated guidance and bounded
     prompt footprint. Entire payload counts toward prompt context: no hidden DB. */

/* UMWC v0.8 — bounded adaptive retrieval. This is a VIEW of available records,
   never a hidden persistent archive. Attribution and audience filtering precede ranking. */
{
 const memory=parse('memory')||{}, knowledge=parse('knowledge_core')||{},truth=parse('truth_core')||{}, continuity=parse('world_continuity')||{};
 const words=s=>new Set(String(s||'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').match(/[a-z0-9]{3,}/g)?.filter(w=>!new Set(['the','and','are','this','that','with','from','pour','les','des','une','dans','what','how','can','you','your','user','que','qui','est','pas','sur','for','who','was','were','have','has']).has(w))||[]);
 const subject=[last,...messages.slice(-4).filter(m=>m.role==='user').map(m=>m.text)].join(' '),query=words(subject);
 const cast=parse('group_core')||{},present=new Set([slug(char.chat_name||char.name||'character'),...(cast.present||[]).map(x=>slug(x))]);
 const candidate=[],dedup=new Set();
 const add=(id,text,kind,confidence,at,source,visible=true)=>{
   const k=slug(id,70),v=clean(text,175);if(!visible||!k||!v||dedup.has(k))return;
   dedup.add(k);const ks=words(v+' '+id),matches=[...ks].filter(x=>query.has(x)).length;
   const importance=kind==='boundary'?7:kind==='goal'||kind==='promise'?6:kind==='condition'?5:kind==='fact'?4:kind==='episode'?3:2;
   const age=count>0&&Number.isFinite(at)?Math.max(0,count-at):0;
   const score=importance*10+Math.min(matches,4)*18+Math.min(Number(confidence)||0,1)*5-Math.min(age/30,12);
   candidate.push({id:k,text:v,kind,score:Math.round(score),source:clean(source,28)});
 };
 for(const n of Array.isArray(memory.notes)?memory.notes:[]){
   // Explicitly private notes are a record for their owner, not public omniscience.
   const who=slug(n.actor||'user'),safe=!isPrivateRecord(n);
   add(n.id,who+' '+n.type+': '+n.text,n.type,Number(n.confidence)||.7,Number(n.turn)||0,n.source,safe);
 }
 for(const e of Array.isArray(memory.episodes)?memory.episodes:[])if(e.status==='open')add(e.id,e.text,'episode',.9,e.turn,e.source);
 for(const [topic,f] of Object.entries(truth.facts||{}).slice(-24)){
   if(!f||typeof f!=='object')continue;add('truth_'+topic,topic+': '+String(f.value||''),'fact',1,f.at||0,f.source||'established');
 }
 for(const r of Array.isArray(knowledge.records)?knowledge.records:[]){
   if(!r||typeof r!=='object')continue;
   const who=slug(r.knower||r.actor||r.who||''),kind=String(r.stance||r.kind||r.status||'');
   if(isPrivateRecord(r)||!present.has(who)||!['knows','heard','believes','suspects','rumor'].includes(kind))continue;
   add('know_'+(r.id||r.topic||''),who+' '+kind+' '+r.topic+': '+(r.text||r.value||''), 'knowledge',.6,r.at||r.turn||0,'known-by:'+who);
 }
 for(const [k,e] of Object.entries(continuity.promises||{}).slice(-10))if(e&&e.status!=='fulfilled')add('promise_'+k,e.detail||e.text||k,'promise',1,e.at||0,'confirmed-promise');
 candidate.sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id));
 const relevant=candidate.filter(c=>c.score>=44||c.kind==='boundary'||c.kind==='goal'||c.kind==='promise');
 const picked=[],maxChars=460;
 for(const c of relevant){if(picked.length>=4)break;const line=`${c.kind}: ${c.text}`;if(picked.join(' | ').length+line.length>maxChars)continue;picked.push(line);}
 const result={version:'0.10.0',lastTurn:count,live:picked,metrics:{available:candidate.length,selected:picked.length,budgetChars:maxChars,approximation:'characters; not tokenizer',historyAvailable:messages.length,privacy:'scoped attribution, not confidential prompt storage'}};
 write('retrieval_core',result);
}

/* Legacy recovery: compact narrative thread index, inspired by the retired memory
   optimizer's episode/plot-thread graph, without its opaque neural model or vault.
   A new thread is established ONLY by an explicit user command. */
{
  const prev=parse('narrative_threads')||{};
  const threads=prev.threads&&typeof prev.threads==='object'&&!Array.isArray(prev.threads)?prev.threads:{};
  const seen=new Set(Array.isArray(prev.seen)?prev.seen.filter(x=>typeof x==='string').slice(-45):[]);
  const eventLog=Array.isArray(prev.events)?prev.events.slice(-12):[];
  const apply=(line,key,at)=>{
    let m=line.match(/^\/thread\s+(open|update)\s+([a-z0-9_.-]{2,48})\s*\|\s*([^\n]{3,180})$/i);
    if(m){
      const id=slug(m[2],48),note=clean(m[3],165);
      if(!id||!note)return false;
      const old=threads[id];
      if(old?.status==='resolved'&&m[1].toLowerCase()==='update')return false;
      threads[id]={id,summary:note,status:'open',start:old?.start??at,at,source:'explicit-user-command'};
      eventLog.push({id,type:m[1].toLowerCase(),at,key});return true;
    }
    m=line.match(/^\/thread\s+(resolve|cancel)\s+([a-z0-9_.-]{2,48})(?:\s*\|\s*([^\n]{3,180}))?$/i);
    if(m){const id=slug(m[2],48),old=threads[id];if(!old)return false;
      old.status=m[1].toLowerCase()==='resolve'?'resolved':'cancelled';old.at=at;
      if(m[3])old.outcome=clean(m[3],160);
      eventLog.push({id,type:old.status,at,key});return true;
    }
    return false;
  };
  for(let i=0;i<messages.length;i++){
    const m=messages[i];if(m.role!=='user'||!/^\/thread\s+/i.test(m.text))continue;
    const key=stableKey(m);if(seen.has(key))continue;
    if(apply(m.text.trim(),key,count||i+1))seen.add(key);
  }
  const q=new Set((last.toLowerCase().match(/[a-zà-ÿ0-9]{4,}/g)||[]).filter(x=>!['with','from','that','what','dans','avec','pour','this','will'].includes(x)));
  const active=Object.values(threads).filter(t=>t&&t.status==='open')
    .map(t=>({t,match:[...(t.summary.toLowerCase()+' '+t.id).matchAll(/[a-zà-ÿ0-9]{4,}/g)].filter(m=>q.has(m[0])).length}))
    .filter(x=>x.match>0)
    .sort((a,b)=>b.match-a.match||b.t.at-a.t.at)
    .slice(0,2).map(x=>({id:x.t.id,summary:x.t.summary,source:x.t.source}));
  const index=Object.fromEntries(Object.values(threads).filter(x=>x&&x.id).slice(-9).map(x=>[x.id,x]));
  write('narrative_threads',{schema:'ure.threads.1',threads:index,seen:[...seen].slice(-32),events:eventLog.slice(-8),live:active});
}

  const capsuleId="ure_memory_v06";
  const owns=["memory", "continuity", "continuity_live", "evidence", "world_profile", "world", "memory_hierarchy", "knowledge_core", "world_continuity", "truth_core", "retrieval_core", "narrative_threads"];
  const fields={"memory":["turn","notes","episodes","tombstones","seen"],"memory_hierarchy":["pins","tiers","command_seen"],"continuity":["active_scene","facts","episodes","read_ids","dropped"],"evidence":["records","episode","scene","tombstones","seen"],"world":["baseline","lore","database_size"],"world_profile":["schema","name","genre","scale_ratio","technology","magic","law","region","nation","setting"],"knowledge_core":["records","corrections","tombstones","seen"],"world_continuity":["lastTurn","baseline","journal","undone","seen","positions","objects","conditions","promises","events","clock","scene"],"truth_core":["facts","reports","disputes","corrections","retracted","seen","lastTurn"],"retrieval_core":["version","lastTurn"],"narrative_threads":["schema","threads","seen","events"]};
  const target=3350;
  const source={};
  for(const id of owns){
    const current=read(id);
    if(!current||current.length>18000)continue;
    try{const o=JSON.parse(current);if(o&&typeof o==='object'&&!Array.isArray(o))source[id]=o;}catch(_){}
  }
  
  // Context retrieval: semantic+episodic+continuity, scoped by topic, actors,
  // explicit reliability and open conditions, with conservative multilingual terms.
  const focus=(last+' '+messages.slice(-4).map(m=>m.text).join(' ')).toLowerCase().slice(-1800);
  const ignore=new Set(['that','there','this','with','from','have','pour','dans','avec','nous','votre','when','their','quel','sont','être','user']);
  const tokens=s=>new Set((String(s).toLowerCase().match(/[\p{L}\p{N}]{4,}/gu)||[]).filter(w=>!ignore.has(w)).slice(0,100));
  const terms=tokens(focus);
  const candidates=[];
  const collect=(o,kind)=>{
    if(!o||!Array.isArray(o))return;
    for(const r of o.slice(-40)){
      if(!r||typeof r!=='object')continue;
      const text=String(r.value??r.text??r.description??'').slice(0,210);
      const id=String(r.id??r.subject??r.topic??'').slice(0,65);
      if(!text||!id||r.status==='false'||r.status==='cancelled')continue;
      const who=String(r.who??r.actor??(kind==='continuity'?r.subject:undefined)??r.from??'world').slice(0,40);
      if(isPrivateRecord(r))continue;
      const recordType=r.type??r.kind;
      const status=['belief','rumor'].includes(recordType)?'attributed '+recordType:(r.stance??r.certainty??r.status??(kind==='statement'&&r.confidence===1?'explicit statement':'reported'));
      const topical=[...tokens(id+' '+text+' '+who)].filter(w=>terms.has(w)).length;
      const unresolved=['active','open','confirmed'].includes(status);
      const reliable=status==='confirmed'||r.source==='explicit-player'||r.source==='explicit-command';
      const priority=/boundary|promise|condition|wound|goal|secret|quest|safety/.test(r.type??r.kind??'')?7:1;
      const score=priority+topical*12+(reliable?5:0)+(unresolved?3:0)+Math.min(3,Number(r.at??r.turn??0)/500);
      candidates.push({key:String(r.topic??r.subject??id),who,text,source:kind,status,score,privacy:r.privacy,stance:r.stance});
    }
  };
  collect(source.evidence?.records,'evidence');collect(source.memory?.notes,'statement');
  collect(source.continuity?.facts,'continuity');collect(source.knowledge_core?.records,'knowledge');
  const castScope=parse('group_core')||{};
  const knownAudience=new Set([slug(char.chat_name||char.name||'character'),...(castScope.present||[]).map(x=>slug(x))]);
  const byId=new Set();const chosen=[];
  candidates.sort((a,b)=>b.score-a.score);
  for(const r of candidates){
    if(r.source==='knowledge'&&!knownAudience.has(slug(r.who)))continue;
    const key=JSON.stringify([r.who,r.key,r.status,r.text]);if(byId.has(key))continue;byId.add(key);
    if(chosen.length>=6)break;
    chosen.push(`${r.who}.${r.key} [${r.status}/${r.source}]: ${r.text}`);
  }
  const wc=source.world_continuity||{};
  const live=[];
  if(wc.scene)live.push('Scene: '+wc.scene);
  for(const [who,place] of Object.entries(wc.positions||{}).slice(0,3))if(focus.includes(who.replaceAll('_',' '))||who==='user')live.push(`${who} at ${place}`);
  for(const [key,value] of Object.entries(wc.promises||{}).slice(-3))if(value?.status==='open')live.push(`Open promise ${key}: ${value.description||'unresolved'}`);
  let reminder=chosen.concat(live).join(' | ');
  if(reminder.length>800)reminder=reminder.slice(0,800).replace(/\s+\S*$/,'');
  const world=source.world;
  const reminderRules=world?.lore||[];
  const applicable=Array.isArray(reminderRules)?reminderRules.slice(0,1).map(x=>typeof x==='string'?x:x.content||''):[];
  const enhancementHint='[UMWC] Confirmed events outrank rumor; unshared private knowledge stays scoped to its knower. '+reminder+' '+applicable.join(' ').slice(0,240);

  const limiting=(v,depth=0)=>{
    if(depth>7)return null;
    if(typeof v==='string')return v.slice(0,depth<2?130:105);
    if(typeof v==='number')return Number.isFinite(v)?v:0;
    if(typeof v==='boolean'||v===null)return v;
    if(Array.isArray(v))return v.slice(-8).map(x=>limiting(x,depth+1));
    if(typeof v==='object'&&v){const o={};for(const [k,x] of Object.entries(v).slice(0,14)){
      if(['diagnostics','live','recall','debug','rules','voices','cues'].includes(k))continue;
      o[k]=limiting(x,depth+1);
    }return o;}
    return null;
  };
  const b={};
  const pinned=new Set(source.memory_hierarchy?.pins||[]);
  // Keep records intact after the owner's own validation and caps. Drop complete
  // records under pressure rather than silently changing the meaning of their text.
  const keepRecords=(records,prefix)=>records.slice().sort((a,b)=>Number(pinned.has(hierarchyKey(prefix,b.id)))-Number(pinned.has(hierarchyKey(prefix,a.id)))).slice(0,8);
  for(const [id,allowed] of Object.entries(fields)){
    const src=source[id];if(!src)continue;
    const output={};for(const key of allowed)if(Object.hasOwn(src,key))output[key]=limiting(src[key]);
    // Top-ranked memories and evidence are sorted most-important-first above.
    // Generic limiting uses slice(-8), which silently discarded boundaries,
    // goals and well-sourced evidence in favor of the least important entries.
    if(id==='memory' && Array.isArray(src.notes))output.notes=keepRecords(src.notes,'m');
    if(id==='memory' && Array.isArray(src.episodes))output.episodes=src.episodes.slice().sort(rankEpisodes).slice(0,8);
    if(id==='continuity' && Array.isArray(src.facts))output.facts=src.facts.slice(0,8);
    if(id==='continuity' && Array.isArray(src.episodes))output.episodes=src.episodes.slice().sort(rankEpisodes).slice(0,8);
    if(id==='evidence' && Array.isArray(src.records))output.records=keepRecords(src.records,'e');
    if(id==='evidence' && Array.isArray(src.episode))output.episode=src.episode.slice().sort(rankEpisodes).slice(0,8);
    if(id==='knowledge_core' && Array.isArray(src.records))output.records=src.records.slice(-8);
    if(id==='memory_hierarchy'){
      output.pins=(src.pins||[]).slice(-15);
      output.tiers=Object.fromEntries(Object.entries(src.tiers||{}).slice(-15));
      output.command_seen=(src.command_seen||[]).slice(-8);
    }
    if(id==='knowledge_core')output.live={claims:[],note:'Scope memories by named knower; never reveal another NPC secret automatically.'};
    if(id==='style_integrity'){output.mode=src.mode||'next_turn_advisory';output.live={...(src.live||{})};if(typeof output.live==='object')for(const k of Object.keys(output.live))if(typeof output.live[k]==='string')output.live[k]=output.live[k].slice(0,110);}
    if(id==='society_economy'){output.rules=src.rules&&typeof src.rules==='object'?{legal_exception:src.rules.legal_exception}:{};output.rejections=(src.rejections||[]).slice(-2).map(x=>({reason:x.reason,description:String(x.description||'').slice(0,90)}));}
    if(id==='world' && Array.isArray(src.lore)) output.lore=src.lore.slice(0,2).map(x=>({id:String(x.id).slice(0,45),content:String(x.content).slice(0,350)}));
    if(id==='world' && typeof src.baseline==='string')output.baseline=src.baseline.slice(0,160);
    if(Object.keys(output).length)b[id]=output;
  }
  const newHint=(source.truth_core?.disputes||[]).filter(x=>x.status==='open').slice(-1).map(x=>`Dispute ${x.topic}: ${x.actor} claims ${x.claim}; established ${x.confirmed}.`).join(' ');
  const rankedView=(source.retrieval_core?.live||[]).filter(x=>/^(?:fact|episode|promise):/.test(x)).slice(0,2).join(' | ');
  const threadView=Object.values(source.narrative_threads?.threads||{}).filter(x=>x?.status==='open'&&String(last).toLowerCase().split(/\s+/).some(w=>w.length>3&&String(x.summary||'').toLowerCase().includes(w))).slice(0,1).map(x=>`Active thread ${x.id}: ${x.summary}; not resolved.`).join(' ');
  let hint=String((enhancementHint||'')+' '+threadView+' '+rankedView+' '+newHint).slice(0,900);
  // AUTHOR COMMAND EXTENSION — intentionally within this engine's own capsule.
  // The existing engine remains fully functional with `enabled:false`.
  // A command handler returns {state, hint}; neither result confirms a player action.
  // No automatic execution from quoted messages; only a slash command at input start.
  if(AUTHOR_WORLD.enabled===true && Array.isArray(AUTHOR_WORLD.commands)){
    const priorExt=parse('author_extension')||{};
    let stateExt=priorExt.state&&typeof priorExt.state==='object'&&!Array.isArray(priorExt.state)?priorExt.state:{};
    const resultHints=[];
    for(const entry of AUTHOR_WORLD.commands.slice(0,16)){
      if(!entry||typeof entry.name!=='string'||!(entry.pattern instanceof RegExp)||typeof entry.handle!=='function')continue;
      if(!/^\s*\/[\w-]{2,40}\b/.test(last))continue;
      entry.pattern.lastIndex=0;const m=entry.pattern.exec(last);
      if(!m||m.index!==0||!last.startsWith(entry.name))continue;
      try{
        const outcome=entry.handle({match:m,state:JSON.parse(JSON.stringify(stateExt)),last,count});
        if(!outcome||typeof outcome!=='object')continue;
        if(outcome.state&&typeof outcome.state==='object'&&!Array.isArray(outcome.state)){
          const raw=JSON.stringify(outcome.state);
          if(raw.length<=500&&Object.keys(outcome.state).length<=12)stateExt=outcome.state;
        }
        if(typeof outcome.hint==='string'&&outcome.hint.trim())resultHints.push(clean(outcome.hint,170));
      }catch(_){ /* Invalid author command cannot stop the universal engine. */ }
      break;
    }
    if(Object.keys(stateExt).length||resultHints.length)b.author_extension={state:stateExt};
    if(resultHints.length)hint=(hint+' '+resultHints.slice(0,1).join(' ')).slice(0,800);
  }
  // Size reductions always preserve structurally valid JSON and prefer retaining
  // crucial records over cursors, derived diagnostics and old history samples.
  const packet={v:'0.11.2',t:count,f:capsuleFingerprint,b,g:hint,s:'0000000'};
  const shrink=()=>{
    const ranked=[];
    for(const [id,o] of Object.entries(b))for(const [field,v] of Object.entries(o)){
      if(id==='author_extension')continue;
      if(Array.isArray(v)&&v.length)ranked.push({id,field,kind:'array',size:JSON.stringify(v).length,priority:/seen|read_ids|rumors|spoken/.test(field)?0:/corrections|rejections/.test(field)?1:/journal|events/.test(field)?3:/tombstones|retracted|dropped|undone|pins/.test(field)?7:/records|notes|episodes?|goals|actors|conditions|promises|positions|disputes|findings|history|facts/.test(field)?5:2});
      else if(v&&typeof v==='object'&&Object.keys(v).length>0)ranked.push({id,field,kind:'object',size:JSON.stringify(v).length,priority:/positions|conditions|promises|balances|edges|baseline|facts|agendas|last|tiers|active_scene/.test(field)?6:2});
    }
    ranked.sort((a,b)=>a.priority-b.priority || b.size-a.size);
    for(const r of ranked){const v=b[r.id][r.field];if(r.kind==='array'&&v.length){if((r.id==='memory'&&r.field==='notes')||(r.id==='continuity'&&r.field==='facts')||(r.id==='evidence'&&r.field==='records')||/^(?:episodes?|episode)$/.test(r.field))v.pop();else v.shift();return true;}
      if(r.kind==='object'){const keys=Object.keys(v);if(keys.length){delete v[keys[0]];return true;}}}
    return false;
  };
  let attempts=0;
  while(encoded(packet).length>target && attempts++<160){
    if(packet.g.length>180){const split=packet.g.lastIndexOf(' | ');packet.g=split>120?packet.g.slice(0,split):packet.g.slice(0,Math.floor(packet.g.length*.7)).replace(/\s+\S*$/,'');continue;}
    if(!shrink()){packet.g='';break;}
  }
  if(encoded(packet).length>target)return;
  // Commit only after all owned intermediate blocks have been removed safely.
  for(const id of owns)char.scenario=remove(id);
  if(writeFault)return;
  packet.s=hash(JSON.stringify(packet.b));
  if(encoded(packet).length>target)return;
  if(write(capsuleId,packet))context.character.scenario=char.scenario;
}

})();
