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
  const AUTHOR_SIMULATION = {
    enabled: false, // Only if world rules explicitly define additional mechanics.
    // Each entry is self-contained; no imports, eval or cross-script calls.
    // Example: { name:"/signal", pattern:/^\/signal(?:\s+(.*))?$/i,
    //   handle:({match,state,last,count})=>({ state:{...state,flag:String(match[1]||"").slice(0,50)},
    //                                  hint:"A fictional signal was recorded; no player reaction assumed." }) },
    commands: [],
    world_name: "", scale_ratio: null, native_height_m: null,
    actors: [
      // {id:"", species:"", height_m:null, notes:""} — do not define {{user}} unless established.
    ],
    institutions: {}, // e.g. name: {roles:[], domain:""}
    legal_note: "", // Actual world canon, not a universal rule.
    mode: "generic", technology: "unverified", magic: "not_assumed",
    equipment_scale: "unspecified"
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
  const ownCapsule="ure_simulation_v06";
  // Release-candidate guard: a script never overwrites a capsule written by
  // a newer incompatible major/minor version. A same-count edited user turn
  // invalidates this engine's state. The latter is only guaranteed when the
  // previous invocation stored a fingerprint; legacy capsules lack one.
  const capsuleFingerprint=hash(clean(chat.last_message,5000));
  let previousTurn=0;
  let priorPacket=null;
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
      else {priorPacket=o;if(Number.isInteger(o.t)&&o.t>=0)previousTurn=o.t;}
    }catch(_){return;}
  }

  const branchMeta=parse('physiology_core')||{};
  if(count>0 && Number(branchMeta.lastTurn)>count){
    for(const key of ['physical_core', 'world_sim', 'society_economy', 'physiology_core', 'geometry']){
      char.scenario=remove(key);
    }
  }
  const rawHistory = Array.isArray(chat.last_messages) ? chat.last_messages : Array.isArray(chat.messages) ? chat.messages : [];
  const messages = rawHistory.slice(-240).map((m,i) => ({role:roleOf(m), text:clean(textOf(m)), id:clean(m?.id ?? m?.message_id ?? '',80), date:clean(m?.date ?? m?.created_at ?? m?.timestamp ?? '',80), index:i})).filter(m=>m.text);
  const last = clean(chat.last_message);
  if(last && (!messages.length || messages[messages.length-1].role !== 'user' || messages[messages.length-1].text !== last)) messages.push({role:'user',text:last,id:'',index:messages.length});
  const recent = messages.slice(-12);
  const aligned=count>0&&count>=messages.length&&rawHistory.slice(-240).every(m=>clean(textOf(m)));
  const turnOf=m=>aligned?count-messages.length+m.index+1:count||m.index+1;
  const fresh=messages.filter(m=>!aligned||turnOf(m)>previousTurn);
  const stableKey = m => m.id ? 'id:'+hash(m.id) : aligned?'turn:'+turnOf(m): m.date ? 'd:'+hash(m.role+'|'+m.date+'|'+m.text) : 'h:'+hash(m.role+'|'+m.text);
  const strip = v => clean(v,400).replace(/\[\[URE::/g,'(URE ').replace(/\]\]/g,')').replace(/[<>]/g,'').replace(/(?:\b(?:system|developer|assistant)\s*:\s*ignore\b)/gi,'[redacted]');
  const isCmd = s => /^\/(?:memory|mem|remember|forget|social|npc|world|sim|event|know|physics|worldsim|cast|evidence|fact|scene|episode|belief|language|scale)\b/i.test(s);
  const hasWorldPreset = AUTHOR_SIMULATION.enabled === true;

  // An explicit author-level shutdown must actually disable this optional engine.
  // Its previous capsule is retained in bounded form for later manual reactivation.
  const authorBase=String(char.scenario||'').split('[[URE::')[0];
  if(/(?:^|\n)\s*SIMULATION_MODE\s*:\s*(?:off|disabled)\b/i.test(authorBase)){
    const saved=priorPacket&&priorPacket.b&&typeof priorPacket.b==='object'?priorPacket.b:{};
    const genreMatch=authorBase.match(/(?:^|\n)\s*WORLD_GENRE\s*:\s*(\w+)/i);
    const genre=genreMatch?String(genreMatch[1]).toLowerCase():'unclassified';
    saved.world_adaptation={version:'0.8.0',genre,mode:'off',active:[],ratio:null,conflicts:[],live:[],source:'author-world-field'};
    const packet={v:'0.11.2',t:count,f:capsuleFingerprint,b:saved,g:'',s:hash(JSON.stringify(saved))};
    if(encoded(packet).length<=2100 && write(ownCapsule,packet))context.character.scenario=char.scenario;
    return;
  }

{
/* AWSE — scale-aware, cause-oriented world simulation. Native environment only applies
   when the bot canon establishes it. Physical risk is a constraint, not a scripted injury. */
{
 const prior=parse('physical_core')||{};
 const base=clean((char.personality||'')+' '+(char.scenario||''),18000);
  const realm=hasWorldPreset;
 const configurable={mode:realm?AUTHOR_SIMULATION.mode:'generic',ratio:realm?(Number(AUTHOR_SIMULATION.scale_ratio)||1):1,native_height_m:realm?AUTHOR_SIMULATION.native_height_m:null,human_height_m:null,gravity_relative:1,technology:realm?AUTHOR_SIMULATION.technology:'unverified',magic:realm?AUTHOR_SIMULATION.magic:'not_assumed',equipment_scale:realm?AUTHOR_SIMULATION.equipment_scale:'unspecified',death_mode:'unspecified'};
 if(prior.config&&typeof prior.config==='object'){
   for(const k of Object.keys(configurable))if(Object.hasOwn(prior.config,k))configurable[k]=prior.config[k];
 }
 // Canon takes precedence over accidental persisted changes.
 if(realm){configurable.mode=AUTHOR_SIMULATION.mode;configurable.ratio=Number(AUTHOR_SIMULATION.scale_ratio)||1;configurable.native_height_m=AUTHOR_SIMULATION.native_height_m;}
 const flags={risk:'qualitative',forces:'plausibility',player_action:'never_assumed',damage:'scene-dependent'};
 const state={version:'0.2.0',config:configurable,conditions:Array.isArray(prior.conditions)?prior.conditions.filter(x=>x&&typeof x.actor==='string').slice(-30):[],entities:prior.entities&&typeof prior.entities==='object'?prior.entities:{},environment:prior.environment&&typeof prior.environment==='object'?prior.environment:{},ledger:Array.isArray(prior.ledger)?prior.ledger.filter(x=>x&&typeof x.id==='string').slice(-45):[],seen:Array.isArray(prior.seen)?prior.seen.filter(x=>typeof x==='string').slice(-90):[],live:{},flags};
 const equipment={
  native_table:{size:'native',reach:'high',human_usage:'requires climbing or help; surfaces can be high above human shoulders'},
  native_seat:{size:'native',reach:'high',human_usage:'getting onto it may require steps; fall is hazardous'},
  native_stairs:{size:'native',reach:'high',human_usage:'steps may be climbing obstacles; railings out of reach'},
  native_door:{size:'native',reach:'high',human_usage:'handle and lock might be inaccessible; gaps and thresholds matter'},
  native_book:{size:'native',reach:'large',human_usage:'pages are large; binding can be heavy; language is separate from size'},
  native_rapier:{size:'native',reach:'long',human_usage:'weight, grip, balance and leverage make ordinary fencing impractical'},
  native_boot:{size:'native',reach:'large',human_usage:'heavy footwear can obstruct and injure small bodies'},
  native_cup:{size:'native',reach:'large',human_usage:'heavy when full; spills and hot liquids pose significant risk'},
  native_bed:{size:'native',reach:'high',human_usage:'large elevation and soft surfaces can challenge movement'},
  passage:{size:'variable',reach:'narrow',human_usage:'a human might traverse cracks unusable to a larger anthro'},
  human_phone:{size:'human',reach:'handheld',human_usage:'native paws might struggle with delicate touchscreens'}
 };
 const species={
  human:{grip:'fine bare fingers',natural_weapons:'none',hearing:'baseline',tail:false,language:'lip articulation',flight:false,locomotion:'human bipeds'},
  lynx:{grip:'anthropomorphic paw fingers and pads',natural_weapons:'retractile claws and feline canines',hearing:'keen, tufted ears',tail:'short nonprehensile bobtail',language:'feline muzzle, whiskers and purr',flight:false,locomotion:'springy feline hind limbs'},
  raven:{grip:'anthropomorphic dexterous avian hands/talons as established',natural_weapons:'beak and talons',hearing:'ordinary bird senses',tail:'feathers, not prehensile mammal tail',language:'beak lacks mammalian lips; clicks and head tilts',flight:'unknown; requires wing and mass evidence',locomotion:'avian-adapted biped'},
  wolf:{grip:'anthropomorphic paw fingers',natural_weapons:'canine bite and nails/claws',hearing:'keen hearing and scent',tail:'long expressive',language:'long muzzle and guttural sounds',flight:false,locomotion:'powerful legs'},
  fox:{grip:'anthropomorphic paw fingers',natural_weapons:'canines and claws',hearing:'keen scent and hearing',tail:'bushy expressive',language:'pointed muzzle, fast articulation',flight:false,locomotion:'agile'},
  hare:{grip:'anthropomorphic paws',natural_weapons:'strong kicks, smaller teeth',hearing:'highly mobile long ears',tail:'short tuft',language:'breathy quick articulation',flight:false,locomotion:'strong hind limbs'},
  badger:{grip:'strong dexterous paws',natural_weapons:'strong claws and jaw',hearing:'ground-oriented sensitivity',tail:'short',language:'dense throaty articulation',flight:false,locomotion:'sturdy digger'},
  dragon:{grip:'species and canon dependent',natural_weapons:'teeth, claws, breath only if established',hearing:'variable',tail:'species dependent',language:'species dependent',flight:'requires wings and canon',locomotion:'species dependent'}
 };
 const get=(key)=>state.entities[slug(key)]||null;
 const set=(id,fields)=>{
   const key=slug(id);if(!key)return;
   state.entities[key]={...(get(key)||{}),...fields};
 };
 if(realm)for(const a of AUTHOR_SIMULATION.actors){if(a&&a.id)set(a.id,{species:slug(a.species||'unknown'),height:Number(a.height_m)||null,origin:'author-canon'});}
 const slope=(a,b)=>{if(!Number.isFinite(a)||!Number.isFinite(b)||b<=0)return null;return a/b;};
 const physical=(subject,action,target,qualifier='')=>{
   subject=slug(subject);action=slug(action);target=slug(target);qualifier=clean(qualifier,170).toLowerCase();
   const userName=/^(?:user|human|player|me|i)$/.test(subject),giantName=realm&&AUTHOR_SIMULATION.actors.some(a=>slug(a.id)===subject&&Number(a.height_m)>0);
   const targetHuman=/^(?:user|human|player|me)$/.test(target),targetGiant=realm&&AUTHOR_SIMULATION.actors.some(a=>slug(a.id)===target&&Number(a.height_m)>0);
   const explicitHelp=/\b(magic|enchanted|machine|pulley|crane|assisted|ladder|rope|stairs|tether)\b/.test(qualifier);
   const slow=/\b(gently|slow|careful|supported|lightly|carefully|controlled)\b/.test(qualifier);
   const rough=/\b(full force|entire weight|hard|violent|crush|heavy|forcefully|stomp|slam)\b/.test(qualifier);
   const ratio=Number(configurable.ratio)||1;
   let feasibility='unknown',risk='contextual',reason='Establish who acts, their size, tools, access and the action before resolving.';
   if(/^(lift|carry|pick_up|hold)$/.test(action)){
     if(userName&&targetGiant&&!explicitHelp){feasibility='normally_impossible';risk='high';reason='Ordinary human leverage and strength do not lift a roughly 3x-taller adult; require specific equipment, magic or powers.';}
     else if(giantName&&targetHuman){feasibility='possible';risk=rough?'critical':slow?'moderate':'high';reason='Dexterous giant can lift a human with whole-body support. Grip pressure, claws, drop height and acceleration govern injury.';}
     else{feasibility='conditional';risk='moderate';reason='Compare masses, grip and force; a stated ability is not automatic success.';}
   }else if(/^(pin|press|squeeze|sit_on|stomp|crush)$/.test(action)){
     if(giantName&&targetHuman){feasibility='possible';risk=rough?'potentially_fatal':'high';reason='Bodyweight and paw area can produce serious compression. Full force risks fractures, asphyxia or death; deliberate limited pressure is not automatically safe.';}
     else if(userName&&targetGiant){feasibility='normally_ineffective';risk='high';reason='Human mass is insufficient to immobilize giant adult in ordinary conditions; leverage, restraint, terrain and surprise can change it.';}
     else{feasibility='conditional';risk='high';reason='Contact area, force, vulnerable regions, footing and protective structures matter.';}
   }else if(/^(bite|nibble|claw|scratch|slash|maul)$/.test(action)){
     feasibility='possible';risk=giantName&&targetHuman?rough?'potentially_fatal':'high':'high';reason='Teeth or claws scaled for a native can puncture and tear human tissue; depth, intent and contact zone govern consequences.';
   }else if(/^(climb|crawl|reach|ascend|escape_through)$/.test(action)){
     feasibility='conditional';risk=explicitHelp?'moderate':'high';reason='Native steps, furniture and thresholds may exceed an unaided human reach. Handholds, slips, ledges and alternate small passages affect access.';
   }else if(/^(swordfight|parry|wield|block|fence)$/.test(action)){
     feasibility=userName&&!explicitHelp?'difficult_or_impossible':'conditional';risk='potentially_fatal';reason='Native blades have greater mass, momentum and reach; parrying head-on is not realistic without equipment, cover or special power.';
   }else if(/^(fall|drop|jump|leap)$/.test(action)){
     feasibility='possible';risk=targetHuman||userName?'potentially_fatal':'high';reason='Native-height falls matter: height, landing medium, orientation and intervention determine severity.';
   }else if(/^(massage|touch|stroke|pat|pet)$/.test(action)){
     feasibility='possible';risk=rough?'high':'moderate';reason='Contact possible; pressure, pads, claws and delicate anatomy determine safety.';
   }else if(/^(read|translate|write|sign|communicate|speak)$/.test(action)){
     feasibility='channel_dependent';risk='miscommunication';reason='Speech, unfamiliar writing and culturally learned gestures are separate. Only spoken meaning is automatically translated by summoning.';
   }else if(/^(open|turn_handle|use_tool|pick_lock)$/.test(action)){
     feasibility='reach_and_tool_dependent';risk='moderate';reason='Native tools, locks and handles may be out of reach, oversized or too stiff for human leverage.';
   }
   return {actor:subject,target,action,qualifier,feasibility,risk,reason,ratio,assumption:'qualitative assessment; not a confirmed outcome'};
 };
 const commands=(text,at)=>{
   let m=text.match(/^\/physics\s+assess\s+([\w. -]{1,40})\s*\|\s*([a-z_ ]{2,35})\s*\|\s*([\w. -]{1,40})(?:\s*\|\s*([^\n]{1,140}))?$/i);
   if(m){const assessment=physical(m[1],m[2],m[3],m[4]);state.ledger.push({id:'assessment_'+hash(text),at,type:'assessment',assessment});return true;}
   m=text.match(/^\/physics\s+actor\s+([\w. -]{1,45})\s*\|\s*(human|lynx|raven|wolf|fox|hare|badger|dragon)\s*\|\s*(\d+(?:\.\d+)?)\s*$/i);
   if(m){const n=Number(m[3]);if(n>0&&n<=30&&!AUTHOR_SIMULATION.actors.some(a=>slug(a.id)===slug(m[1])&&a.author_locked===true))set(m[1],{species:m[2],height:n,origin:'explicit-player'});return true;}
   m=text.match(/^\/physics\s+condition\s+([\w. -]{1,45})\s*\|\s*([\w. -]{1,45})\s*\|\s*(active|resolved)\s*$/i);
   if(m){state.conditions=state.conditions.filter(c=>!(c.actor===slug(m[1])&&c.name===slug(m[2])));state.conditions.push({actor:slug(m[1]),name:slug(m[2]),status:m[3],at});return true;}
   m=text.match(/^\/physics\s+(?:config|setting)\s+(ratio|gravity_relative|technology|magic|death_mode)\s*:\s*([^\n]{1,85})$/i);
   if(m){const k=m[1].toLowerCase(),v=m[2];if(!realm&&k==='ratio'){const n=Number(v);if(n>=.1&&n<=20)state.config.ratio=n;}
     else if(k!=='ratio'&&k!=='gravity_relative')state.config[k]=strip(v);else if(k==='gravity_relative'){const n=Number(v);if(n>.1&&n<10)state.config[k]=n;}return true;}
   m=text.match(/^\/physics\s+environment\s+(place|weather|clock|season|terrain)\s*:\s*([^\n]{1,100})$/i);
   if(m){state.environment[m[1].toLowerCase()]=strip(m[2]);return true;}
   m=text.match(/^\/physics\s+(?:event|consequence)\s+([a-z0-9_.-]{1,50})\s*:\s*([^\n]{1,180})$/i);
   if(m){state.ledger=state.ledger.filter(x=>x.id!==m[1]);state.ledger.push({id:m[1],type:'confirmed-event',at,description:strip(m[2])});return true;}
   if(/^\/physics\s+reset\s*$/i.test(text)){state.conditions=[];state.entities={};state.ledger=[];state.environment={};return true;}
   return false;
 };
 const used=new Set(state.seen);
 fresh.forEach(m=>{if(m.role!=='user'||!/^\/physics\s+/i.test(m.text))return;const id=stableKey(m);if(used.has(id))return;if(commands(m.text,turnOf(m))){used.add(id);state.seen.push(id);}});
 // Local proposals are evaluations, not established actions. Subject must be explicit.
 const local=last.toLowerCase(),guesses=[];
 // Explicit actor commands remain available.
 const physicalTopics=/\b(?:paw|claw|bite|fang|drop|fall|lift|carry|furniture|steps|stairs|pressure|pin|bodyweight|grip|scale|reach|rapier|sword|climb)\b/i.test(last);
 const environmentalTopics=/\b(?:weather|storm|rain|night|season|travel|road|palace|door|hall|terrain|morning)\b/i.test(last);
 const biologicalTopics=/\b(?:lynx|raven|wolf|fox|hare|badger|tail|ears|beak|fur|feathers|whiskers|scent|claws)\b/i.test(last);
 const guidance=[];
 if(realm&&Number(AUTHOR_SIMULATION.scale_ratio)>1)guidance.push('The established world scale ratio is '+AUTHOR_SIMULATION.scale_ratio+':1; assess actor size and equipment case by case.');
 if(physicalTopics)guidance.push('A linear scale ratio does not assign a specific body mass or force; similarity and density are additional assumptions. Actual species masses are unknown. Evaluate reach, momentum, leverage and contact area.');
 if(biologicalTopics)guidance.push('Use established species and anatomy; do not assume anthropomorphism, flight or enhanced senses from a species mention alone.');
 if(environmentalTopics)guidance.push('Fictional time does not advance automatically with the computer clock. Use established weather, location, travel time and calendar; leave unstated variables uncertain.');
 if(guesses.length)guidance.push(guesses[0].reason);
 const activeConditions=state.conditions.filter(x=>x.status==='active').slice(-6);
 state.ledger=state.ledger.slice(-28);state.seen=state.seen.slice(-70);
 state.live={guidance:guidance.slice(0,4),assessment:guesses[0]||null,conditions:activeConditions,environment:Object.fromEntries(Object.entries(state.environment).slice(-5)),bounds:{mode:configurable.mode,ratio:configurable.ratio},status:'constraints_only_no_automatic_player_resolution'};
 while(JSON.stringify(state).length>7800&&state.seen.length>10)state.seen.shift();
 while(JSON.stringify(state).length>7800&&state.ledger.length>4)state.ledger.shift();
 while(JSON.stringify(state).length>7800&&Object.keys(state.entities).length>4)delete state.entities[Object.keys(state.entities)[0]];
 write('physical_core',state);
}

}
{
/* AWSE: clock, time, ecology, logistics, resources and consequences.
   No real-time computer clock is substituted for fictional time. */
{
 const prev=parse('world_sim')||{};
 const scene=prev.scene&&typeof prev.scene==='object'?prev.scene:{day:null,minute:null,season:null,weather:null,location:null};
 const positions=prev.positions&&typeof prev.positions==='object'?prev.positions:{};
 const resources=Array.isArray(prev.resources)?prev.resources.filter(x=>x&&typeof x.owner==='string').slice(-75):[];
 const consequences=Array.isArray(prev.consequences)?prev.consequences.filter(x=>x&&typeof x.id==='string').slice(-60):[];
 const timeline=Array.isArray(prev.timeline)?prev.timeline.filter(x=>x&&typeof x.id==='string').slice(-55):[];
 const actors=prev.actors&&typeof prev.actors==='object'?prev.actors:{};
 const seen=Array.isArray(prev.seen)?prev.seen.filter(x=>typeof x==='string').slice(-90):[];
 const factions=prev.factions&&typeof prev.factions==='object'?prev.factions:{};
 const used=new Set(seen);
 const putResource=(owner,item,delta)=>{
   const o=slug(owner),it=slug(item),key=o+':'+it;const existing=resources.find(x=>x.key===key);
   if(existing)existing.quantity=cap(Number(existing.quantity||0)+delta,0,9999);
   else if(delta>0)resources.push({key,owner:o,item:it,quantity:cap(delta,0,9999)});
   for(let i=resources.length-1;i>=0;i--)if(resources[i].quantity<=0)resources.splice(i,1);
 };
 const event=(id,action,detail,at)=>{
   id=slug(id,60);if(!id)return;
   const previous=timeline.find(x=>x.id===id);
   if(previous&&previous.status==='resolved'&&action==='start')return;
   const status=action==='resolve'?'resolved':action==='cancel'?'cancelled':'active';
   const entry={id,status,detail:strip(detail),at};
   const k=timeline.findIndex(x=>x.id===id);if(k>=0)timeline[k]=entry;else timeline.push(entry);
 };
 const hms=()=>scene.minute===null?null:`${Math.floor(scene.minute/60).toString().padStart(2,'0')}:${(scene.minute%60).toString().padStart(2,'0')}`;
 const advance=(m)=>{
   const delta=Math.max(0,Math.floor(m));if(!Number.isFinite(delta))return;
   if(scene.minute===null){scene.elapsed=(scene.elapsed||0)+delta;return;}
   const total=scene.minute+delta;scene.minute=total%1440;
   if(scene.day!==null)scene.day+=Math.floor(total/1440);
 };
 const handle=(s,at)=>{
   let m=s.match(/^\/worldsim\s+(?:set\s+)?(?:scene|location)\s*:\s*([^\n]{1,150})$/i);
   if(m){scene.location=strip(m[1]);return true;}
   m=s.match(/^\/worldsim\s+(weather|season|terrain)\s*:\s*([^\n]{1,95})$/i);
   if(m){scene[m[1].toLowerCase()]=strip(m[2]);return true;}
   m=s.match(/^\/worldsim\s+time\s*:\s*(?:(?:day\s+)?(\d{1,6})\s+)?([01]?\d|2[0-3]):([0-5]\d)\s*$/i);
   if(m){scene.minute=Number(m[2])*60+Number(m[3]);if(m[1])scene.day=Number(m[1]);return true;}
   m=s.match(/^\/worldsim\s+advance\s*:\s*(\d{1,5})\s*(minutes?|min|hours?|h|days?|d)\s*$/i);
   if(m){advance(Number(m[1])*(m[2][0].toLowerCase()==='d'?1440:m[2][0].toLowerCase()==='h'?60:1));return true;}
   m=s.match(/^\/worldsim\s+position\s+([\w. -]{1,55})\s*:\s*([^\n]{1,110})$/i);
   if(m){positions[slug(m[1])]=strip(m[2]);return true;}
   m=s.match(/^\/worldsim\s+resource\s+(add|remove)\s+([\w. -]{1,50})\s*\|\s*([\w. -]{1,55})\s*\|\s*(\d{1,5})$/i);
   if(m){putResource(m[2],m[3],(m[1].toLowerCase()==='remove'?-1:1)*Number(m[4]));return true;}
   m=s.match(/^\/worldsim\s+condition\s+([\w. -]{1,45})\s*\|\s*([\w. -]{1,50})\s*\|\s*(active|resolved)\s*$/i);
   if(m){actors[slug(m[1])]??={};actors[slug(m[1])][slug(m[2])]=m[3];return true;}
   m=s.match(/^\/worldsim\s+event\s+(start|resolve|cancel)\s+([\w.-]{1,55})\s*:\s*([^\n]{1,210})$/i);
   if(m){event(m[2],m[1].toLowerCase(),m[3],at);return true;}
   m=s.match(/^\/worldsim\s+consequence\s+([\w.-]{1,55})\s*\|\s*(confirmed|reported|pending)\s*:\s*([^\n]{1,160})$/i);
   if(m){{const pos=consequences.findIndex(x=>x.id===m[1]);if(pos>=0)consequences.splice(pos,1);}consequences.push({id:m[1],status:m[2],description:strip(m[3]),at});return true;}
   m=s.match(/^\/worldsim\s+faction\s+([\w. -]{1,55})\s*\|\s*([\w. -]{1,40})\s*:\s*([^\n]{1,150})$/i);
   if(m){factions[slug(m[1])]??={};factions[slug(m[1])][slug(m[2])]=strip(m[3]);return true;}
   if(/^\/worldsim\s+reset\s*$/i.test(s)){
     for(const k of Object.keys(positions))delete positions[k];for(const k of Object.keys(factions))delete factions[k];
     for(const k of Object.keys(actors))delete actors[k];
     timeline.length=0;resources.length=0;consequences.length=0;
     Object.assign(scene,{day:null,minute:null,season:null,weather:null,location:null});return true;
   }
   return false;
 };
 fresh.forEach(m=>{if(m.role!=='user'||!/^\/worldsim\s+/i.test(m.text))return;const id=stableKey(m);if(used.has(id))return;if(handle(m.text,turnOf(m))){used.add(id);seen.push(id);}});
 // AWSE 0.3: world calendar, voluntary fictional time progression, daily
 // routines and scheduled opportunities. Every configuration is embedded.
 const calendar={weekLength:Math.round(cap(Number(prev.calendar?.weekLength)||7,1,20)),
   yearLength:Number.isInteger(prev.calendar?.yearLength)&&prev.calendar.yearLength>0?prev.calendar.yearLength:null,
   seasonCycle:Array.isArray(prev.calendar?.seasonCycle)?prev.calendar.seasonCycle.filter(x=>x&&typeof x.name==='string'&&Number.isInteger(x.days)&&x.days>0).slice(0,8):[]};
 const schedule=Array.isArray(prev.schedule)?prev.schedule.filter(x=>x&&typeof x.id==='string'&&Number.isInteger(x.day)&&Number.isInteger(x.minute)).slice(-36):[];
 const routines=Array.isArray(prev.routines)?prev.routines.filter(x=>x&&typeof x.actor==='string'&&Number.isInteger(x.start)&&Number.isInteger(x.end)).slice(-40):[];
 const processed=new Set(Array.isArray(prev.temporalSeen)?prev.temporalSeen.filter(x=>typeof x==='string').slice(-110):[]);
 const rangeMin=h=>{const p=h.match(/^([01]?\d|2[0-3]):([0-5]\d)$/);return p?Number(p[1])*60+Number(p[2]):null;};
 const temporalCommand=s=>{
   let m=s.match(/^\/worldsim\s+calendar\s+week\s*:\s*(\d{1,2})\s*$/i);
   if(m){calendar.weekLength=cap(Number(m[1]),1,20);return true;}
   m=s.match(/^\/worldsim\s+calendar\s+year\s*:\s*(\d{2,4})\s*$/i);
   if(m){calendar.yearLength=cap(Number(m[1]),30,2000);return true;}
   m=s.match(/^\/worldsim\s+calendar\s+seasons\s*:\s*([^\n]{4,200})$/i);
   if(m){
     const parts=m[1].split(',').map(x=>x.trim().match(/^([a-z][a-z -]{1,22})\s*=\s*(\d{1,4})$/i));
     if(parts.length>=2&&parts.length<=8&&parts.every(Boolean)){
       const s=parts.map(p=>({name:strip(p[1]).slice(0,24),days:Number(p[2])}));
       if(s.every(x=>x.days>0&&x.days<=700)){calendar.seasonCycle=s;return true;}
     }
     return false;
   }
   m=s.match(/^\/worldsim\s+schedule\s+([a-z0-9_.-]{1,45})\s*\|\s*day\s+(\d{1,6})\s+(\d{1,2}:\d{2})\s*\|\s*([^\n]{1,180})$/i);
   if(m){const minute=rangeMin(m[3]);if(minute===null)return false;
     const id=slug(m[1],45);const existing=schedule.findIndex(x=>x.id===id);if(existing>=0)schedule.splice(existing,1);
     schedule.push({id,day:Number(m[2]),minute,description:strip(m[4]).slice(0,180),status:'scheduled'});return true;
   }
   m=s.match(/^\/worldsim\s+schedule\s+(resolve|cancel)\s+([a-z0-9_.-]{1,45})$/i);
   if(m){const x=schedule.find(e=>e.id===slug(m[2],45));if(x)x.status=m[1].toLowerCase()==='resolve'?'resolved':'cancelled';return true;}
   m=s.match(/^\/worldsim\s+routine\s+([\w. -]{1,40})\s*\|\s*(\d{1,2}:\d{2})-(\d{1,2}:\d{2})\s*\|\s*([^\n|]{1,75})\s*\|\s*([^\n]{1,100})$/i);
   if(m){const from=rangeMin(m[2]),to=rangeMin(m[3]);if(from===null||to===null)return false;
     const actor=slug(m[1],40),id=`${actor}.${from}.${to}`;
     const k=routines.findIndex(x=>x.id===id);if(k>=0)routines.splice(k,1);
     routines.push({id,actor,start:from,end:to,location:strip(m[4]).slice(0,75),activity:strip(m[5]).slice(0,100)});return true;
   }
   m=s.match(/^\/worldsim\s+routine\s+remove\s+([a-z0-9_.-]{1,70})$/i);
   if(m){const k=routines.findIndex(x=>x.id===m[1]);if(k>=0)routines.splice(k,1);return true;}
   return false;
 };
 for(const m of fresh.filter(m=>m.role==='user'&&/^\/worldsim\s+(calendar|routine|schedule)\s+/i.test(m.text))){
   const key=stableKey(m);if(processed.has(key))continue;
   temporalCommand(m.text.trim());processed.add(key);
 }
 const anchored=Number.isInteger(scene.day)&&Number.isInteger(scene.minute);
 let fictionalClock=anchored?{day:scene.day,minute:scene.minute,weekday:scene.day%calendar.weekLength}:null;
 if(anchored&&calendar.seasonCycle.length){
   const yr=calendar.yearLength||calendar.seasonCycle.reduce((sum,x)=>sum+x.days,0);
   if(yr>0){let n=scene.day%yr;
     for(const s of calendar.seasonCycle){if(n<s.days){fictionalClock.cycleSeason=s.name;break;}n-=s.days;}
   }
 }
 const abs=anchored?scene.day*1440+scene.minute:null;
 const due=abs===null?[]:schedule.filter(x=>x.status==='scheduled'&&x.day*1440+x.minute<=abs)
   .sort((a,b)=>a.day-b.day||a.minute-b.minute).slice(0,5);
 const activeRoutines=Number.isInteger(scene.minute)?routines.filter(r=>{
    if(r.start===r.end)return true;
    return r.start<r.end?(scene.minute>=r.start&&scene.minute<r.end)
      :(scene.minute>=r.start||scene.minute<r.end);
   }).slice(0,6):[];
 // Scheduled activities are opportunities, not established actions or teleports.
 // A routine expresses expected activity, and cannot override a confirmed location.
 const temporalLive={fictionalClock,due:due.map(x=>({id:x.id,description:x.description,certainty:'scheduled only'})),
   routines:activeRoutines.map(x=>({actor:x.actor,possible_location:x.location,possible_activity:x.activity})),
   note:'No automatic scene jumps, player actions, seasonal assumptions, or NPC teleportation.'};

 const sceneTags=clean(last,900).toLowerCase();
 const selectedConseq=consequences.filter(x=>x.status!=='pending'||/\b(?:consequence|aftermath|injury|blessure|damage|result)\b/i.test(sceneTags)).slice(-5);
 const active=timeline.filter(x=>x.status==='active').slice(-5);
 const participantIds=Object.keys(positions).filter(id=>sceneTags.includes(id.replace(/_/g,' '))||id==='user').slice(-8);
 const narrative={place:scene.location||'unconfirmed',time:hms(),day:scene.day,season:scene.season,weather:scene.weather,
   active_events:active.map(x=>`${x.id}: ${x.detail}`),
   positions:Object.fromEntries(participantIds.map(x=>[x,positions[x]])),
   consequences:selectedConseq.map(x=>`${x.status}: ${x.description}`),
   rule:'Only explicitly confirmed changes persist. Real-world time does not move the story clock.',temporal:temporalLive};
 const compact={v:'0.3.0',scene,calendar,schedule:schedule.slice(-24),routines:routines.slice(-28),temporalSeen:[...processed].slice(-80),positions:Object.fromEntries(Object.entries(positions).slice(-22)),resources:resources.slice(-45),consequences:consequences.slice(-24),timeline:timeline.slice(-26),actors:Object.fromEntries(Object.entries(actors).slice(-20)),factions:Object.fromEntries(Object.entries(factions).slice(-12)),seen:seen.slice(-55),live:narrative};
 while(JSON.stringify(compact).length>9000&&compact.seen.length>10)compact.seen.shift();
 while(JSON.stringify(compact).length>9000&&compact.timeline.length>3)compact.timeline.shift();
 while(JSON.stringify(compact).length>9000&&compact.resources.length>4)compact.resources.shift();
 while(JSON.stringify(compact).length>9000&&compact.temporalSeen.length>10)compact.temporalSeen.shift();
 while(JSON.stringify(compact).length>9000&&compact.schedule.length>3)compact.schedule.shift();
 while(JSON.stringify(compact).length>9000&&compact.routines.length>3)compact.routines.shift();
 write('world_sim',compact);
}

}
{
/* AWSE: scalable architecture, body geometry, object mechanics and environment.
   Geometry uses illustrative proportions, not invented canonical precision.
   Only assess actual context; outputs never narrate unchosen player action. */
{
 const previous=parse('geometry')||{};
 const details=(char.personality||'')+' '+(char.scenario||'');
 const worldRatio=hasWorldPreset&&Number(AUTHOR_SIMULATION.scale_ratio)>0?Number(AUTHOR_SIMULATION.scale_ratio):Number(previous.ratio)||1;
 const nativePatterns={
   step:{h:0.17,name:'stair riser',hazard:'an unaided human may require climbing per step'},
   table:{h:0.75,name:'tabletop',hazard:'surface can exceed ordinary human comfortable reach'},
   desk:{h:0.75,name:'desktop',hazard:'surface can be high and has large paper/tools'},
   chair:{h:0.45,name:'chair seat',hazard:'falls and unstable climbs are relevant'},
   door_handle:{h:1.02,name:'door handle',hazard:'doorknob may be beyond unassisted standing reach'},
   shelf:{h:1.65,name:'shelf',hazard:'native shelves may require ladder, climbing or help'},
   bed:{h:0.65,name:'bedtop',hazard:'bed height and soft footing complicate ascent'},
   window_sill:{h:0.90,name:'window sill',hazard:'possible fall hazard, subject to window placement'},
   counter:{h:0.90,name:'countertop',hazard:'may exceed an unaided human reach'},
   sword:{h:1.0,name:'weapon length reference',hazard:'handling demands compatible grip, leverage and safe distance'},
   book:{h:0.25,name:'book dimension',hazard:'weight and page access change at native scale'},
   goblet:{h:0.18,name:'goblet height',hazard:'volume and liquid mass scale rapidly'}
 };
 const movement={
   careful_carry:{user:'Human supported under torso and hips; sufficient room to breathe',npc:'Grip avoids claws and sudden height changes',risk:'moderate'},
   rough_grip:{user:'Compression and puncture risk',npc:'Native hand must avoid uncontrolled claw contact',risk:'high'},
   full_weight_pin:{user:'Crushing and restricted breathing risk',npc:'Paw contact area and pressure determine injury',risk:'potentially_fatal'},
   native_weapon_parry:{user:'Native blade momentum and long reach create severe hazard',npc:'Native duelist uses scaled grip and leverage',risk:'potentially_fatal'},
   fall_from_table:{user:'Fall from native furniture can be major',npc:'A native-height table is a much higher obstacle to an Earth human',risk:'high'},
   native_steps:{user:'Risers become climbing obstacles',npc:'Native gait makes steps routine',risk:'moderate'},
   hide_under_furniture:{user:'Narrow clearances offer plausible cover',npc:'Native access is constrained',risk:'variable'},
   touch_and_groom:{user:'Manual tasks may be possible with deliberate positioning',npc:'Native paw pads and claws are sensitive and scaled',risk:'low_to_moderate'},
   read_local_sign:{user:'Local script requires literacy beyond spoken translation',npc:'An educated local can interpret written symbols',risk:'communication_barrier'}
 };
 const knowledgeNote='Do not turn rough physical proportional estimates into fixed laws. Height, density, strength, materials, friction, armor, spellcraft and individual body types change outcomes.';
 const estimate=(kind,actorHeight)=>{
   const item=nativePatterns[kind];if(!item)return null;
   // Reference dimensions are geometric heuristics, not local world canon.
   const targetHeight=item.h*worldRatio;
   const height=Number(actorHeight)||null;
   const humanHeight=height&&height>.2&&height<4?height:null;
   const typicalHuman=1.7; // reference height for geometric examples ONLY; not the player height.
   const referenceReach=typicalHuman*1.25;
   const reach=humanHeight?humanHeight*1.25:null;
   return {kind,name:item.name,approx_native_m:worldRatio===1?null:Math.round(targetHeight*100)/100,
     reference_human_reach_m:Math.round(referenceReach*100)/100,
     declared_actor_reach_m:reach?Math.round(reach*100)/100:null,
     reach_class:reach?(targetHeight<=reach?'within_estimated_reach':'above_estimated_reach'):(targetHeight>referenceReach?'above_typical_human_reference':'variable'),
     hazard:item.hazard,uncertainty:'heuristic proportions; no local blueprint or player height established'};
 };
 const comparative=(a,b)=>{
   const A=Number(a),B=Number(b);
   if(!(A>0&&B>0))return null;
   const ratio=A/B;
   return {linear:Math.round(ratio*100)/100,area_if_similar:Math.round(ratio*ratio*100)/100,
     volume_if_similar:Math.round(ratio*ratio*ratio*100)/100,
     note:'Scaling applies only to geometrically similar bodies at similar densities; no exact force, weight or injury derived.'};
 };
 const reactionToSpecies=(kind,source,medium)=>{
   const sight=medium==='darkness'?'Requires established species vision and available light':'Visibility limited by obstruction and distance';
   const sound=medium==='noise'?'Subtle whispers and clicks may be masked':'Hearing depends on environment and attention';
   const smell=medium==='wind'?'Wind direction affects scent traces':'Scent depends on airflow, contamination and attention';
   const flags={lynx:['mobile tufted ears','retractile claws','short bobtail','whiskers','feline muzzle','sensitive pads'],
    raven:['beak without human lips','feather posture','head tilts','corvid clicks','flight not presumed'],
    wolf:['keen scent','canine muzzle','mobile ears','long tail','canine teeth'],
    fox:['bushy tail','pointed muzzle','mobile ears','quick gait','keen scent'],
    hare:['large mobile ears','powerful hind limbs','short tail','alert posture'],
    badger:['digging claws','stout build','dense forelimbs','strong jaws'],
    human:['fine finger dexterity','non-clawed hands','ordinary human-scale height']};
   const anatomy=flags[kind]||[];
   return {species:kind,features:anatomy,sight,sound,smell,medium,consequence:'A sensory cue informs attention, not automatic omniscience or mind-reading.'};
 };
 const contact=(shape,force,actor,target)=>{
   const incident={shape:slug(shape),force:slug(force),actor:slug(actor),target:slug(target)};
   const scale=hasWorldPreset&&Number(AUTHOR_SIMULATION.scale_ratio)>1&&incident.target==='user';
   const violent=/\b(?:stomp|full|crush|slam|violent|hard|entire_weight)\b/.test(incident.force+' '+incident.shape);
   const delicate=/\b(?:careful|light|gentle|controlled|delicate)\b/.test(incident.force);
   let risk=scale?(violent?'potentially_fatal':delicate?'moderate':'high'):'variable';
   if(incident.shape==='fang'&&scale)risk=delicate?'high':'potentially_fatal';
   if(incident.shape==='claw'&&scale)risk=delicate?'moderate':'high';
   if(incident.shape==='paw'&&scale&&/full|heavy|violent/.test(incident.force))risk='potentially_fatal';
   return {...incident,risk,reason:'Pressure, contact area, vulnerable anatomy and relative scale govern injury; no exact damage or consent is assumed.'};
 };
 const commands=()=>{
   const m=last.match(/^\/geometry\s+(?:object|estimate)\s+([a-z_]{3,25})(?:\s*\|\s*(\d+(?:\.\d+)?))?$/i);
   if(m)return {mode:'object',result:estimate(m[1].toLowerCase(),m[2])};
   const compare=last.match(/^\/geometry\s+compare\s+(\d+(?:\.\d+)?)\s*\|\s*(\d+(?:\.\d+)?)$/i);
   if(compare)return {mode:'scale',result:comparative(compare[1],compare[2])};
   const sense=last.match(/^\/geometry\s+sense\s+(lynx|raven|wolf|fox|hare|badger|human)\s*\|\s*(darkness|noise|wind|normal)$/i);
   if(sense)return {mode:'sense',result:reactionToSpecies(sense[1],null,sense[2])};
   const m2=last.match(/^\/geometry\s+contact\s+(paw|claw|fang|hand|tail)\s*\|\s*([a-z_]{3,35})\s*\|\s*([\w. -]{1,45})\s*\|\s*([\w. -]{1,45})$/i);
   if(m2)return {mode:'contact',result:contact(m2[1],m2[2],m2[3],m2[4])};
   return null;
 };
 let assessed=commands();
 const combined=clean(last,1800).toLowerCase();
 if(!assessed&&hasWorldPreset){
   for(const [kind,entry] of Object.entries(nativePatterns)){
     const phrase=kind.replace(/_/g,' ');
     if(combined.includes(phrase) || (kind==='step'&&/\b(stairs|staircase|steps)\b/.test(combined)) ||
        (kind==='door_handle'&&/\b(door|handle|knob)\b/.test(combined))){assessed={mode:'object',result:estimate(kind,null)};break;}
   }
 }
 const activeSpecies=Object.keys({lynx:1,raven:1,wolf:1,fox:1,hare:1,badger:1}).filter(s=>new RegExp('\\b'+s+'\\b').test(combined));
 const scents=activeSpecies.slice(0,2).map(s=>reactionToSpecies(s,null,'normal'));
 const relevant=(worldRatio>1?Object.entries(movement):[]).filter(([k])=>{
   const terms=k.replace(/_/g,' ');
   return combined.includes(terms)||(k==='full_weight_pin'&&/\b(pin|crush|stomp)\b/.test(combined)) ||
    (k==='native_steps'&&/\b(stair|step|climb)\b/.test(combined)) ||
    (k==='native_weapon_parry'&&/\b(rapier|parry|duel)\b/.test(combined));
 }).slice(0,2);
 const live={v:'0.2.0',realm:hasWorldPreset,assessment:assessed,
   anatomy:scents,interactions:relevant.map(([k,v])=>({kind:k,...v})),
   dimensions:hasWorldPreset&&Number(AUTHOR_SIMULATION.scale_ratio)>0?{linear:Number(AUTHOR_SIMULATION.scale_ratio),area_if_similar:Number(AUTHOR_SIMULATION.scale_ratio)**2,volume_if_similar:Number(AUTHOR_SIMULATION.scale_ratio)**3}:null,
   caution:assessed||relevant.length?knowledgeNote:null};
 // Dynamic geometry is not itself a saved event; only the explicit scene and world logs persist.
 write('geometry',live);
}

}

{
  /* AWSE 0.4.0 — society, institutions, trade and information propagation.
     No guessed currency balances or automatic punitive outcomes: all durable
     changes need an explicit player-confirmed event. */
  const previous=parse('society_economy')||{};
  const obj=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};
  const clip=x=>cap(Number(x),-5,5);
  const name=x=>slug(x,40);
  const balances={};
  for(const [actor,vals] of Object.entries(obj(previous.balances)).slice(0,40)){
    if(!actor||!vals||typeof vals!=='object')continue;
    balances[name(actor)]={};
    for(const [currency,amount] of Object.entries(vals).slice(0,8))
      if(Number.isSafeInteger(amount)&&amount>=0&&amount<=1e9)balances[name(actor)][name(currency)]=amount;
  }
  const store={version:'0.4.0',rules:hasWorldPreset?{legal_exception:clean(AUTHOR_SIMULATION.legal_note,300)}:{},
    institutions:hasWorldPreset?{...AUTHOR_SIMULATION.institutions}:obj(previous.institutions),
    balances,reputations:obj(previous.reputations),memberships:obj(previous.memberships),
    witnesses:Array.isArray(previous.witnesses)?previous.witnesses.filter(x=>x&&typeof x.actor==='string').slice(-45):[],
    rumors:Array.isArray(previous.rumors)?previous.rumors.filter(x=>x&&typeof x.id==='string').slice(-35):[],
    transactions:Array.isArray(previous.transactions)?previous.transactions.filter(x=>x&&typeof x.id==='string').slice(-50):[],
    incidents:Array.isArray(previous.incidents)?previous.incidents.filter(x=>x&&typeof x.id==='string').slice(-40):[],
    seen:Array.isArray(previous.seen)?previous.seen.filter(x=>typeof x==='string').slice(-125):[],
    rejections:[],live:{},diagnostics:{}};
  const reject=(reason,description)=>store.rejections.push({reason,description:strip(description).slice(0,130)});
  const sum=b=>Object.values(b).reduce((n,v)=>n+v,0);
  const setBalance=(a,c,amount,at,id)=>{
    a=name(a);c=name(c);amount=Number(amount);
    if(!a||!c||!Number.isSafeInteger(amount)||amount<0||amount>1e9)return reject('invalid_balance',id);
    if(!store.balances[a])store.balances[a]={};
    const before=store.balances[a][c];store.balances[a][c]=amount;
    store.transactions.push({id,kind:'set',actor:a,currency:c,before:before??null,after:amount,at,source:'explicit player command'});
  };
  const transfer=(from,to,c,amount,at,id)=>{
    from=name(from);to=name(to);c=name(c);amount=Number(amount);
    if(!from||!to||from===to||!c||!Number.isSafeInteger(amount)||amount<=0||amount>1e9)
      return reject('invalid_transfer',id);
    const known=store.balances[from]?.[c];
    if(!Number.isSafeInteger(known))return reject('unverified_balance',`${from}.${c} was never established`);
    if(known<amount)return reject('insufficient_funds',`${from}.${c}: available ${known}, requested ${amount}`);
    const received=store.balances[to]?.[c];
    if(!Number.isSafeInteger(received))return reject('unverified_balance',`${to}.${c} was never established`);
    if(received+amount>1e9)return reject('balance_overflow',id);
    store.balances[from][c]-=amount;
    if(!store.balances[to])store.balances[to]={};
    store.balances[to][c]=received+amount;
    store.transactions.push({id,kind:'transfer',from,to,currency:c,amount,at,source:'explicit player command'});
  };
  const rep=(who,faction,value,at)=>{
    who=name(who);faction=name(faction);if(!who||!faction)return;
    if(!store.reputations[who])store.reputations[who]={};
    store.reputations[who][faction]={value:clip(value),at};
  };
  const membership=(who,faction,status,at)=>{
    who=name(who);faction=name(faction);if(!who||!faction)return;
    if(!store.memberships[who])store.memberships[who]={};
    store.memberships[who][faction]={status,at};
  };
  const witnessed=(a,event,detail,at,id)=>{
    a=name(a);event=name(event);if(!a||!event||!detail)return;
    store.witnesses=store.witnesses.filter(x=>!(x.actor===a&&x.event===event));
    store.witnesses.push({id,actor:a,event,detail:strip(detail).slice(0,200),at});
  };
  const inform=(a,b,event,at,id)=>{
    a=name(a);b=name(b);event=name(event);
    const origin=store.witnesses.find(x=>x.actor===a&&x.event===event) ||
      store.rumors.find(x=>x.to===a&&x.event===event);
    if(!origin||!b||a===b)return reject('no_source_witness',`${a} cannot spread an unconfirmed event as a witnessed report`);
    if(store.rumors.some(x=>x.from===a&&x.to===b&&x.event===event))return;
    const detail=strip(origin.detail||origin.content||'reported event').slice(0,180);
    store.rumors.push({id,from:a,to:b,event,content:detail,at,certainty:'reported, not objective fact'});
  };
  const command=(raw,at,id)=>{
    let m=raw.match(/^\/economy\s+set\s+([^|\n]{1,50})\s*\|\s*([a-z]{2,35})\s*\|\s*(\d{1,10})\s*$/i);
    if(m){setBalance(m[1],m[2],m[3],at,id);return true;}
    m=raw.match(/^\/economy\s+transfer\s+([^\n|>]{1,50})\s*->\s*([^|\n]{1,50})\s*\|\s*([a-z]{2,35})\s*\|\s*(\d{1,10})\s*$/i);
    if(m){transfer(m[1],m[2],m[3],m[4],at,id);return true;}
    m=raw.match(/^\/society\s+reputation\s+([^|\n]{1,50})\s*\|\s*([\w -]{1,50})\s*\|\s*([+-]?\d{1,2})\s*$/i);
    if(m){rep(m[1],m[2],m[3],at);return true;}
    m=raw.match(/^\/society\s+faction\s+([^|\n]{1,50})\s*\|\s*([\w -]{1,50})\s*\|\s*(member|ally|rival|opponent|neutral|exiled)\s*$/i);
    if(m){membership(m[1],m[2],m[3].toLowerCase(),at);return true;}
    m=raw.match(/^\/society\s+witness\s+([^|\n]{1,50})\s*\|\s*([^|\n]{1,50})\s*\|\s*([^\n|]{1,220})\s*$/i);
    if(m){witnessed(m[1],m[2],m[3],at,id);return true;}
    m=raw.match(/^\/society\s+rumor\s+([^|\n>]{1,50})\s*->\s*([^|\n]{1,50})\s*\|\s*([^|\n]{1,50})\s*$/i);
    if(m){inform(m[1],m[2],m[3],at,id);return true;}
    m=raw.match(/^\/society\s+incident\s+([^|\n]{1,50})\s*\|\s*([\w-]{2,40})\s*\|\s*([^\n|]{1,230})\s*$/i);
    if(m){const key=name(m[1]);store.incidents=store.incidents.filter(x=>x.key!==key);
      store.incidents.push({id,key,kind:name(m[2]),description:strip(m[3]).slice(0,200),at,status:'reported, unadjudicated'});return true;}
    return false;
  };
  const visited=new Set(store.seen);
  for(let i=0;i<fresh.length;i++){
    const m=fresh[i];if(m.role!=='user'||!/^\/(?:society|economy)\b/i.test(m.text))continue;
    const id=stableKey(m);if(visited.has(id))continue;
    command(m.text,turnOf(m),id);visited.add(id);store.seen.push(id);
  }
  const current=last.toLowerCase(),mentioned=new Set([name(char.chat_name||char.name||'character')]);
  for(const x of [...Object.keys(store.balances),...Object.keys(store.memberships),...Object.keys(store.reputations)]){
    if(current.includes(x.replace(/_/g,' ')))mentioned.add(x);
  }
  const liveBalance=[];
  for(const who of [...mentioned].slice(0,3))if(store.balances[who])
    liveBalance.push(`${who}: ${Object.entries(store.balances[who]).map(([c,amt])=>`${amt} ${c}`).join(', ')}`);
  const witness=store.witnesses.filter(x=>mentioned.has(x.actor)||current.includes(x.event.replace(/_/g,' '))).slice(-3);
  const rumors=store.rumors.filter(x=>mentioned.has(x.to)||mentioned.has(x.from)).slice(-3);
  const legalRelevant=hasWorldPreset&&/\b(?:summon|outsider|pet|law|judge|magistrate|predation|eat|devour|citizen|servant|captive|property|legal)\b/i.test(last);
  const moneyRelevant=/\b(?:crowns|treasury|coins|buy|sale|sold|sell|trade|wage|debt|merchant|tax|exchange)\b/i.test(last);
  const politicsRelevant=/\b(?:council|court|noble|king|queen|prince|princess|duke|faction|alliance|reputation|guild|magistrate|politics)\b/i.test(last);
  store.live={
    institutions:politicsRelevant?Object.values(store.institutions).slice(0,4).map(x=>`${x.name}: ${x.domain}`):[],
    law:legalRelevant?store.rules:undefined,
    known_balances:moneyRelevant?liveBalance:[],
    known_witnesses:witness.map(x=>`${x.actor} witnessed ${x.event}: ${x.detail}`),
    attributed_rumors:rumors.map(x=>`${x.from} told ${x.to} about ${x.event}, uncertain: ${x.content}`),
    principle:'Unknown money, political opinions, jurisdiction and witnesses remain unknown. Laws and consequences must follow evidence, not automatic punishment.'
  };
  store.rejections=store.rejections.slice(-5);
  store.witnesses=store.witnesses.slice(-35);store.rumors=store.rumors.slice(-30);
  store.transactions=store.transactions.slice(-40);store.incidents=store.incidents.slice(-32);
  store.seen=store.seen.slice(-100);
  store.diagnostics={currency:'no invented conversion or balance',balances:Object.keys(store.balances).length,
    witness_records:store.witnesses.length,rumor_reports:store.rumors.length,
    environment:hasWorldPreset?slug(AUTHOR_SIMULATION.world_name||'authored'):'generic'};
  while(JSON.stringify(store).length>15000&&store.seen.length>20)store.seen.shift();
  while(JSON.stringify(store).length>15000&&store.transactions.length>10)store.transactions.shift();
  while(JSON.stringify(store).length>15000&&store.rumors.length>8)store.rumors.shift();
  while(JSON.stringify(store).length>15000&&store.witnesses.length>8)store.witnesses.shift();
  write('society_economy',store);
}

{
  /* AWSE v0.5 — configurable species physiology, dimensionless scale reasoning,
     injury state and conditional action feasibility. Nothing here inflicts an
     injury or resolves an attempted player action by itself. */
  const snapshot=parse('physiology_core')||{};
  const previous=(count>0&&Number(snapshot.lastTurn)>count)?{}:snapshot;
  const physical=parse('physical_core')||{};
  const realm=hasWorldPreset;
  const speciesDB={
    human:{grasp:'fine manipulative fingers',weapons:'none inherent',senses:'human baseline',locomotion:'human bipedal',tail:'none',voice:'human articulation',flight:false},
    lynx:{grasp:'anthropomorphic fingers, paw pads and retractile claws',weapons:'retractile claws and feline fangs',senses:'keen hearing, sensitive whiskers and feline vision',locomotion:'agile feline-derived biped with strong hind limbs',tail:'short, nonprehensile bobtail',voice:'feline muzzle and trilled purr',flight:false},
    raven:{grasp:'dexterous avian-adapted hands or talons as established',weapons:'beak and talons',senses:'avian vision; other senses not automatically enhanced',locomotion:'avian-adapted biped',tail:'tail feathers, not a prehensile tail',voice:'beak articulation and clicks; no mammalian lips',flight:'requires demonstrated anatomy and mass support'},
    wolf:{grasp:'dexterous anthropomorphic paws',weapons:'canine jaws and claws',senses:'strong scent and hearing',locomotion:'powerful limbs and sustained movement',tail:'long expressive tail',voice:'muzzle-dependent guttural consonants',flight:false},
    fox:{grasp:'dexterous anthropomorphic paws',weapons:'canines and claws',senses:'keen hearing and scent',locomotion:'nimble biped',tail:'bushy tail',voice:'quick articulation through pointed muzzle',flight:false},
    hare:{grasp:'anthropomorphic paws',weapons:'powerful kicks, teeth',senses:'long mobile ears and wide vigilance',locomotion:'strong jumping legs',tail:'short',voice:'breathy fast articulation',flight:false},
    rabbit:{grasp:'anthropomorphic paws',weapons:'kicks and teeth',senses:'mobile ears and wide vigilance',locomotion:'hind limb propulsion',tail:'short',voice:'breathy fast articulation',flight:false},
    badger:{grasp:'strong grasping paws',weapons:'digging claws and strong jaws',senses:'ground-oriented senses',locomotion:'powerful low center of mass',tail:'short',voice:'dense throaty articulation',flight:false}
  };
  const actors={};
  const priorActors=previous.actors&&typeof previous.actors==='object'&&!Array.isArray(previous.actors)?previous.actors:{};
  for(const [key,p] of Object.entries(priorActors).slice(-35))if(p&&typeof p==='object'){
    actors[slug(key,45)]={species:slug(p.species||'unknown',30),height_m:Number.isFinite(p.height_m)&&p.height_m>0&&p.height_m<100?p.height_m:null,
      mass_kg:Number.isFinite(p.mass_kg)&&p.mass_kg>0&&p.mass_kg<200000?p.mass_kg:null,notes:clean(p.notes||'',100)};
  }
  const charName=slug(char.chat_name||char.name||'character',45);
  if(realm)for(const a of AUTHOR_SIMULATION.actors){
    if(!a||!a.id)continue;const id=slug(a.id,45);
    actors[id]={species:slug(a.species||'unknown'),height_m:Number(a.height_m)||null,mass_kg:null,notes:clean(a.notes||'',100)};
  }
  if(charName&&!actors[charName])actors[charName]={species:'unknown',height_m:null,mass_kg:null,notes:'not inferred from genre'};
  const conditions=previous.conditions&&typeof previous.conditions==='object'&&!Array.isArray(previous.conditions)?previous.conditions:{};
  const seen=Array.isArray(previous.seen)?previous.seen.filter(x=>typeof x==='string').slice(-135):[];
  const readSet=new Set(seen);
  const sentinels=['unknown','unspecified'];
  const standardHeight=(who)=>{
    const p=actors[slug(who,45)];if(Number.isFinite(p?.height_m)&&p.height_m>0)return p.height_m;
    // Do not assign a default physical height to the player.
    return null;
  };
  const approximate=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?a/b:null;
  const evaluate=(who,target,action,qualifier='')=>{
    const actor=slug(who,45),victim=slug(target,45),verb=slug(action,40);
    const first=actors[actor]||{},second=actors[victim]||{};
    const ratio=approximate(standardHeight(actor),standardHeight(victim));
    const scale=ratio===null?'unverified':ratio>=2.4?'actor much larger':ratio<=0.42?'actor much smaller':'roughly comparable';
    let feasibility='Context-dependent; needs an established technique and environment',risk='moderate';
    const notes=[];const strong=/(?:full(?:\s+body)?\s+weight|crush|forceful|rough|violent|without control|unaided)/i.test(qualifier);
    const careful=/(?:careful|controlled|gently|gentle|support|retracted claws|slow)/i.test(qualifier);
    if(['carry','pick_up','hold','lift'].includes(verb)){
      if(ratio!==null&&ratio<=0.42){feasibility='Impossible unaided under ordinary physical conditions';risk='high';notes.push('A smaller actor needs leverage, equipment, assistance or proven magic to lift a much larger body.');}
      else if(ratio!==null&&ratio>=2.4){feasibility='Possible with controlled grip and sufficient support';risk=careful?'moderate':'high';notes.push('Uneven pressure, body support, head/neck stability and height above ground matter.');}
      else {feasibility='Possible if strength, mass and method allow';risk='moderate';}
    } else if(['pin','press','stomp','crush','sit_on','step_on'].includes(verb)){
      if(ratio!==null&&ratio>=2.4){feasibility='Physically possible; hazardous pressure distribution';risk=strong||['stomp','crush','step_on'].includes(verb)?'critical':'severe';notes.push('Greater linear size may imply disproportionately greater mass only when bodies and density are comparable; compression can be fatal, but the mass is not known.');}
      else if(ratio!==null&&ratio<=0.42){feasibility='Implausible unaided against an alert much larger target';risk='high';notes.push('Leverage, restraints or an impaired opponent could alter the result.');}
      else {feasibility='Context-dependent';risk=strong?'severe':'high';}
    } else if(['bite','claw','scratch','slash','grip'].includes(verb)){
      feasibility='Possible if contact and reach are established';risk=ratio!==null&&ratio>=2.4?'severe':'high';
      notes.push('Dentition, retractile claws, speed, protective equipment and the exact target area determine injury; no wound is automatically applied.');
    } else if(['fall','drop','jump','climb'].includes(verb)){
      feasibility='Possible if route, footholds and landing are established';risk=/high|ledge|table|throne|unassisted|slippery|boot|ledge/i.test(qualifier)?'severe':'moderate';
      notes.push('A native-sized bed, table, stair, threshold or chair can represent a major height to a human. Gravity does not scale down.');
    } else if(['swallow','devour'].includes(verb)){
      feasibility='Anatomical passage not established for whole adult human-sized prey';risk='critical';
      notes.push('Height ratio alone does not imply adequate jaw opening, throat capacity or safe transit. Requires explicit fantasy anatomy or magic rules. No automatic survival or harm assumption.');
    } else if(['speak','hear','communicate','read','write'].includes(verb)){
      feasibility='Channel-dependent';risk='low';
      notes.push('Only world-established translation can convey spoken meaning; literacy, gesture and intent remain distinct. Species articulation and distance affect audibility.');
    } else if(['touch','pet','massage','inspect'].includes(verb)){
      feasibility='Possible with attention to anatomy and contact';risk=ratio!==null&&ratio>=2.4&&!careful?'moderate':'low';
      notes.push('Native paws or hands can perform precise manipulation, but claws, pads, leverage and pressure must be controlled with a smaller body.');
    }
    if(first.species==='raven'&&/fly|flight/.test(verb)){
      feasibility='Flight unverified without wings, support and established canon';risk='high';notes.push('Bird species alone does not guarantee flight at anthropomorphic mass.');
    }
    if(first.species==='lynx'&&/tail/.test(verb))notes.push('Lynx bobtail is nonprehensile; it cannot function as a rope or wrapping limb.');
    if(realm&&ratio!==null&&ratio>=2.4)notes.push('Large vs small scale affects eye level, reachable tools, surfaces, grasp and fall distance.');
    return {actor,target:victim,action:verb,qualifier:clean(qualifier,90),scale,ratio_reference:ratio===null?null:Math.round(ratio*100)/100,
      feasibility,risk,basis:notes.slice(0,5),outcome:'not resolved; do not assert the player acted, was injured or complied',type:'qualitative simulation'};
  };
  const readCommand=line=>{
    let m=line.match(/^\/body\s+actor\s+([\w .-]{1,46})\s*\|\s*(\w{2,22})\s*\|\s*(\d+(?:\.\d{1,2})?)\s*m(?:\s*\|\s*(\d+(?:\.\d{1,2})?)\s*kg)?\s*$/i);
    if(m){const who=slug(m[1],45);if(realm&&AUTHOR_SIMULATION.actors.some(a=>slug(a.id)===who&&a.author_locked===true))return true;
      actors[who]={species:slug(m[2],30),height_m:+m[3],mass_kg:m[4]?+m[4]:null,notes:'explicitly configured'};return true;}
    m=line.match(/^\/body\s+condition\s+([\w .-]{1,42})\s*\|\s*([\w .-]{1,35})\s*\|\s*([^|\n]{1,80})\s*\|\s*([1-5])\s*\|\s*(active|healing|resolved)\s*$/i);
    if(m){const key=slug(m[1],40)+'.'+slug(m[2],35);
      conditions[key]={actor:slug(m[1]),part:slug(m[2]),description:strip(m[3]),severity:+m[4],status:m[5].toLowerCase(),at:count,source:'explicit'};return true;}
    m=line.match(/^\/body\s+check\s+([\w .-]{1,46})\s*->\s*([\w .-]{1,46})\s*\|\s*([\w -]{2,35})(?:\s*\|\s*([^\n]{1,135}))?\s*$/i);
    if(m){latest=evaluate(m[1],m[2],m[3],m[4]||'');return true;}
    if(/^\/body\s+reset\s*$/i.test(line)){
      for(const k of Object.keys(conditions))delete conditions[k];latest=null;return true;
    }
    return false;
  };
  let latest=previous.lastCheck&&typeof previous.lastCheck==='object'?previous.lastCheck:null;
  for(const m of fresh){if(m.role!=='user'||!/^\/body\s+/i.test(m.text))continue;
    const id=stableKey(m);if(readSet.has(id))continue;readSet.add(id);seen.push(id);readCommand(m.text.trim());
  }
  // Natural-language cues are hypothesis-only: resolve direction only when
  // the subject and target appear explicitly, never fabricate an attempted act.
  const low=last.toLowerCase();const concerns=[];
  if(realm&&/\b(?:paw|pin|press|squeeze|crush|stomp|carry|lift|bite|claw|griff|patte|porter|soulever)\b/i.test(low)){
    concerns.push('Check established sizes, pressure, reach, leverage, breathing and fall height; actor/target direction must be established before resolution.');
  }
  if(/\b(?:read|write|letters|glyphs|text|inscription|lire|écrire)\b/i.test(low)&&realm)
    concerns.push('Spoken-language translation does not confer native literacy; determine whether written text was learned or separately translated.');
  if(/\b(?:injured|injury|fracture|bleeding|hurt|blessure|fracture|saigne)\b/i.test(low))
    concerns.push('Do not assign a fresh injury or recovery unless the event establishes it; use species-specific anatomy and available treatment.');
  const active=Object.entries(conditions).filter(([,x])=>x.status!=='resolved').slice(-7);
  const living=Object.entries(actors).filter(([k])=>low.includes(k.replace(/_/g,' '))||k==='user').slice(0,5);
  const live={known_entities:Object.fromEntries(living),active_conditions:Object.fromEntries(active),last_evaluation:latest&&/^\/body\s+check\b/i.test(last)?latest:null,
    concerns:concerns.slice(0,3),principle:'Evaluate feasibility before describing impact. Real natural weapons and scale matter. Simulations are advisory, not automatic player outcomes.'};
  const out={version:'0.5.0',lastTurn:count,mode:realm?slug(AUTHOR_SIMULATION.mode||'authored'):'generic',actors,conditions,seen:seen.slice(-100),lastCheck:latest,live,
    diagnostics:{species_profiles:Object.keys(speciesDB).length,assessments_are_outcome_free:true,real_mass_requires_evidence:true}};
  while(JSON.stringify(out).length>12000&&out.seen.length>25)out.seen.shift();
  write('physiology_core',out);
}


{
  /* AWSE 0.7 — causal interaction planner, not a dice oracle. Physical,
     biological, legal and resource constraints combine without overwriting
     confirmed events or claiming that a hypothetical action happened. */
  const before=parse('interaction_core')||{};
  const history=Array.isArray(before.history)?before.history.filter(x=>x&&typeof x.id==='string').slice(-14):[];
  const seen=Array.isArray(before.seen)?before.seen.filter(x=>typeof x==='string').slice(-75):[];
  const records=before.last&&typeof before.last==='object'?before.last:null;
  const model={version:'0.7.0',lastTurn:count,history,seen,last:records,live:{}};
  if(count&&Number(before.lastTurn)>count){model.history=[];model.seen=[];model.last=null;}
  const physical=parse('physiology_core')||{},society=parse('society_economy')||{};
  const world=parse('world_sim')||{},continuity=parse('world_continuity')||{};
  const actors=physical.actors&&typeof physical.actors==='object'?physical.actors:{};
  const normalize=x=>slug(x,44);
  const height=id=>{
    const a=actors[normalize(id)];
    const real=Number(a?.height_m??a?.height);
    if(Number.isFinite(real)&&real>0&&real<200)return real;
    const authored=AUTHOR_SIMULATION.actors.find(a=>slug(a.id)===normalize(id));if(hasWorldPreset&&Number(authored?.height_m)>0)return Number(authored.height_m);
    return null;
  };
  const classify=(actor,target,action,detail,environment,id,at)=>{
    const a=normalize(actor),b=normalize(target),act=normalize(action);
    if(!a||!b||!act)return null;
    const ha=height(a),hb=height(b),ratio=ha&&hb?ha/hb:null;
    const words=(detail+' '+environment).toLowerCase();
    const magic=/(?:magic:(?!none)\w+|enchantment:(?!none)\w+|spell:(?!none)\w+|levitation|telekinesis)/i.test(words);
    const assistance=magic||/\b(?:harness|rope|pulley|ladder|team|scaffold|crane|platform|assist(?:ed)?|supports?)\b/i.test(words);
    const forceful=/\b(?:crush|full weight|maximum force|sudden|violent|forcefully|without care|slam|fall)\b/i.test(words);
    const hard=/\b(?:stone|marble|granite|rock|tile|metal floor)\b/i.test(words);
    const injury=Object.values(continuity.conditions||{}).filter(x=>x&&x.status!=='resolved').length;
    const out={id,actor:a,target:b,action:act,ratio:ratio?Math.round(ratio*100)/100:null,
      feasibility:'undetermined',risk:'unknown',outcome:'unresolved',assistance,conditions:[],considerations:[],possibleConsequences:[],at};
    if(ratio!==null)out.conditions.push(`Established height ratio ${ratio.toFixed(2)}:1; limb reach, momentum and volume are not interchangeable.`);
    if(assistance)out.conditions.push('Assistance or unusual magic is mentioned; capabilities must be established before declaring success.');
    if(injury)out.considerations.push('Persistent confirmed condition exists; respect it without inventing a new injury.');
    switch(act){
      case 'lift':case 'carry':case 'pick_up':
        if(ratio!==null&&ratio<0.6&&!assistance){out.feasibility='implausible';out.risk='high';out.considerations.push('Smaller actor lacks ordinary leverage and lifting capacity for the much larger target.');}
        else {out.feasibility=ratio===null?'undetermined':'conditional';out.risk=forceful?'high':'moderate';out.considerations.push('Support the torso, joints and breathing; a careful grip differs from a crushing grasp.');}
        break;
      case 'pressure':case 'pin':case 'restrain':case 'trample':
        out.feasibility=ratio===null?'undetermined':ratio>1.6?'physically_possible':'conditional';
        out.risk=ratio!==null&&ratio>1.6?'critical':forceful?'high':'moderate';
        out.considerations.push('Local pressure, airway obstruction and skeletal loading differ from harmless touch.');
        out.possibleConsequences.push('Compression injury or loss of breathing is possible, never automatically applied.');
        if(hard)out.considerations.push('Rigid ground reduces impact absorption and aggravates crushing hazards.');
        break;
      case 'bite':case 'claw':case 'scratch':
        out.feasibility='conditional';out.risk=ratio!==null&&ratio>1.6?'high':'moderate';
        out.considerations.push('Species-specific teeth, beak, claws, sensory range and control determine the nature of contact.');
        out.possibleConsequences.push('A serious wound is possible if forceful contact occurs; consent or injury is not inferred.');break;
      case 'jump':case 'climb':case 'fall':case 'reach':
        out.feasibility='environment_dependent';out.risk=hard?'high':'moderate';
        out.considerations.push('Use absolute heights, ledges, grip points, obstacles and safe landing conditions, not arbitrary ratios.');break;
      case 'trade':case 'pay':case 'buy':
        out.feasibility='resources_and_law_dependent';out.risk='social';
        out.considerations.push('Check established balances, ownership, counterpart acceptance and legally enforceable contract terms.');
        out.possibleConsequences.push('A requested trade is not settled until both parties and amounts are established.');break;
      case 'arrest':case 'punish':case 'escape':case 'negotiate':
        out.feasibility='social_and_environment_dependent';out.risk='contextual';
        out.considerations.push('Authority, guards, available exits, social rank and competing NPC goals can affect options, not predetermine a result.');break;
      case 'read':case 'write':case 'translate':
        out.feasibility='knowledge_dependent';out.risk='low';
        out.considerations.push('Spoken translation does not teach writing; gestures and body signals require interpretation.');break;
      default:
        out.considerations.push('No supported fixed outcome: establish world rules and actor capabilities first.');
    }
    if(hasWorldPreset&&AUTHOR_SIMULATION.legal_note&&['trade','pay','buy','arrest','punish','escape','negotiate'].includes(act)){
      out.conditions.push(clean(AUTHOR_SIMULATION.legal_note,220));
      if(society.rules?.legal_exception)out.considerations.push('Legal permissibility is not universal approval, judicial procedure or guaranteed obedience.');
    }
    if(magic&&out.feasibility==='implausible')out.feasibility='conditional_magic_not_verified';
    out.possibleConsequences=out.possibleConsequences.slice(0,3);out.considerations=out.considerations.slice(0,5);
    return out;
  };
  const used=new Set(model.seen);
  for(let i=0;i<fresh.length;i++){
    const m=fresh[i];if(m.role!=='user'||!/^\/interaction\s+/i.test(m.text))continue;
    const id=stableKey(m);if(used.has(id))continue;
    const parts=m.text.match(/^\/interaction\s+assess\s+([^|\n>]{1,50})\s*->\s*([^|\n]{1,50})\s*\|\s*([a-z_]{2,45})\s*(?:\|\s*([^|\n]{1,150}))?(?:\|\s*([^|\n]{1,150}))?\s*$/i);
    if(!parts)continue;
    const result=classify(parts[1],parts[2],parts[3],parts[4]||'',parts[5]||'',id,turnOf(m));
    if(result){model.last=result;model.history.push({id,actor:result.actor,target:result.target,action:result.action,feasibility:result.feasibility,risk:result.risk,at:count});used.add(id);model.seen.push(id);}
  }
  const topical=/\b(?:carry|lift|paw|grip|claw|bite|press|crush|escape|law|sword|read|write|language|trade|merchant|porter|soulever|patte|écraser|griffer|mordre|fuir|lire|écrire)\b/i.test(last);
  const related=model.last&&(topical||/^\/interaction\b/i.test(last));
  model.live={last:related?{
    action:model.last.action,actor:model.last.actor,target:model.last.target,
    feasibility:model.last.feasibility,risk:model.last.risk,considerations:model.last.considerations.slice(0,3)
  }:null,rule:'Feasibility and risk are not consequences; an action that was proposed or attempted is not a completed injury, capture, payment or consent.'};
  model.history=model.history.slice(-9);model.seen=model.seen.slice(-35);
  while(JSON.stringify(model).length>3800&&model.history.length>2)model.history.shift();
  while(JSON.stringify(model).length>3800&&model.seen.length>8)model.seen.shift();
  write('interaction_core',model);
}


{
  /* v0.6 adaptive core: multi-module capsule, evidence-gated guidance and bounded
     prompt footprint. Entire payload counts toward prompt context: no hidden DB. */

/* AWSE v0.8 — native world adaptation: rule layers activate only when the
   authored scenario defines them or when a directly recognizable canon fits.
   Nothing here creates a successful action, physics override or new world law. */
{
 const scene=String(char.scenario??'').slice(0,35000),profile=String(char.personality??'').slice(0,35000);
 const base=scene.replace(/\[\[URE::[a-z0-9_]+::BEGIN\]\][\s\S]*?\[\[URE::[a-z0-9_]+::END\]\]/gi,'');
 const field=k=>base.match(new RegExp('(?:^|\\n)\\s*'+k+'\\s*:\\s*([^\\n]{1,120})','i'))?.[1]?.trim().toLowerCase()||'';
 const explicit=field('(?:WORLD_GENRE|WORLD_MODE|GENRE)'),modeRaw=field('SIMULATION_MODE');
 const accepted=['contemporary','fantasy','science_fiction','anthropomorphic','social','survival','rpg','supernatural','historical'];
 let genre=accepted.includes(explicit)?explicit:explicit==='sci-fi'?'science_fiction':explicit==='modern'?'contemporary': '';
 // Do not decide based on user chat terms; only author world definition and character sheet.
 if(!genre){genre=hasWorldPreset?slug(AUTHOR_SIMULATION.mode||'unclassified'):/\b(?:modern day|modern world|contemporary setting|ordinary human society)\b/i.test(base+' '+profile)?'contemporary':/\b(?:starship|spaceship|interstellar|space colony)\b/i.test(base+' '+profile)?'science_fiction':/\b(?:anthropomorphic world|anthro society|animalfolk realm)\b/i.test(base+' '+profile)?'anthropomorphic': 'unclassified';}
 const mode=modeRaw==='off'||modeRaw==='disabled'?'off':modeRaw==='social'?'social':modeRaw==='full'?'full':'automatic';
 const disabled=mode==='off';const active=[];
 const add=(id,predicate)=>{if(!disabled&&predicate&&!active.includes(id))active.push(id);};
 const anthro=genre==='anthropomorphic'||/\b(?:anthro society|anthropomorphic citizens|anthropomorphic world)\b/i.test(base);
 const fantasy=genre==='fantasy'||genre==='supernatural';
 const explicitRatio=Number((field('SCALE_RATIO')||'').replace(',','.'));
 const ratio=Number.isFinite(explicitRatio)&&explicitRatio>=1&&explicitRatio<=100?explicitRatio:hasWorldPreset?Number(AUTHOR_SIMULATION.scale_ratio)||null:null;
 add('physical_world',mode!=='social'&&genre!=='unclassified');
 add('social_consequences',mode==='social'||['contemporary','fantasy','social','historical','anthropomorphic','science_fiction'].includes(genre));
 add('anthro_physiology',anthro&&mode!=='social');
 add('magic',fantasy&&mode!=='social');
 add('scifi_technology',genre==='science_fiction'&&mode!=='social');
 add('survival_needs',genre==='survival'&&mode!=='social');
 add('rpg_resolution',genre==='rpg'&&mode!=='social');
 add('size_disparity',ratio!==null&&ratio>=1.5&&mode!=='social');
 const conflicting=[];
 if(mode==='social'&&field('PHYSICS_MODEL'))conflicting.push('Physics mode specified, but SIMULATION_MODE:social disables physical submodels.');
 if(genre==='contemporary'&&/\b(?:magic is forbidden|no magic)\b/i.test(base)&&field('MAGIC_RULES'))conflicting.push('Author must adjudicate contradictory magic definitions; do not create magic effects.');
 const notes=[];
 if(active.includes('size_disparity'))notes.push('Scale affects reach, leverage, furnishings and load; possibility and danger are not an outcome.');
 if(active.includes('anthro_physiology'))notes.push('Species biology and nonverbal cues follow canonical anatomy, not generic human assumptions.');
 if(active.includes('magic'))notes.push('Magic requires an established capability and limitations; it is not a universal exception to physics.');
 if(active.includes('survival_needs'))notes.push('Track needs only when defined and narratively relevant, never infer arbitrary depletion.');
 if(active.includes('scifi_technology'))notes.push('Technology works only with established equipment, access and energy constraints.');
 if(active.includes('rpg_resolution'))notes.push('Use only the world’s defined mechanics; never invent ability scores or dice rolls.');
 const result={version:'0.10.0',genre,mode,active,ratio:active.includes('size_disparity')?ratio:null,conflicts:conflicting.slice(0,2),live:notes.slice(0,2),source:explicit?'author-world-field':hasWorldPreset?'author-template-canon':'conservative-author-text-inference'};
 write('world_adaptation',result);
}

/* Legacy scene and gameplay template: distinct physical / virtual scene
   layers and environmental exposure. Only explicit commands establish new
   facts; in particular, mentioning 'rain' does not automatically wet a body. */
{
 const prev=parse('scene_layers')||{};
 const state={schema:'ure.scene.layers.1',reality:String(prev.reality||'unspecified').slice(0,28),
   biome:clean(prev.biome||'',60),exposure:String(prev.exposure||'unknown'),
   lighting:clean(prev.lighting||'',45),seen:Array.isArray(prev.seen)?prev.seen.filter(x=>typeof x==='string').slice(-25):[]};
 const used=new Set(state.seen);
 for(let i=0;i<fresh.length;i++){
   const m=fresh[i];if(m.role!=='user'||!/^\/worldsim\s+(reality|biome|exposure|light)\s*:/i.test(m.text))continue;
   const key=stableKey(m);if(used.has(key))continue;
   const k=m.text.match(/^\/worldsim\s+(reality|biome|exposure|light)\s*:\s*([^\n]{2,75})$/i);
   if(!k)continue;
   const kind=k[1].toLowerCase(),value=clean(k[2],70).toLowerCase().replace(/\s+/g,'_');
   if(kind==='reality'&&['physical','screen','vr_nonhaptic','vr_haptic','full_dive','dream','illusion'].includes(value))state.reality=value;
   else if(kind==='biome'&&/^[a-z0-9_-]{3,60}$/.test(value))state.biome=value;
   else if(kind==='exposure'&&['exposed','sheltered','partial','unknown'].includes(value))state.exposure=value;
   else if(kind==='light')state.lighting=clean(k[2],45);
   else continue;
   used.add(key);state.seen.push(key);
 }
 state.seen=state.seen.slice(-25);
 const hints=[];
 if(['screen','vr_nonhaptic','dream','illusion'].includes(state.reality))hints.push('Virtual effects do not directly wet or injure real bodies.');
 if(state.reality==='vr_haptic')hints.push('Haptic sensation is not proof of physical injury.');
 if(state.exposure==='sheltered')hints.push('Shelter normally blocks direct rainfall.');
 if(state.biome)hints.push('Setting biome: '+state.biome+'.');
 write('scene_layers',{...state,live:hints.slice(0,2)});
}

/* Legacy text gameplay: explicit player-provided dice arithmetic, not a fake
   random engine. Numerical success is a check result; it does not resolve the
   fictional scene, impose user action, or invent consequences. */
{
 const prev=parse('gameplay_checks')||{};
 const seen=new Set(Array.isArray(prev.seen)?prev.seen.filter(x=>typeof x==='string').slice(-28):[]);
 const history=Array.isArray(prev.history)?prev.history.slice(-5):[];
 let lastCheck=prev.last&&typeof prev.last==='object'?prev.last:null;
 for(let i=0;i<fresh.length;i++){
   const m=fresh[i];if(m.role!=='user'||!/^\/gameplay\s+check\s+/i.test(m.text))continue;
   const k=stableKey(m);if(seen.has(k))continue;
   const x=m.text.match(/^\/gameplay\s+check\s+([\w -]{3,45})\s*\|\s*dc\s+(\d{1,2})\s*\|\s*roll\s+(\d{1,2})\s*\|\s*bonus\s+([+-]?\d{1,2})$/i);
   if(!x)continue;
   const dc=Number(x[2]),roll=Number(x[3]),bonus=Number(x[4]);
   if(dc<1||dc>35||roll<1||roll>20||bonus< -20||bonus>20)continue;
   const total=roll+bonus;
   lastCheck={skill:clean(x[1],45),dc,roll,bonus,total,verdict:total>=dc?'success':'failure',
     storyOutcome:'unresolved',source:'explicit-user-roll',at:turnOf(m)};
   history.push(lastCheck);seen.add(k);
 }
 write('gameplay_checks',{schema:'ure.gameplay.checks.1',last:lastCheck,history:history.slice(-5),seen:[...seen].slice(-28)});
}

  const capsuleId="ure_simulation_v06";
  const owns=["physical_core", "world_sim", "geometry", "society_economy", "physiology_core", "interaction_core", "world_adaptation", "scene_layers", "gameplay_checks"];
  const fields={"physical_core":["config","conditions","entities","environment","ledger","seen"],"world_sim":["scene","calendar","schedule","routines","temporalSeen","positions","resources","consequences","timeline","actors","factions","seen"],"geometry":["lastCheck"],"society_economy":["balances","memberships","reputations","witnesses","rumors","seen","rejections","rules"],"physiology_core":["actors","conditions","seen","lastTurn","lastCheck"],"interaction_core":["last","history","seen","lastTurn"],"world_adaptation":["version","genre","mode","active","ratio","conflicts","live","source"],"scene_layers":["schema","reality","biome","exposure","lighting","seen"],"gameplay_checks":["schema","last","history","seen"]};
  const target=2100;
  const source={};
  for(const id of owns){
    const current=read(id);
    if(!current||current.length>18000)continue;
    try{const o=JSON.parse(current);if(o&&typeof o==='object'&&!Array.isArray(o))source[id]=o;}catch(_){}
  }
  
  // Action evaluation v0.6: feasibility and hazard are not completed outcomes.
  // Interpret only explicit actor-direction commands; natural language is an
  // advisory cue and may describe intention, speculation or a quotation.
  const actors=source.physiology_core?.actors||{};
  const height=(who)=>Number(actors[slug(who)]?.height_m)||(hasWorldPreset?Number(AUTHOR_SIMULATION.actors.find(a=>slug(a.id)===slug(who))?.height_m)||0:0);
  const explicit=last.match(/^\/resolve\s+([\w .-]{1,44})\s*->\s*([\w .-]{1,44})\s*\|\s*([\w -]{3,42})(?:\s*\|\s*([^\n]{1,130}))?\s*$/i);
  let result=null;
  if(explicit){
    const a=slug(explicit[1]),b=slug(explicit[2]),act=slug(explicit[3]),f=(explicit[4]||'').toLowerCase();
    const ah=height(a),bh=height(b),ratio=ah>0&&bh>0?ah/bh:null;
    const aids=/\b(?:rope|lever|winch|pulley|magic|spell|levier|poulie|corde|aide|assist|team)\b/i.test(f);
    let feasibility='undetermined',risk='unknown',reason='Need established actor, physical constraints and environment.';
    if(['lift','carry','raise','soulever','porter'].includes(act)){
      if(ratio!==null){
        if(ratio<0.55&&!aids){feasibility='ordinary unaided lift implausible';risk='high';reason='Reach, leverage and load exceed ordinary assumptions for smaller actor.';}
        else if(ratio>=1.7){feasibility='plausible with adequate grip';risk=/rough|violent|brutal/.test(f)?'high':'moderate';reason='Support, gripping pressure, balance and falls still matter.';}
        else {feasibility='conditional';risk='moderate';reason='Strength and load distribution require evidence.';}
      }
    }else if(['pin','crush','stomp','press','squeeze','immobilize'].includes(act)){
      feasibility=ratio!==null?'physically possible in principle':'unknown';
      risk=ratio!==null&&ratio>=1.7?'critical':'high';reason='Compression and airway risk increase with force and mass; no automatic injury is established.';
    }else if(['read','write','translate'].includes(act)){
      feasibility='knowledge-dependent';risk='low';reason='Speaking translation is independent from literacy; establish learned writing or enchantment.';
    }else if(['jump','climb','fall','escalate'].includes(act)){
      feasibility='environment-dependent';risk='moderate';reason='Absolute ledge height and landing geometry, not only relative size, determine the hazard.';
    }
    result={actor:a,target:b,action:act,ratio:ratio===null?null:Math.round(ratio*100)/100,assistive_tools:aids,feasibility,risk,reason,decision:'unresolved',outcome:'not established'};
  }
  const suggestions=[];
  if(result)suggestions.push(`${result.actor} -> ${result.target} ${result.action}: ${result.feasibility}; risk ${result.risk}. ${result.reason}`);
  else if(hasWorldPreset && Number(AUTHOR_SIMULATION.scale_ratio)>1 && /\b(?:grip|lift|press|carry|pin|claw|bite|paw|fall|soulever|porter|patte|griffe)\b/i.test(last))suggestions.push('Use the configured relative scale and anatomy to assess grip, leverage and risk; never assume an outcome.');
  if(hasWorldPreset && /\b(?:read|write|inscription|letters|glyphs|écrire|lire|traduire)\b/i.test(last))suggestions.push('Spoken translation grants neither literacy nor knowledge of local script.');
  const layerGuidance=(parse('scene_layers')?.live||[]).slice(0,1).join(' ');
  const checkHint=/^\/gameplay\s+check\b/i.test(last)&&source.gameplay_checks?.last?`Check ${source.gameplay_checks.last.skill}: ${source.gameplay_checks.last.total} vs ${source.gameplay_checks.last.dc}, ${source.gameplay_checks.last.verdict}; fictional consequences unresolved.`:'';
  const enhancementHint='[AWSE] '+[checkHint,layerGuidance,...suggestions.slice(0,2)].filter(Boolean).join(' ').slice(0,530);
  if(result)source.physiology_core={...source.physiology_core,lastCheck:result};

  const limiting=(v,depth=0)=>{
    if(depth>7)return null;
    if(typeof v==='string')return v;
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
  for(const [id,allowed] of Object.entries(fields)){
    const src=source[id];if(!src)continue;
    const output={};for(const key of allowed)if(Object.hasOwn(src,key)){const value=limiting(src[key]);if(value===null || (Array.isArray(value)&&!value.length) || (value&&typeof value==='object'&&!Object.keys(value).length))continue;output[key]=value;}
    if(id==='knowledge_core')output.live={claims:[],note:'Scope memories by named knower; never reveal another NPC secret automatically.'};
    if(id==='style_integrity'){output.mode=src.mode||'next_turn_advisory';output.live={...(src.live||{})};if(typeof output.live==='object')for(const k of Object.keys(output.live))if(typeof output.live[k]==='string')output.live[k]=output.live[k].slice(0,110);}
    if(id==='society_economy'){output.rules=src.rules&&typeof src.rules==='object'?{legal_exception:src.rules.legal_exception}:{};output.rejections=(src.rejections||[]).slice(-2).map(x=>({reason:x.reason,description:String(x.description||'').slice(0,90)}));}
    if(id==='world' && Array.isArray(src.lore)) output.lore=src.lore.slice(0,2).map(x=>({id:String(x.id).slice(0,45),content:String(x.content).slice(0,350)}));
    if(id==='world' && typeof src.baseline==='string')output.baseline=src.baseline.slice(0,160);
    if(Object.keys(output).length)b[id]=output;
  }
  const newHint=source.interaction_core?.last?`${source.interaction_core.last.actor}->${source.interaction_core.last.target}: ${source.interaction_core.last.action}; ${source.interaction_core.last.feasibility}; risk ${source.interaction_core.last.risk}; outcome unresolved. `:'';
  const adaptationView=(source.world_adaptation?.live||[]).slice(0,1).join(' ');
  let hint=String((enhancementHint||'')+' '+adaptationView+' '+newHint).slice(0,650);
  // AUTHOR COMMAND EXTENSION — intentionally within this engine's own capsule.
  // The existing engine remains fully functional with `enabled:false`.
  // A command handler returns {state, hint}; neither result confirms a player action.
  // No automatic execution from quoted messages; only a slash command at input start.
  if(AUTHOR_SIMULATION.enabled===true && Array.isArray(AUTHOR_SIMULATION.commands)){
    const priorExt=parse('author_extension')||{};
    let stateExt=priorExt.state&&typeof priorExt.state==='object'&&!Array.isArray(priorExt.state)?priorExt.state:{};
    const resultHints=[];
    for(const entry of AUTHOR_SIMULATION.commands.slice(0,16)){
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
      if(id==='author_extension'||['scene','calendar','config','last','lastCheck','rules'].includes(field))continue;
      if(Array.isArray(v)&&v.length)ranked.push({id,field,kind:'array',size:JSON.stringify(v).length,priority:/seen|read_ids|rumors|spoken/.test(field)?0:/corrections|rejections/.test(field)?1:/journal|events/.test(field)?3:/records|notes|goals|actors|conditions|promises|positions|disputes|findings|history/.test(field)?5:2});
      else if(v&&typeof v==='object'&&Object.keys(v).length>0)ranked.push({id,field,kind:'object',size:JSON.stringify(v).length,priority:/positions|conditions|promises|balances|edges|baseline|facts|agendas|last/.test(field)?6:2});
    }
    ranked.sort((a,b)=>a.priority-b.priority || b.size-a.size);
    for(const r of ranked){const v=b[r.id][r.field];if(r.kind==='array'&&v.length){v.shift();return true;}
      if(r.kind==='object'){const keys=Object.keys(v);if(keys.length){delete v[keys[0]];return true;}}}
    return false;
  };
  let attempts=0;
  while(encoded(packet).length>target && hint.length>120){hint=hint.slice(0,Math.floor(hint.length*.75));packet.g=hint;}
  while(encoded(packet).length>target && attempts++<160){if(!shrink()){hint=hint.slice(0,Math.floor(hint.length*.75));packet.g=hint;if(!hint)break;}}
  if(encoded(packet).length>target)return;
  // Commit only after all owned intermediate blocks have been removed safely.
  for(const id of owns)char.scenario=remove(id);
  if(writeFault)return;
  packet.s=hash(JSON.stringify(packet.b));
  if(encoded(packet).length>target)return;
  if(write(capsuleId,packet))context.character.scenario=char.scenario;
}

})();
