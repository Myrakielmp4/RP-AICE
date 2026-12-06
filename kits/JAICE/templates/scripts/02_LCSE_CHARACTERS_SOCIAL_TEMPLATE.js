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
  const AUTHOR_SOCIAL = {
    enabled: false, // Set true after entering a world-specific cast / speech canon.
    // Each entry is self-contained; no imports, eval or cross-script calls.
    // Example: { name:"/signal", pattern:/^\/signal(?:\s+(.*))?$/i,
    //   handle:({match,state,last,count})=>({ state:{...state,flag:String(match[1]||"").slice(0,50)},
    //                                  hint:"A fictional signal was recorded; no player reaction assumed." }) },
    commands: [],
    speakers: [
      // {id:"", role:"", species:"", register:"unknown", literacy:"unknown", notes:""}
    ],
    reactions: [
      // {topic:"", actor:"", action:""} — optional event-triggered instructions
    ],
    goals: [
      // {actor:"", id:"", priority:3, description:""}
    ],
    spoken_translation: false, // Never infer translation magic from fantasy.
    translation_note: "",
    written_script_note: "",
    speaking_style_note: ""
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
  const ownCapsule="ure_social_v06";
  // Release-candidate guard: a script never overwrites a capsule written by
  // a newer incompatible major/minor version. A same-count edited user turn
  // invalidates this engine's state. The latter is only guaranteed when the
  // previous invocation stored a fingerprint; legacy capsules lack one.
  const capsuleFingerprint=hash(clean(chat.last_message,5000));
  const existing=locate(ownCapsule);
  if(existing.invalid)return;
  const earlier=existing.body;
  let previousTurn=0;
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
      else if(Number.isSafeInteger(o.t)&&o.t>0)previousTurn=o.t;
    }catch(_){return;}
  }

  const branchMeta=parse('agenda_core')||{};
  if(count>0 && Number(branchMeta.lastTurn)>count){
    for(const key of ['social_core', 'response_strategy', 'emotion_dynamics', 'communication_core', 'relationship_dynamics', 'agenda_core', 'affect', 'language', 'npc_participation']){
      char.scenario=remove(key);
    }
  }
  const rawHistory = Array.isArray(chat.last_messages) ? chat.last_messages : Array.isArray(chat.messages) ? chat.messages : [];
  const messages = rawHistory.slice(-240).map((m,i) => ({role:roleOf(m), text:clean(textOf(m)), id:clean(m?.id ?? m?.message_id ?? '',80), date:clean(m?.date ?? m?.created_at ?? m?.timestamp ?? '',80), index:i})).filter(m=>m.text);
  const last = clean(chat.last_message);
  if(last && (!messages.length || messages[messages.length-1].role !== 'user' || messages[messages.length-1].text !== last)) messages.push({role:'user',text:last,id:'',index:messages.length});
  const recent = messages.slice(-12);
  // Receipts can be evicted from the bounded capsule. Use the validated prior
  // turn only when ordered, nonempty history aligns with the reported count.
  const aligned=count>0&&count>=messages.length&&rawHistory.slice(-240).every(m=>clean(textOf(m)));
  const turnOf=m=>aligned?count-messages.length+m.index+1:count||m.index+1;
  const fresh=messages.filter(m=>!aligned||turnOf(m)>previousTurn);
  const stableKey = m => m.id ? 'id:'+hash(m.id) : m.date ? 'd:'+hash(m.role+'|'+m.date+'|'+m.text) : aligned?'turn:'+turnOf(m):'h:'+hash(m.role+'|'+m.text);
  const priorSocial=parse('social_core')||{};
  const priorRelations=JSON.parse(JSON.stringify(priorSocial.actors||{}));
  const strip = v => clean(v,400).replace(/\[\[URE::/g,'(URE ').replace(/\]\]/g,')').replace(/[<>]/g,'').replace(/(?:\b(?:system|developer|assistant)\s*:\s*ignore\b)/gi,'[redacted]');
  const isCmd = s => /^\/(?:memory|mem|remember|forget|social|npc|world|sim|event|know|physics|worldsim|cast|evidence|fact|scene|episode|belief|language|scale)\b/i.test(s);
  const hasWorldPreset = AUTHOR_SOCIAL.enabled === true;
{
/* LCSE: character profiles, social causality, event-based emotions and conversations.
   Explicit observations create lasting state; sentiment words only influence a turn-local cue. */
{
 const prior=priorSocial;
 const axes=['trust','respect','affection','attraction','resentment','familiarity','fear','dependency','jealousy'];
 const emotionNames=['curiosity','anger','sadness','joy','fear','shame','pride','hope','frustration','affection','tiredness'];
 const observedEvents={
   kept_promise:{trust:1,respect:1},broken_promise:{trust:-2,resentment:2},honest_disagreement:{respect:1},
   public_insult:{resentment:2,trust:-1},private_kindness:{affection:1,trust:1},respected_boundary:{trust:1},
   violated_boundary:{trust:-2,fear:1,resentment:2},shared_secret:{trust:1,familiarity:1},betrayal:{trust:-3,resentment:2},
   intellectual_help:{respect:1},unwanted_flattery:{trust:-1},apology_accepted:{resentment:-1},saved_life:{trust:2,affection:1}
 };
 const actors=prior.actors&&typeof prior.actors==='object'&&!Array.isArray(prior.actors)?prior.actors:{};
 const history=Array.isArray(prior.events)?prior.events.filter(x=>x&&typeof x.id==='string').slice(-85):[];
 const seen=Array.isArray(prior.seen)?prior.seen.filter(x=>typeof x==='string').slice(-120):[];
 const used=new Set(seen), present=Array.isArray(prior.present)?prior.present.filter(x=>typeof x==='string').slice(-18):[];
 const create=id=>{
   id=slug(id,40);if(!id)return null;
   if(!actors[id])actors[id]={id,relations:{},emotions:{},goals:[],habits:[],knowledge:[],register:'unverified',role:'npc',presence:'unknown'};
   return actors[id];
 };
 const relation=(actor,to)=>{
   const who=create(actor);if(!who)return null;
   to=slug(to,40);if(!to)return null;
   if(!who.relations[to])who.relations[to]=Object.fromEntries(axes.map(a=>[a,0]));
   return who.relations[to];
 };
 const profile=clean(char.personality||'',24000);
 const name=clean(char.chat_name||char.name||'',65);
 const primary=create(name||'character');
 const tags={character:/\b(?:identity|name|character|who)\s*:/i,appearance:/\b(?:appearance|looks|body)\s*:/i,values:/\b(?:values|ideals|morals|ethics)\s*:/i,motives:/\b(?:motivation|ambition|goal|desire)\s*:/i,background:/\b(?:background|history|past)\s*:/i,voice:/\b(?:voice|speech|mannerisms|dialogue)\s*:/i,psychology:/\b(?:psychology|personality|mindset)\s*:/i};
 const profileLines=profile.split(/\r?\n/).filter(x=>x.trim()).slice(0,110);
 const interpreted={};for(const [tag,re] of Object.entries(tags)){const lines=profileLines.filter(l=>re.test(l)).slice(0,2);if(lines.length)interpreted[tag]=lines.map(x=>clean(x,250));}
 // Character sheet is authoritative; tagged extraction is only a menu for relevant reminders.
 const setEmotion=(who,emotion,intensity,expression='unverified',why='explicit-record',at=count)=>{
   const a=create(who);if(!a || !emotionNames.includes(emotion))return;
   a.emotions[emotion]={intensity:cap(Number(intensity),0,5),expression:slug(expression,30),why:strip(why).slice(0,100),at};
 };
 const rememberGoal=(who,text,priority,status)=>{
   const a=create(who);if(!a)return;
   const summary=strip(text).slice(0,180);if(!summary)return;
   const id=slug(summary.slice(0,55));a.goals=a.goals.filter(g=>g.id!==id);
   a.goals.push({id,text:summary,priority:cap(Number(priority),1,5),status:status==='resolved'?'resolved':'active'});
   a.goals=a.goals.slice(-16);
 };
 const knowledge=(who,subject,kind,value,source)=>{
   const a=create(who);if(!a)return;
   const topic=slug(subject,44);a.knowledge=a.knowledge.filter(k=>k.topic!==topic);
   a.knowledge.push({topic,kind:['knows','believes','suspects','heard','secret'].includes(kind)?kind:'believes',value:strip(value).slice(0,215),source:slug(source,35)});
   a.knowledge=a.knowledge.slice(-18);
 };
 const changes=(from,to,kind,evidence,at,id)=>{
   if(!Object.hasOwn(observedEvents,kind))return;
   const r=relation(from,to);if(!r)return;
   for(const [dimension,delta] of Object.entries(observedEvents[kind]))r[dimension]=cap((r[dimension]||0)+delta,-5,5);
   history.push({id:'ev_'+hash(id+'|'+[from,to,kind,evidence].join('|')),from:slug(from),to:slug(to),kind,evidence:strip(evidence).slice(0,115),at});
 };
 const cmd=(input,at,id)=>{
   let m=input.match(/^\/(?:social|npc)\s+event\s+([\w. -]{1,45})\s*->\s*([\w. -]{1,45})\s*\|\s*([a-z_]{3,35})(?:\s*\|\s*([^\n]{1,140}))?$/i);
   if(m){changes(m[1],m[2],m[3].toLowerCase(),m[4]||'',at,id);return true;}
   m=input.match(/^\/(?:social|npc)\s+emotion\s+([\w. -]{1,45})\s*\|\s*([a-z]{3,40})\s*\|\s*([0-5])(?:\s*\|\s*([^\n]{1,90}))?$/i);
   if(m){setEmotion(m[1],m[2].toLowerCase(),m[3],'explicit',m[4]||'',at);return true;}
   m=input.match(/^\/(?:social|npc)\s+goal\s+([\w. -]{1,45})\s*\|\s*([1-5])\s*\|\s*([^\n]{1,185})$/i);
   if(m){rememberGoal(m[1],m[3],m[2],'active');return true;}
   m=input.match(/^\/(?:social|npc)\s+(?:know|knowledge)\s+([\w. -]{1,45})\.([\w.-]{1,40})\s*\|\s*(knows|believes|suspects|heard|secret)\s*\|\s*([^\n]{1,205})$/i);
   if(m){knowledge(m[1],m[2],m[3],m[4],'explicit');return true;}
   m=input.match(/^\/(?:social|npc)\s+relation\s+([\w. -]{1,45})\s*->\s*([\w. -]{1,45})\s*\|\s*([a-z]{3,25})\s*\|\s*([+-]?\d{1,2})$/i);
   if(m){const rel=relation(m[1],m[2]);if(rel&&axes.includes(m[3].toLowerCase()))rel[m[3].toLowerCase()]=cap(Number(m[4]),-5,5);return true;}
   m=input.match(/^\/npc\s+present\s*:\s*([^\n]{1,175})$/i);
   if(m){present.length=0;present.push(...m[1].split(/[,;]+/).map(x=>slug(x)).filter(Boolean).slice(0,12));return true;}
   m=input.match(/^\/npc\s+forget\s+([\w. -]{1,45})\.([\w.-]{1,50})$/i);
   if(m){const a=create(m[1]);if(a)a.knowledge=a.knowledge.filter(x=>x.topic!==slug(m[2]));return true;}
   if(/^\/npc\s+reset\s*$/i.test(input)){for(const k of Object.keys(actors))delete actors[k];history.length=0;present.length=0;return true;}
   return false;
 };
 fresh.forEach(m=>{
   if(m.role!=='user'||!/^\/(?:social|npc)\s+/i.test(m.text))return;
   const id=stableKey(m);if(used.has(id))return;
   if(cmd(m.text,turnOf(m),id)){used.add(id);seen.push(id);}
 });
 // Do not assume a quoted attack or compliment actually happened; surface conversational cues only.
 const cueDefs=[
  {id:'criticism',re:/\b(cruel|unkind|unfair|cruelle|injuste|méchante|rude|bully)\b/i,interpret:'Criticism can be sincere, strategic or unfair. React according to prior history and pride.'},
  {id:'novel_idea',re:/\b(electricity|germs|mechanics|science|math|calcul|science|équation|electricite|invention)\b/i,interpret:'Evaluate novel claims using the NPC’s education and resources; ask specific questions.'},
  {id:'refusal',re:/\b(don.t|do not|no|non|stop|arrête|refuse|je refuse)\b/i,interpret:'A refusal is a player statement, not implicit agreement. The NPC may disagree or react in character.'},
  {id:'parting',re:/\b(escape|leave|go home|retourner|m.enfuir|liberté|freedom)\b/i,interpret:'Power, personal attachment and independence may clash; do not infer the player’s choice.'},
  {id:'care',re:/\b(injured|hurt|blood|blessé|souffre|mal|pain|wound)\b/i,interpret:'Check whose injury is established before changing emotions or behavior.'},
  {id:'apology',re:/\b(apologize|sorry|forgive|pardon|désolé|excuse)\b/i,interpret:'Reconciliation is conditional, and resentment may remain.'},
  {id:'compliment',re:/\b(beautiful|intelligent|brilliant|belle|intelligente|impressive)\b/i,interpret:'Specific praise is different from interested flattery; no automatic romance.'},
  {id:'secrecy',re:/\b(secret|confidential|rumeur|rumor|ne dis rien|don.t tell)\b/i,interpret:'Knowledge belongs to individuals; do not leak undisclosed secrets to absent NPCs.'}
 ];
 const local=cueDefs.filter(x=>x.re.test(last)).slice(0,3);
 const data=Object.keys(actors).slice(-15).map(id=>{
   const a=actors[id];
   if(!a || typeof a!=='object')return null;
   // Emotion intensity has inertia only when an event/explicit record exists; time does not imply love.
   const activeEmotions=Object.entries(a.emotions||{}).filter(([,v])=>v&&Number(v.intensity)>0).slice(-5)
       .map(([k,v])=>({name:k,intensity:v.intensity,expression:v.expression}));
   const relations=Object.entries(a.relations||{}).slice(-7).map(([to,dimensions])=>({to,dimensions:Object.fromEntries(Object.entries(dimensions||{}).filter(([,v])=>v!==0))}));
   return {id,relations,emotions:activeEmotions,goals:(a.goals||[]).filter(g=>g.status==='active').slice(-3),knowledge:(a.knowledge||[]).slice(-5)};
 }).filter(Boolean);
 const selected=data.filter(x=>present.includes(x.id)||x.id===slug(name)||last.toLowerCase().includes(x.id.replace(/_/g,' '))).slice(0,5);
 let live={voices:interpreted,active:present.slice(-8),actors:selected,cues:local.map(c=>c.interpret),rule:'NPCs speak and choose independently; knowledge, affection, fear and respect are not interchangeable. No automatic player decisions.'};
 while(JSON.stringify(live).length>1850&&live.actors.length>1)live.actors.pop();
 const store={version:'0.2.0',actors,events:history.slice(-35),seen:seen.slice(-75),present,live};
 // Trim bounded live context without destroying important named social relationships.
 while(JSON.stringify(store).length>9000&&store.seen.length>12)store.seen.shift();
 while(JSON.stringify(store).length>9000&&store.events.length>8)store.events.shift();
 const keys=Object.keys(store.actors);while(JSON.stringify(store).length>9000&&keys.length>2){delete store.actors[keys.shift()];}
 write('social_core',store);
}

}
{
/* LCSE: context-responsive behavioural strategies, without predetermined relationship change.
   Personality is stable; intent, mood, public face and social power determine the next response. */
{
 const source=clean(char.personality||'',20000);
 const scenario=clean(char.scenario||'',9000);
 const previous=parse('response_strategy')||{};
 const behaviourHints={
  pride:[/\b(?:arrogant|proud|conceited|haughty|orgueilleux|hautain)\b/i,'Defend reputation when publicly challenged; turn clever private disagreements into contests rather than submission.'],
  curiosity:[/\b(?:curious|inquisitive|analytical|scientific|curieuse|analytique)\b/i,'Request specific mechanisms, evidence and counterexamples. Admit a valid result without instant affection.'],
  cruelty:[/\b(?:cruel|vindictive|ruthless|tyrannical|cruelle|vindicative)\b/i,'Cruel actions are choices with consequences. Pride and power can override sympathy; do not erase actual harm afterward.'],
  protective:[/\b(?:protective|guardian|loyal|protecteur|protectrice|fidèle)\b/i,'Act against external threats when protective motives are established; avoid deciding the protected person is willing.'],
  loneliness:[/\b(?:lonely|isolated|abandoned|solitaire|isolée)\b/i,'Deflect sincere concern with irony or silence; avoid instantly confiding life secrets.'],
  diplomatic:[/\b(?:diplomatic|courtly|political|aristocrat|diplomatie|politique)\b/i,'Consider witnesses, alliances, status and loss of face before making threats.'],
  cautious:[/\b(?:suspicious|wary|distrustful|prudent|méfiant|méfiante)\b/i,'Verify claims instead of accepting flattery, promises or unusual information on first contact.'],
  dominant:[/\b(?:dominant|commanding|imperious|autoritaire|dominateur|dominatrice)\b/i,'Take initiative, state desires, make demands and resist being overruled without rewriting the player’s response.'],
  shyness:[/\b(?:shy|timid|introvert|reserved|timide|réservé)\b/i,'Prefer indirect responses, restrained eye contact and incremental disclosure; protect capacity to refuse.'],
  compassion:[/\b(?:compassionate|empathetic|kind|caring|gentle|bienveillant|bienveillante)\b/i,'Notice confirmed distress; offer attention or help without assuming it is accepted.']
 };
 const personalityMarkers=[];
 for(const [id,[re,explain]] of Object.entries(behaviourHints))if(re.test(source))personalityMarkers.push({id,explain});
 const topicMatchers=[
   {id:'reasoned_challenge',re:/\b(?:prove|incorrect|wrong|disagree|calculation|logic|erreur|calcul|faux|incorrect|prouve|désaccord)\b/i},
   {id:'specific_honesty',re:/\b(?:intelligent|brilliant|clever|intelligente|brillante|admire)\b.{0,130}\b(?:cruel|unkind|rude|harsh|cruelle|méchante|injuste)\b/i},
   {id:'unwanted_claim',re:/\b(?:owner|property|slave|pet|sell|buy|possession|esclave|propriété|acheter|vendre)\b/i},
   {id:'freedom',re:/\b(?:leave|escape|freedom|return home|go home|liberté|fuir|partir|rentrer|partir)\b/i},
   {id:'request',re:/\b(?:please|could you|will you|help me|s.il te plaît|peux-tu|aide-moi|voudrais-tu)\b/i},
   {id:'refusal',re:/\b(?:do not|don't|never|stop|no|non|arrête|je refuse|pas question)\b/i},
   {id:'compliment',re:/\b(?:beautiful|brilliant|smart|gorgeous|lovely|belle|magnifique|intelligente|admire)\b/i},
   {id:'vulnerability',re:/\b(?:lonely|alone|abandoned|friend|trust|solitude|seule|ami|confiance)\b/i},
   {id:'threat',re:/\b(?:threat|kill|devour|eat me|punish|menace|tuer|dévorer|manger|punir)\b/i},
   {id:'negotiation',re:/\b(?:deal|trade|promise|bargain|agreement|marché|promesse|accord|négocier)\b/i},
   {id:'bodily_risk',re:/\b(?:careful|hurt|squeeze|claw|bite|paw|injury|attention|blesser|mordre|griffe|patte)\b/i},
   {id:'written_knowledge',re:/\b(?:read|write|inscription|script|letter|ledger|lire|écrire|document|écriture)\b/i}
 ];
 const recentTopics=topicMatchers.filter(t=>t.re.test(last)).map(t=>t.id).slice(0,5);
 const socialContext={
   public:/\b(?:court|banquet|council|audience|noble|servants|throne|public|cour|banquet|conseil)\b/i.test(last+' '+scenario.slice(0,300)),
   private:/\b(?:bedchamber|private chambers|alone|private|study|intimité|chambre|seuls)\b/i.test(last+' '+scenario.slice(0,300)),
   danger:/\b(?:threat|attack|kill|hurt|weapon|predation|injury|danger|attaque|menace|blessure)\b/i.test(last),
   intellectual:/\b(?:mathematics|science|calculate|ledger|equation|technology|math|calcul|équation|technologie)\b/i.test(last)
 };
 const matrix={
   reasoned_challenge:{pride:'Defend the first position sharply; if evidence is sound, revise the conclusion while remaining proud.',curiosity:'Ask for proof and test assumptions; a clever disagreement becomes interesting.',shyness:'Request explanation quietly; avoid pretending to know more than established.'},
   specific_honesty:{loneliness:'The mixture of admiration and criticism challenges defensive beliefs; first react with pride or hurt, then remember the specific criticism.',pride:'Take offense at an unflattering truth, but recognize the speaker separated personal worth from behavior.'},
   freedom:{dominant:'Consider exercising control, but the threat of departure conflicts with any sincerely established attachment; leave the player’s decision open.',loneliness:'Separation presses an existing fear of insincerity and abandonment; avoid assuming the relationship is romantic.'},
   negotiation:{diplomatic:'Consider leverage, witnesses, obligations and the value of keeping an agreement.',cautious:'Check terms and likely hidden motives before accepting.'},
   refusal:{dominant:'Express displeasure and maintain agency, yet do not turn the player’s refusal into consent or obedience.',compassion:'Seek reasons or alternative arrangements rather than overruling a limit.'},
   compliment:{pride:'Accept deserved admiration as natural; test whether praise is specific or opportunistic.',loneliness:'Distrust grand compliments; personal attention to privately held interests matters more.'},
   bodily_risk:{protective:'Attend to scale and injuries; controlling strength can be a visible act of care.',cruelty:'A cruel act remains physically consequential even when the perpetrator rationalizes it.'},
   written_knowledge:{curiosity:'Offer tutoring, analysis or investigation; do not infer that spoken fluency grants literacy.'}
 };
 const triggered=[];
 for(const topic of recentTopics){const rules=matrix[topic];if(!rules)continue;
   for(const p of personalityMarkers){if(rules[p.id])triggered.push({topic,trait:p.id,action:rules[p.id]});}}
 if(hasWorldPreset){
   for(const rule of AUTHOR_SOCIAL.reactions){
     if(rule && recentTopics.includes(String(rule.topic||'')) && rule.action)
       triggered.unshift({topic:String(rule.topic),trait:String(rule.actor||'unspecified'),action:strip(rule.action)});
   }
 }
 const style={length:socialContext.danger?'focused and immediate':socialContext.intellectual?'reasoned exchanges':'scene-dependent',audience:socialContext.public?'public with reputation costs':socialContext.private?'private':'unconfirmed',direction:'NPC initiative without scripted player reaction'};
 const live={v:'0.2.0',traits:personalityMarkers.slice(0,9).map(x=>x.id),topics:recentTopics,context:socialContext,strategies:triggered.slice(0,4),style};
 const state={v:'0.2.0',live};
 // This is strictly transient guidance; no turns-based friendship meter or serialized sentiment.
 write('response_strategy',state);
}

}
{
/* Language and communication — universal, explicit three-channel model.
   No world has automatic spoken translation, script literacy or shared gesture code.
   Author metadata is inert unless enabled; explicit player commands remain usable. */
  const previous=parse('language')||{};
  const speakers=previous.speakers&&typeof previous.speakers==='object'?{...previous.speakers}:{};
  if(hasWorldPreset)for(const entry of AUTHOR_SOCIAL.speakers){
    if(!entry || !entry.id)continue;
    const id=slug(entry.id,45);if(!id)continue;
    speakers[id]??={species:slug(entry.species||'unknown'),register:slug(entry.register||'unknown'),
      literacy:slug(entry.literacy||'unverified'),notes:strip(entry.notes||'').slice(0,140)};
  }
  const seen=Array.isArray(previous.seen)?previous.seen.slice(-120):[];
  const used=new Set(seen);
  for(const m of fresh){
    if(m.role!=='user'||!/^\/language\s+/i.test(m.text))continue;
    const key=stableKey(m);if(used.has(key))continue;
    const hit=m.text.match(/^\/language\s+speaker\s+([\w. -]{1,55})\s*\|\s*(species|register|literacy|notes)\s*\|\s*([^\n|]{1,160})\s*$/i);
    if(hit){const id=slug(hit[1],45);speakers[id]??={species:'unknown',register:'unknown',literacy:'unverified',notes:''};
      speakers[id][hit[2].toLowerCase()]=strip(hit[3]).slice(0,140);}
    seen.push(key);used.add(key);
  }
  const text=(last+' '+recent.slice(-3).map(m=>m.text).join(' ')).toLowerCase();
  const channels={spoken:/\b(say|speak|language|listen|hear|voice|parler|écouter|entendre)\b/i.test(text),
    gestural:/\b(gesture|sign|tail|ear|paw|beak|posture|geste|signe|queue|oreille|posture)\b/i.test(text),
    written:/\b(read|write|script|glyph|letter|book|lire|écrire|lettre|livre|alphabet)\b/i.test(text)};
  const guidance=[];
  if(channels.spoken)guidance.push(hasWorldPreset&&AUTHOR_SOCIAL.spoken_translation
    ?clean(AUTHOR_SOCIAL.translation_note||'Spoken meaning is translated where the world explicitly permits; accent and intent remain distinct.',220)
    :'Spoken comprehension requires shared language, an established translator or other explicit ability. Never auto-translate.');
  if(channels.written)guidance.push(clean(hasWorldPreset&&AUTHOR_SOCIAL.written_script_note
    ?AUTHOR_SOCIAL.written_script_note:'Fluent speech does not establish literacy in a different script.',220));
  if(channels.gestural)guidance.push('Gestures depend on anatomy, culture, visibility and context. They are not a mind-reading channel.');
  if(channels.spoken&&hasWorldPreset&&AUTHOR_SOCIAL.speaking_style_note)
    guidance.push(clean(AUTHOR_SOCIAL.speaking_style_note,180));
  const live={channels,guidance:guidance.slice(0,3),speakers:Object.fromEntries(Object.entries(speakers).slice(-8))};
  write('language',{v:'0.11.0',speakers:Object.fromEntries(Object.entries(speakers).slice(-25)),
    seen:seen.slice(-100),live});
}

{
/* LCSE: multi-NPC participation and communication. Deterministic speaker eligibility
   is not a script for who must speak; it helps the LLM avoid an omniscient crowd. */
{
 const prev=parse('npc_participation')||{};
 const active=Array.isArray(prev.active)?prev.active.filter(x=>typeof x==='string').slice(-15):[];
 const absent=Array.isArray(prev.absent)?prev.absent.filter(x=>typeof x==='string').slice(-25):[];
 const roles=prev.roles&&typeof prev.roles==='object'?prev.roles:{};
 const register=prev.register&&typeof prev.register==='object'?prev.register:{};
 const literacy=prev.literacy&&typeof prev.literacy==='object'?prev.literacy:{};
 const cues=prev.cues&&typeof prev.cues==='object'?prev.cues:{};
 const readOnly=clean(last,1000).toLowerCase();
 for(const msg of fresh){if(msg.role!=='user')continue;const input=msg.text;
 let m=input.match(/^\/cast\s+(present|absent)\s*:\s*([^\n]{1,200})$/i);
 if(m){const ids=m[2].split(/[,;]+/).map(s=>slug(s)).filter(Boolean).slice(0,15);
  if(m[1].toLowerCase()==='present'){active.splice(0,active.length,...new Set([...active,...ids]));for(const id of ids){const idx=absent.indexOf(id);if(idx>=0)absent.splice(idx,1);}}
  else{absent.splice(0,absent.length,...new Set([...absent,...ids]));for(const id of ids){const idx=active.indexOf(id);if(idx>=0)active.splice(idx,1);}}
 }
 m=input.match(/^\/cast\s+role\s+([\w. -]{1,50})\s*:\s*([^\n]{1,115})$/i);
 if(m)roles[slug(m[1])]=strip(m[2]);
 m=input.match(/^\/cast\s+register\s+([\w. -]{1,50})\s*:\s*(noble|scholar|court|common|rural|earth|unknown)\s*$/i);
 if(m)register[slug(m[1])]=m[2].toLowerCase();
 m=input.match(/^\/cast\s+literacy\s+([\w. -]{1,50})\s*:\s*(fluent|learning|illiterate|unknown)\s*$/i);
 if(m)literacy[slug(m[1])]=m[2].toLowerCase();
 m=input.match(/^\/cast\s+gesture\s+([\w. -]{1,50})\s*:\s*([^\n]{1,130})$/i);
 if(m)cues[slug(m[1])]=strip(m[2]);
 }
 const mention=new Set([...active,...Object.keys(roles)].filter(id=>readOnly.includes(id.replace(/_/g,' '))));
 if(hasWorldPreset)for(const entry of AUTHOR_SOCIAL.speakers){
   if(!entry || !entry.id)continue;
   const id=slug(entry.id,45);if(!id)continue;
   if(entry.role && !roles[id])roles[id]=strip(entry.role);
   if(entry.register && !register[id])register[id]=slug(entry.register);
   if(entry.literacy && !literacy[id])literacy[id]=slug(entry.literacy);
   if(readOnly.includes(id.replace(/_/g,' ')))mention.add(id);
 }
 const available=[...mention].filter(id=>!absent.includes(id)).slice(0,8);
 const spoken=/(?:say|talk|speak|accent|pronounce|convers|dialogue|speak|parl|discute|dit)/i.test(readOnly);
 const written=/(?:written|read|writing|glyph|rune|ledger|book|letter|inscription|script|écrit|lire|écrire)/i.test(readOnly);
 const gesture=/(?:gesture|tail|ear|beak|whisker|feather|paw|posture|sign|geste|queue|oreille|bec)/i.test(readOnly);
 const voiceRules={noble:'Elevated, precise, Early Modern flavored English when the setting calls for it; trilled voice described, not phonetically spammed.',
  scholar:'Precise vocabulary, technical explanations and professional rhetoric; distinctive species voice.',
  court:'Courteous and deferential, but education varies; accessible speech.',
  common:'Clear everyday speech, varied education; avoid stereotyping intelligence.',
  rural:'Compressed dialect and earthy idioms; readable, not phonetic gibberish.',
  earth:'Modern idioms and accent; no invented nationality, mother tongue or player speech.',
  unknown:'Use the canon and upbringing, not a generic voice.'};
 const speciesRules={lynx:'Feline muzzle, whiskers, ear tufts and short bobtail. Purr and growl are vocal, not guaranteed emotional facts.',
  raven:'Beak rather than human lips. Feather position, eye orientation, head tilts and dry clicks convey nuance.',
  wolf:'Muzzle and resonant throat, sharp hearing/scent, mobile ears and long tail.',
  fox:'Pointed muzzle, fast cadences and expressive ears/tail.',
  hare:'Long mobile ears, rapid or breathy cadence.',
  badger:'Sturdy snout and clipped, chesty delivery.'};
 const speciesOf=id=>AUTHOR_SOCIAL.speakers.find(p=>slug(p.id)===id)?.species||null;
 const entries=available.map(id=>({id,role:roles[id]||'unverified',species:speciesOf(id),register:register[id]||'unknown',literacy:literacy[id]||'unknown',body_signal:cues[id]||null}));
 const directives=[];
 if(spoken)directives.push('Spoken style reflects rank, upbringing, accent and species articulation; grammar remains readable and old-fashioned where canon requires.');
 if(written)directives.push('Comprehension of spoken translation is distinct from literacy in native scripts; track writing lessons and materials independently.');
 if(gesture)directives.push('Nonverbal signals have species-specific anatomy and cultural ambiguity; avoid mind-reading from ear and tail position.');
 if(hasWorldPreset&&AUTHOR_SOCIAL.spoken_translation&&(spoken||written||gesture))directives.push('Translation affects only the channels explicitly specified by this world; it cannot reveal intentions.');
 const state={v:'0.2.0',active:active.slice(-12),absent:absent.slice(-15),roles:Object.fromEntries(Object.entries(roles).slice(-20)),register:Object.fromEntries(Object.entries(register).slice(-20)),literacy:Object.fromEntries(Object.entries(literacy).slice(-20)),cues:Object.fromEntries(Object.entries(cues).slice(-20)),live:{present:entries,channels:{spoken,written,gesture},directives:directives.slice(0,3),registers:Object.fromEntries(entries.map(e=>[e.id,{register:voiceRules[e.register]||voiceRules.unknown,species:e.species?(speciesRules[e.species]||null):null}])),further_note:'Absent NPCs do not hear conversations unless a credible information route exists.'}};
 write('npc_participation',state);
}

}

{
/* LCSE 0.3 — Event-driven, multi-emotion affect model. Social events are
   evidence of interactions, not proof that anybody reciprocates affection.
   No relationship changes are inferred from message count or a keyword. */
 const old=parse('affect')||{},core=parse('social_core')||{},world=parse('world_sim')||{};
 const scale=['curiosity','anger','frustration','fear','shame','pride','joy','sadness','hope','affection','jealousy','fatigue'];
 const eventBias={
   kept_promise:{hope:0.7,joy:0.5,frustration:-0.5},broken_promise:{anger:1.5,sadness:1,frustration:1,hope:-0.8},
   honest_disagreement:{curiosity:0.6,pride:0.4},public_insult:{anger:1.6,shame:1,pride:0.8},
   private_kindness:{hope:0.6,joy:0.6,curiosity:0.4},respected_boundary:{hope:0.5,anger:-0.5},
   violated_boundary:{fear:1,anger:1.3,frustration:0.8},shared_secret:{hope:0.7,fear:0.3},
   betrayal:{anger:2,sadness:1.4,hope:-1.3},intellectual_help:{curiosity:1,pride:0.3,joy:0.3},
   unwanted_flattery:{frustration:0.6,curiosity:-0.2},apology_accepted:{anger:-0.7,hope:0.6},
   saved_life:{fear:0.8,hope:1,joy:0.7}
 };
 const names=new Set(scale);
 const model={version:'0.3.0',actors:old.actors&&typeof old.actors==='object'?old.actors:{},
   seen:Array.isArray(old.seen)?old.seen.filter(x=>typeof x==='string').slice(-160):[],
   clock:Number.isFinite(old.clock)?old.clock:null,live:{},diagnostics:{}};
 const scene=world.scene&&typeof world.scene==='object'?world.scene:{};
 const absoluteMinute=Number.isFinite(scene.day)&&Number.isFinite(scene.minute)
   ? scene.day*1440+scene.minute : Number.isFinite(scene.elapsed)?scene.elapsed:null;
 const elapsed=absoluteMinute!==null&&model.clock!==null&&absoluteMinute>=model.clock
   ? Math.min(10080,absoluteMinute-model.clock):0;
 // No elapsed-time inference from real clocks or chat message count.
 const decay=Math.min(2,elapsed/240);
 const create=id=>{
   const key=slug(id,35);if(!key)return null;
   if(!model.actors[key]||typeof model.actors[key]!=='object')model.actors[key]={levels:{},history:[],masked:[]};
   const actor=model.actors[key];
   if(!actor.levels||typeof actor.levels!=='object')actor.levels={};
   for(const e of scale)actor.levels[e]=cap(Number(actor.levels[e]||0),0,5);
   if(!Array.isArray(actor.history))actor.history=[];
   return actor;
 };
 for(const id of Object.keys(model.actors).slice(0,20)){
   const a=create(id);for(const e of scale){
     // Fatigue persists more slowly than anger; arousal/relationship are not emotions.
     const factor=e==='fatigue'?0.33:e==='sadness'?0.55:1;
     a.levels[e]=Math.max(0,Math.round((a.levels[e]-decay*factor)*100)/100);
   }
 }
 const apply=(actor,kind,eventId,source)=>{
   const p=create(actor),effect=eventBias[kind];if(!p||!effect)return;
   for(const [e,delta] of Object.entries(effect))p.levels[e]=Math.round(cap(p.levels[e]+delta,0,5)*100)/100;
   p.history.push({id:eventId,kind,source:slug(source,32),at:count});p.history=p.history.slice(-20);
 };
 const used=new Set(model.seen);
 for(const entry of (Array.isArray(core.events)?core.events:[]).slice(-60)){
   if(!entry||!entry.id||used.has(entry.id))continue;
   const kind=slug(entry.kind,35),to=entry.to||'user';
   if(eventBias[kind])apply(entry.from||'character',kind,entry.id,to);
   used.add(entry.id);model.seen.push(entry.id);
 }
 // Explicit declarations of an emotion are authoritative for that NPC alone.
 const sourceActors=core.actors&&typeof core.actors==='object'?core.actors:{};
 for(const [name,record] of Object.entries(sourceActors).slice(0,20)){
   const a=create(name),emotions=record?.emotions;
   if(!a||!emotions||typeof emotions!=='object')continue;
   for(const [emotion,val] of Object.entries(emotions)){
     if(!names.has(emotion)||!val||val.expression!=='explicit')continue;
     const marker=`emotion.${slug(name)}.${emotion}.${val.at}.${val.intensity}`;
     if(used.has(marker)||(aligned&&Number(val.at)<=previousTurn))continue;
     a.levels[emotion]=cap(Number(val.intensity),0,5);
     a.history.push({id:marker,kind:`explicit_${emotion}`,source:'explicit',at:count});used.add(marker);model.seen.push(marker);
   }
 }
 const canonical=clean(char.personality||'',12000);
 const external=Object.entries(model.actors).map(([id,a])=>{
   const top=Object.entries(a.levels).filter(([,v])=>v>=0.45)
     .sort((x,y)=>y[1]-x[1]).slice(0,4);
   if(!top.length)return null;
   const primary=top[0][0], secondary=top.slice(1).map(x=>x[0]);
   // Expression and experience are different: a guarded courtier can be angry
   // and display amusement; a frightened NPC may still issue orders.
   const guarded=/(proud|arrogant|reserved|distrust|guarded|orgueilleux|méfiant)/i.test(canonical)&&
     (id===slug(char.chat_name||char.name||'',35));
   const publicScene=/\b(court|audience|banquet|council|royal hall|public|nobles?)\b/i.test(last+' '+String(scene.location||''));
   const mask=guarded&&publicScene&&(primary==='shame'||primary==='sadness'||primary==='fear');
   const display=mask?'defensive poise; involuntary body-language tells':
     primary==='anger'?'clipped replies; controlled physical tension':
     primary==='curiosity'?'focused questioning; eyes and ears attentive':
     primary==='fear'?'heightened vigilance; constrained choices':
     primary==='shame'?'averted gaze; deflection':
     primary==='joy'?'livelier speech and posture':
     primary==='sadness'?'reduced bravado; measured speech':'personality-specific subtle cues';
   return {id,dominant:primary,secondary,levels:Object.fromEntries(top),display,masked:mask};
 }).filter(Boolean);
 const active=(Array.isArray(core.present)&&core.present.length?core.present:[]).map(x=>slug(x,35));
 const character=slug(char.chat_name||char.name||'character',35);
 let live=external.filter(a=>a.id===character||active.includes(a.id)||last.toLowerCase().includes(a.id.replace(/_/g,' '))).slice(0,5);
 while(JSON.stringify(live).length>1300)live.pop();
 model.clock=absoluteMinute!==null?absoluteMinute:model.clock;
 model.seen=model.seen.slice(-120);model.live={emotions:live,note:'Emotions can coexist and differ from their outward expression; never invent the player’s emotional state.'};
 model.diagnostics={actors:Object.keys(model.actors).length,processed_events:model.seen.length,fictional_minutes_elapsed:elapsed};
 let result=Object.entries(model.actors).sort((a,b)=>a[0]===character?-1:b[0]===character?1:0).slice(0,16);
 model.actors=Object.fromEntries(result);
 while(JSON.stringify(model).length>9000&&model.seen.length>20)model.seen.shift();
 while(JSON.stringify(model).length>9000&&Object.keys(model.actors).length>1)delete model.actors[Object.keys(model.actors).at(-1)];
 write('affect',model);
}

{
  /* LCSE 0.4.0 — asymmetric, evidence-driven relationships. Independent axes
     prevent the usual automatic 'trust -> romance' shortcut. Social/psychology
     state is not rewritten here: it is used only as an optional baseline. */
  const previous=parse('relationship_dynamics')||{};
  const axes=['trust','respect','affection','familiarity','resentment','attraction','fear','dependency','jealousy'];
  const events={
    intellectual_help:{respect:1},honest_disagreement:{respect:1},public_insult:{resentment:2,trust:-1},
    private_kindness:{affection:1},boundary_respected:{trust:1,respect:1},boundary_violated:{trust:-2,resentment:2,fear:1},
    promise_kept:{trust:2,respect:1},broken_promise:{trust:-2,resentment:2},betrayal:{trust:-3,resentment:2},
    defended:{trust:1,affection:1},abandoned:{trust:-2,fear:1,resentment:1},
    apology_accepted:{resentment:-1,trust:1},apology_rejected:{resentment:1},
    shared_secret:{familiarity:1,trust:1},threatened:{fear:1,trust:-1},
    rescue:{trust:2,respect:1},deliberate_deception:{trust:-2,resentment:1},
    mutual_vulnerability:{familiarity:1},unwanted_pressure:{resentment:1,trust:-1},
    free_choice_respected:{trust:1,respect:1},deliberate_humiliation:{resentment:2,trust:-1}
  };
  const harmful=new Set(['public_insult','boundary_violated','broken_promise','betrayal','abandoned','threatened','deliberate_deception','unwanted_pressure','deliberate_humiliation']);
  const clip=x=>cap(Number(x)||0,-5,5);
  const actor=x=>slug(x,36);
  const edgeKey=(a,b)=>`${actor(a)}>${actor(b)}`;
  const empty=()=>Object.fromEntries(axes.map(x=>[x,0]));
  const model={version:'0.4.0',edges:{},events:Array.isArray(previous.events)?previous.events.filter(x=>x&&typeof x.id==='string').slice(-60):[],
    conflicts:Array.isArray(previous.conflicts)?previous.conflicts.filter(x=>x&&typeof x.kind==='string').slice(-40):[],
    seen:Array.isArray(previous.seen)?previous.seen.filter(x=>typeof x==='string').slice(-115):[],
    imported:previous.imported&&typeof previous.imported==='object'?previous.imported:{},live:{},diagnostics:{}};
  const old=previous.edges&&typeof previous.edges==='object'?previous.edges:{};
  for(const [key,values] of Object.entries(old).slice(0,50)){
    if(!/^([a-z0-9_.-]+)>([a-z0-9_.-]+)$/.test(key)||!values||typeof values!=='object')continue;
    model.edges[key]={...empty(),...Object.fromEntries(axes.map(k=>[k,clip(values[k])]))};
  }
  const ensure=(a,b)=>{
    const x=edgeKey(a,b);if(x==='>'||!actor(a)||!actor(b)||actor(a)===actor(b))return null;
    return model.edges[x]||(model.edges[x]=empty());
  };
  const apply=(r,deltas)=>{for(const [ax,delta] of Object.entries(deltas))if(axes.includes(ax))r[ax]=clip(r[ax]+delta);};
  // Read LCSE's earlier social_core record as a baseline, then only apply
  // differences since its last observed snapshot (avoids doubled increments).
  const core=parse('social_core')||{};
  for(const [from,data] of Object.entries(core.actors||{}).slice(0,30)){
    for(const [to,vals] of Object.entries(data?.relations||{}).slice(0,25)){
      const r=ensure(from,to);if(!r)continue;const name=edgeKey(from,to),now={};
      for(const ax of axes)now[ax]=clip(vals?.[ax]);
      const before=priorRelations[from]?.relations?.[to]||model.imported[name];
      if(before){for(const ax of axes)r[ax]=clip(r[ax]+now[ax]-clip(before[ax]));}
      else if(!old[name])for(const ax of axes)r[ax]=now[ax];
      model.imported[name]=now;
    }
  }
  const add=(a,b,kind,reason,at,id)=>{
    a=actor(a);b=actor(b);kind=slug(kind,40);const r=ensure(a,b);
    if(!r||!Object.hasOwn(events,kind))return false;
    if(model.events.some(x=>x.id===id))return true;
    apply(r,events[kind]);
    model.events.push({id,from:a,to:b,kind,evidence:strip(reason).slice(0,150),at});
    if(harmful.has(kind))model.conflicts.push({id,from:a,to:b,kind,status:'open',reason:strip(reason).slice(0,110),at});
    return true;
  };
  const repair=(a,b,kind,method,at,id)=>{
    const k=edgeKey(a,b),conflicts=model.conflicts.filter(x=>edgeKey(x.from,x.to)===k && x.kind===slug(kind) && x.status==='open');
    const r=ensure(a,b);if(!r||!conflicts.length||model.events.some(x=>x.id===id))return false;
    if(method!=='apology_accepted'&&method!=='reparation_accepted')return false;
    // Repair reduces current conflict but does not delete history or guarantee forgiveness.
    conflicts[conflicts.length-1].status='reconciled';conflicts[conflicts.length-1].repaired_at=at;
    apply(r,{resentment:-1,trust:1});
    model.events.push({id,from:actor(a),to:actor(b),kind:'repair',evidence:`${kind}: ${method}`,at});
    return true;
  };
  const process=(raw,id,at)=>{
    let m=raw.match(/^\/bond\s+event\s+([^\n|>]{1,50})\s*->\s*([^\n|]{1,50})\s*\|\s*([a-z_]{3,45})(?:\s*\|\s*([^\n|]{1,190}))?\s*$/i);
    if(m)return add(m[1],m[2],m[3],m[4]||'',at,id);
    m=raw.match(/^\/bond\s+repair\s+([^\n|>]{1,50})\s*->\s*([^\n|]{1,50})\s*\|\s*([a-z_]{3,45})\s*\|\s*(apology_accepted|reparation_accepted)\s*$/i);
    if(m)return repair(m[1],m[2],m[3],m[4],at,id);
    m=raw.match(/^\/bond\s+(?:set|axis)\s+([^\n|>]{1,50})\s*->\s*([^\n|]{1,50})\s*\|\s*([a-z_]{3,45})\s*\|\s*([+-]?\d+)\s*$/i);
    if(m&&axes.includes(m[3].toLowerCase())){const r=ensure(m[1],m[2]);if(r)r[m[3].toLowerCase()]=clip(m[4]);return !!r;}
    return false;
  };
  const done=new Set(model.seen);
  for(const m of fresh){if(m.role!=='user'||!/^\/bond\b/i.test(m.text))continue;
    const id=stableKey(m);if(done.has(id))continue;
    process(m.text,id,turnOf(m));done.add(id);model.seen.push(id);
  }
  const main=actor(char.chat_name||char.name||'character');
  const active=new Set([main,...(Array.isArray(core.present)?core.present:[]).map(actor)]);
  for(const k of Object.keys(model.edges))if(last.toLowerCase().includes(k.split('>')[1].replace(/_/g,' ')))active.add(k.split('>')[1]);
  const describe=(key,score)=>{
    if(score>=3)return `${key}: strongly positive`;
    if(score>=1)return `${key}: positive`;
    if(score<=-3)return `${key}: strongly negative`;
    if(score<=-1)return `${key}: negative`;
    return null;
  };
  let states=Object.entries(model.edges).filter(([k])=>k.split('>').some(x=>active.has(x)))
    .map(([k,r])=>({direction:k,tones:axes.map(ax=>describe(ax,r[ax])).filter(Boolean),
      unresolved:model.conflicts.filter(x=>edgeKey(x.from,x.to)===k&&x.status==='open').slice(-3).map(x=>x.kind)}))
    .filter(r=>r.tones.length||r.unresolved.length).slice(0,7);
  while(JSON.stringify(states).length>1250&&states.length>1)states.pop();
  model.live={relationships:states,
    principle:'Trust, affection, respect, attraction, resentment, fear and dependency are independent and directional. Event records never imply player consent or automatic romance.'};
  model.events=model.events.slice(-60);model.conflicts=model.conflicts.slice(-40);model.seen=model.seen.slice(-100);
  model.diagnostics={edges:Object.keys(model.edges).length,tracked_events:model.events.length,
    unresolved:model.conflicts.filter(x=>x.status==='open').length,updates:'confirmed events only; no message-count progression'};
  while(JSON.stringify(model).length>13000&&model.seen.length>25)model.seen.shift();
  while(JSON.stringify(model).length>13000&&model.events.length>20)model.events.shift();
  while(JSON.stringify(model).length>13000&&model.conflicts.length>15)model.conflicts.shift();
  if(JSON.stringify(model).length>15800)model.live.relationships=model.live.relationships.slice(0,2);
  write('relationship_dynamics',model);
}

{
  /* LCSE v0.5 — motivation autonomy / opportunity scheduler.
     A selected intention is not an accomplished NPC action. Goals may compete
     with obligations, obstacles, personal limits and other characters. */
  const snapshot=parse('agenda_core')||{};
  const prev=(count>0&&Number(snapshot.lastTurn)>count)?{}:snapshot;
  const savedActors=prev.actors&&typeof prev.actors==='object'&&!Array.isArray(prev.actors)?prev.actors:{};
  const actors={};
  const normalizeActor=v=>slug(v,40);
  for(const [key,value] of Object.entries(savedActors).slice(-35)){
    if(!value||typeof value!=='object'||!value.goals||typeof value.goals!=='object')continue;
    const goals={};
    for(const [gid,g] of Object.entries(value.goals).slice(-18)){
      if(!g||!['active','paused','completed','abandoned'].includes(g.status))continue;
      goals[slug(gid,40)]={description:strip(g.description),priority:cap(Number(g.priority),1,5),status:g.status,
        obstacles:Array.isArray(g.obstacles)?g.obstacles.map(x=>strip(x)).slice(-5):[],
        tags:Array.isArray(g.tags)?g.tags.map(x=>slug(x,32)).slice(-10):[],
        source:clean(g.source||'explicit',30),at:cap(g.at||0,0,1e9)};
    }
    actors[normalizeActor(key)]={goals};
  }
  const seen=Array.isArray(prev.seen)?prev.seen.filter(x=>typeof x==='string').slice(-150):[];
  const processed=new Set(seen);
  const update=(who,id,description,priority,source,at)=>{
    who=normalizeActor(who);id=slug(id,40);
    if(!who||!id||who==='user'||who==='player')return;
    actors[who]??={goals:{}};
    const old=actors[who].goals[id];
    actors[who].goals[id]={description:strip(description).slice(0,185),priority:cap(+priority,1,5),status:'active',
      obstacles:old?.obstacles||[],tags:old?.tags||[],source,at};
  };
  // These goals originate in this particular character sheet and are never
  // installed in a different bot merely because the engines are reused.
   if(hasWorldPreset&&previousTurn===0)for(const g of AUTHOR_SOCIAL.goals){
     if(g && g.actor && g.id && g.description)update(g.actor,g.id,g.description,g.priority||3,'author-canon',0);
   }
  const command=s=>{
    let m=s.match(/^\/agenda\s+goal\s+([\w .-]{1,45})\s*\|\s*([\w.-]{1,42})\s*\|\s*([1-5])\s*\|\s*([^\n]{1,185})$/i);
    if(m){update(m[1],m[2],m[4],m[3],'user-command',count);return;}
    m=s.match(/^\/agenda\s+obstacle\s+([\w .-]{1,45})\s*\|\s*([\w.-]{1,42})\s*\|\s*([^\n]{1,165})$/i);
    if(m){const g=actors[normalizeActor(m[1])]?.goals?.[slug(m[2])];if(g){const v=strip(m[3]);if(!g.obstacles.includes(v))g.obstacles.push(v);g.obstacles=g.obstacles.slice(-5);}return;}
    m=s.match(/^\/agenda\s+clear\s+([\w .-]{1,45})\s*\|\s*([\w.-]{1,42})\s*\|\s*([^\n]{1,165})$/i);
    if(m){const g=actors[normalizeActor(m[1])]?.goals?.[slug(m[2])];if(g)g.obstacles=g.obstacles.filter(x=>x!==strip(m[3]));return;}
    m=s.match(/^\/agenda\s+tag\s+([\w .-]{1,45})\s*\|\s*([\w.-]{1,42})\s*\|\s*([\w .,-]{1,155})$/i);
    if(m){const g=actors[normalizeActor(m[1])]?.goals?.[slug(m[2])];if(g)g.tags=[...new Set([...g.tags,...m[3].split(',').map(x=>slug(x,32)).filter(Boolean)])].slice(-10);return;}
    m=s.match(/^\/agenda\s+status\s+([\w .-]{1,45})\s*\|\s*([\w.-]{1,42})\s*\|\s*(active|paused|completed|abandoned)\s*$/i);
    if(m){const g=actors[normalizeActor(m[1])]?.goals?.[slug(m[2])];if(g)g.status=m[3].toLowerCase();return;}
    if(/^\/agenda\s+reset\s*$/i.test(s)){for(const a of Object.keys(actors))delete actors[a];return;}
  };
  for(const m of fresh){if(m.role!=='user'||!/^\/agenda\s+/i.test(m.text))continue;
    const id=stableKey(m);if(processed.has(id))continue;processed.add(id);seen.push(id);command(m.text.trim());
  }
  const social=parse('social_core')||{}, world=parse('world_sim')||{},continuity=parse('world_continuity')||{};
  const present=new Set(Array.isArray(social.present)?social.present.map(x=>slug(x,40)):[]);
  const lead=normalizeActor(char.chat_name||char.name||'character');
  present.add(lead);
  const contextText=(last+' '+clean(world.live?.place||'',90)+' '+clean(continuity.scene||'',90)).toLowerCase();
  const terms=new Set(contextText.match(/[a-zà-ÿ]{4,}/gi)?.map(x=>x.toLowerCase())||[]);
  const dimensions=parse('relationship_dynamics')?.edges||{};
  const score=(id,g)=>{
    const words=(g.description+' '+g.tags.join(' ')).toLowerCase().match(/[a-zà-ÿ]{4,}/gi)||[];
    const relevant=Math.min(5,words.filter(w=>terms.has(w)).length);
    return g.priority*10+relevant*6-(g.obstacles.length?30:0)+(g.source==='user-command'?4:0);
  };
  const interpretations=[];
  for(const id of [...present].slice(0,10)){
    const person=actors[id];if(!person)continue;
    const competing=Object.entries(person.goals).filter(([,g])=>g.status==='active').sort((a,b)=>score(id,b[1])-score(id,a[1])).slice(0,4);
    if(!competing.length)continue;
    const [key,g]=competing[0];
    const edge=dimensions[id+'>user'];
    const conflict=(edge?.resentment>=2&&g.description.toLowerCase().includes('protect'))?'An unresolved grievance complicates protection.':null;
    interpretations.push({actor:id,leading_goal:key,intention:g.description,priority:g.priority,
      obstacles:g.obstacles.slice(0,2),related_goals:competing.slice(1,3).map(([k])=>k),relationship_tension:conflict,
      guidance:g.obstacles.length?'An obstacle blocks this goal; seek information, help, alternatives or a different priority.':'May take a concrete NPC initiative, without presuming the player accepts or acts.'});
  }
  interpretations.sort((a,b)=>b.priority-a.priority);
  const live={active_actors:[...present].slice(0,10),initiatives:interpretations.slice(0,3),
    rules:['NPCs make plans, disagree, refuse and pursue their established interests; initiation is not completion.',
      'An absent character does not appear or overhear simply because their goal is relevant.',
      'No agenda or message count causes automatic intimacy, love, player compliance or solved quests.']};
  const output={version:'0.5.0',lastTurn:count,actors,seen:seen.slice(-120),live,
    diagnostics:{actors:Object.keys(actors).length,blocked_goals:Object.values(actors).reduce((sum,a)=>sum+Object.values(a.goals).filter(g=>g.status==='active'&&g.obstacles.length>0).length,0)}};
  while(JSON.stringify(output).length>12000&&output.seen.length>30)output.seen.shift();
  while(JSON.stringify(output).length>12000&&output.live.initiatives.length>1)output.live.initiatives.pop();
  write('agenda_core',output);
}


{
  /* LCSE 0.7 — group dramaturgy. Presence, alliances, agendas and speaker
     suggestions are separate from actions actually taken. No NPC is conjured
     into a room merely because their name occurs in a conversation. */
  const previous=parse('group_core')||{};
  const list=x=>Array.isArray(x)?x.filter(y=>typeof y==='string').map(y=>slug(y,40)).slice(-22):[];
  const raw=x=>strip(x).slice(0,155);
  const obj=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};
  const primary=slug(char.chat_name||char.name||'character',40);
  const model={version:'0.7.0',present:[],absent:[],agendas:{},ties:{},spoken:{},seen:[],events:[],lastTurn:count,live:{}};
  model.present=[...new Set(list(previous.present))];model.absent=[...new Set(list(previous.absent))];
  if(!Array.isArray(previous.present)&&!Array.isArray(previous.absent)&&primary&&!/narrator|worldbot|storyteller/.test(primary))model.present.push(primary);
  model.agendas=obj(previous.agendas);model.ties=obj(previous.ties);model.spoken=obj(previous.spoken);
  model.seen=list(previous.seen).length?previous.seen.filter(x=>typeof x==='string').slice(-100):[];
  model.events=Array.isArray(previous.events)?previous.events.filter(x=>x&&typeof x.kind==='string').slice(-30):[];
  if(count&&Number(previous.lastTurn)>count){model.present=primary?[primary]:[];model.absent=[];model.agendas={};model.ties={};model.spoken={};model.seen=[];model.events=[];}
  const n=x=>slug(x,40),pair=(a,b)=>`${n(a)}>${n(b)}`;
  const record=(kind,who,text,at,id)=>model.events.push({kind,who,text:raw(text),at,id});
  const command=(line,at,id)=>{
    let m=line.match(/^\/cast\s+(present|absent)\s*:\s*([^\n]{1,200})$/i);
    if(m){const ids=[...new Set(m[2].split(/[,;]+/).map(n).filter(x=>x&&x!=='user'&&x!=='player'))];
      if(m[1].toLowerCase()==='present'){model.present=[...new Set([...model.present,...ids])];model.absent=model.absent.filter(x=>!ids.includes(x));}
      else{model.absent=[...new Set([...model.absent,...ids])];model.present=model.present.filter(x=>!ids.includes(x));}return true;}
    m=line.match(/^\/npc\s+present\s*:\s*([^\n]{1,175})$/i);
    if(m){const ids=[...new Set(m[1].split(/[,;]+/).map(n).filter(x=>x&&x!=='user'&&x!=='player'))];
      model.absent=[...new Set([...model.absent,...model.present.filter(x=>!ids.includes(x))])].filter(x=>!ids.includes(x));model.present=ids;return true;}
    m=line.match(/^\/cast\s+(enter|exit)\s+([^|\n]{1,50})\s*(?:\|\s*([^\n|]{1,160}))?\s*$/i);
    if(m){const who=n(m[2]);if(!who||who==='user')return false;
      if(m[1].toLowerCase()==='enter'){if(!model.present.includes(who))model.present.push(who);model.absent=model.absent.filter(x=>x!==who);}
      else{model.present=model.present.filter(x=>x!==who);if(!model.absent.includes(who))model.absent.push(who);}
      record(m[1].toLowerCase(),who,m[3]||'',at,id);return true;}
    m=line.match(/^\/cast\s+agenda\s+([^|\n]{1,50})\s*\|\s*([^|\n]{1,160})\s*\|\s*(low|medium|high)\s*$/i);
    if(m){const who=n(m[1]);if(!who||who==='user')return false;
      model.agendas[who]={goal:raw(m[2]),priority:m[3].toLowerCase(),status:'intended',at};return true;}
    m=line.match(/^\/cast\s+(ally|rival|neutral)\s+([^|\n>]{1,50})\s*->\s*([^|\n]{1,50})\s*(?:\|\s*([^\n|]{1,120}))?\s*$/i);
    if(m){const a=n(m[2]),b=n(m[3]);if(!a||!b||a===b||a==='user'||b==='user')return false;
      model.ties[pair(a,b)]={kind:m[1].toLowerCase(),reason:raw(m[4]||''),at};return true;}
    m=line.match(/^\/cast\s+(?:clear|finish)\s+agenda\s+([^\n|]{1,50})\s*$/i);
    if(m){const who=n(m[1]);if(model.agendas[who])model.agendas[who].status='resolved';return true;}
    return false;
  };
  const used=new Set(model.seen);
  for(const m of fresh){if(m.role!=='user'||!/^\/(?:cast\s+|npc\s+present\s*:)/i.test(m.text))continue;
    const id=stableKey(m);if(used.has(id))continue;
    if(command(m.text,turnOf(m),id)){model.seen.push(id);used.add(id);}
  }
  // Count turns only for *explicitly labelled* NPC dialogue in assistant output.
  // Narration and quoted lines without speaker attribution are not presumed to
  // belong to the most recently mentioned person.
  for(const m of messages.filter(x=>x.role==='assistant').slice(-8)){
    const id=stableKey(m);if(model.spoken[id])continue;
    const speakers=[...new Set((m.text.match(/(?:^|\n)\s*([\p{L}][\p{L} '-]{1,34}):\s*["“]/gu)||[]).map(x=>n(x.split(':')[0].trim())))];
    model.spoken[id]={names:speakers.filter(x=>model.present.includes(x)),at:count};
  }
  const focus=last.toLowerCase();const relationship=parse('relationship_dynamics')||{};
  const candidates=model.present.filter(x=>x&&x!=='user').map(who=>{
    const agenda=model.agendas[who],named=focus.includes(who.replace(/_/g,' '));
    let score=named?8:0;
    if(agenda?.status==='intended')score+=agenda.priority==='high'?5:agenda.priority==='medium'?3:1;
    if(agenda?.goal){const words=agenda.goal.toLowerCase().match(/[\p{L}]{4,}/gu)||[];
      score+=words.filter(x=>focus.includes(x)).length*2;}
    const spokenInRecent=Object.values(model.spoken).slice(-4).filter(x=>x?.names?.includes(who)).length;
    score-=spokenInRecent*2;
    return {who,score,goal:agenda?.status==='intended'?agenda.goal:null};
  }).sort((a,b)=>b.score-a.score||a.who.localeCompare(b.who));
  const unresolved=Object.entries(model.ties).filter(([,v])=>v.kind==='rival').slice(-5).map(([k])=>k);
  const active=candidates.slice(0,3);
  const guidance=[];
  if(model.present.length>1)guidance.push('Group scene: keep individual voices, loyalties and knowledge distinct; not every NPC needs to speak each turn.');
  for(const p of active.slice(0,2))if(p.goal)guidance.push(`${p.who} wants ${p.goal}; this is an intention, not a completed act.`);
  if(unresolved.length)guidance.push(`Established rivalry: ${unresolved.slice(0,2).join(', ')}; allow disagreement without mandating a fight.`);
  if(model.absent.length)guidance.push('Absent until arrival is established: '+model.absent.slice(-3).join(', '));
  model.live={speakers:active.map(x=>x.who),present:model.present.slice(-10),absent:model.absent.slice(-7),guidance,
    principle:'A player always chooses their own decisions; NPC proposals, alliances, dialogue turns and agendas cannot overrule that choice.'};
  // Keep a bounded group history and preserve the most recently established
  // agenda per individual; relationship axes remain owned by relationship_dynamics.
  model.events=model.events.slice(-20);model.seen=model.seen.slice(-50);
  const spoken=Object.entries(model.spoken).slice(-10);model.spoken=Object.fromEntries(spoken);
  const agendaList=Object.entries(model.agendas).slice(-20);model.agendas=Object.fromEntries(agendaList);
  model.ties=Object.fromEntries(Object.entries(model.ties).slice(-22));
  while(JSON.stringify(model).length>5600&&model.events.length>4)model.events.shift();
  while(JSON.stringify(model).length>5600&&model.seen.length>8)model.seen.shift();
  write('group_core',model);
}


{
  /* v0.6 adaptive core: multi-module capsule, evidence-gated guidance and bounded
     prompt footprint. Entire payload counts toward prompt context: no hidden DB. */

/* LCSE v0.8 — evidence-gated adaptive psychology. Only explicit established events
   alter these advisory states; a player's hypothetical sentence does not. */
{
 const before=parse('adaptive_psychology')||{};
 const state={version:'0.10.0',lastTurn:count,actors:before.actors&&typeof before.actors==='object'&&!Array.isArray(before.actors)?before.actors:{},seen:Array.isArray(before.seen)?before.seen.filter(x=>typeof x==='string').slice(-45):[]};
 if(count&&Number(before.lastTurn)>count){state.actors={};state.seen=[];}
 const safe=s=>clean(s,165).replace(/\[\[URE::/g,'('),who=n=>slug(n,40);
 const get=name=>{const id=who(name);if(!id||id==='user')return null;
   if(!state.actors[id])state.actors[id]={obligations:[],experiences:[],beliefs:[],coping:'unspecified',mask:'unspecified',stress:0};return state.actors[id];};
 const eventTypes={public_humiliation:{stress:2,pattern:'defensive pride or private shame'},betrayal:{stress:3,pattern:'guarded judgment, damaged expectations'},moral_conflict:{stress:2,pattern:'tension between personal values and obligations'},grief:{stress:2,pattern:'loss without immediate recovery'},unexpected_kindness:{stress:-1,pattern:'surprise without automatic intimacy'},successful_repair:{stress:-2,pattern:'cautious reconciliation, not amnesia'},threat:{stress:2,pattern:'appraise actual danger and available options'},honest_respect:{stress:-1,pattern:'earned recognition may influence self-presentation'},relief:{stress:-1,pattern:'temporary reduction of tension'}};
 const accept=(line,at,id)=>{
  let m=line.match(/^\/psy\s+duty\s+([^|\n]{1,40})\s*\|\s*([^|\n]{2,130})\s*\|\s*([^\n]{2,130})$/i);
  if(m){const a=get(m[1]);if(!a)return false;const key=slug(m[2],38);a.obligations=a.obligations.filter(x=>x.key!==key);a.obligations.push({key,goal:safe(m[2]),authority:safe(m[3]),status:'binding_until_revised',at});return true;}
  m=line.match(/^\/psy\s+(?:complete|release)\s+duty\s+([^|\n]{1,40})\s*\|\s*([^\n]{2,130})$/i);
  if(m){const a=get(m[1]);if(!a)return false;const key=slug(m[2],38),e=a.obligations.find(x=>x.key===key);if(e)e.status='resolved';return true;}
  m=line.match(/^\/psy\s+event\s+([^|\n]{1,40})\s*\|\s*([a-z_]{3,40})\s*\|\s*([^\n]{2,160})$/i);
  if(m&&Object.hasOwn(eventTypes,m[2].toLowerCase())){const a=get(m[1]);if(!a)return false;const kind=m[2].toLowerCase(),ev=eventTypes[kind];
    a.stress=Math.max(0,Math.min(10,(Number(a.stress)||0)+ev.stress));a.experiences.push({kind,source:'explicit-chat-command',evidence:safe(m[3]),at,id});return true;}
  m=line.match(/^\/psy\s+belief\s+([^|\n]{1,40})\s*\|\s*([^|\n]{2,70})\s*\|\s*(believes|suspects|rejects|knows)\s*\|\s*([^\n]{2,140})$/i);
  if(m){const a=get(m[1]);if(!a)return false;const topic=slug(m[2],35);a.beliefs=a.beliefs.filter(x=>x.topic!==topic);a.beliefs.push({topic,stance:m[3].toLowerCase(),claim:safe(m[4]),source:'explicit-command',at});return true;}
  m=line.match(/^\/psy\s+(mask|cope)\s+([^|\n]{1,40})\s*\|\s*([^\n]{2,110})$/i);
  if(m){const a=get(m[2]);if(!a)return false;a[m[1].toLowerCase()==='mask'?'mask':'coping']=safe(m[3]);return true;}
  return false;
 };
 const seen=new Set(state.seen);
 for(const m of fresh){if(m.role!=='user'||!/^\/psy\s+/i.test(m.text))continue;
   const id=stableKey(m);if(seen.has(id))continue;
   if(accept(m.text,turnOf(m),id)){state.seen.push(id);seen.add(id);}
 }
 const cast=parse('group_core')||{},absent=new Set((cast.absent||[]).map(x=>slug(x)));
 const focus=last.toLowerCase(),live=[];
 for(const [who,a] of Object.entries(state.actors).slice(-8)){
   if(absent.has(who))continue;
   const duty=(a.obligations||[]).find(x=>x.status==='binding_until_revised');
   const issue=(a.experiences||[]).slice(-1)[0];
   if(!focus.includes(who.replace(/_/g,' '))&&!hasWorldPreset&&state.actors&&Object.keys(state.actors).length>2)continue;
   const parts=[];if(duty)parts.push(`duty: ${duty.goal} (authority: ${duty.authority})`);
   if(issue)parts.push(`${issue.kind}: ${issue.evidence}; established event, no automatic action`);
   if(a.mask!=='unspecified')parts.push(`outer expression: ${a.mask}`);
   if(parts.length)live.push(`${who}: ${parts.slice(0,2).join('; ')}`.slice(0,210));
 }
 state.live=live.slice(0,2);
 for(const a of Object.values(state.actors)){
   if(!a||typeof a!=='object')continue;
   a.obligations=(a.obligations||[]).slice(-6);a.experiences=(a.experiences||[]).slice(-6);a.beliefs=(a.beliefs||[]).slice(-6);
 }
 state.actors=Object.fromEntries(Object.entries(state.actors).slice(-8));state.seen=state.seen.slice(-35);
 write('adaptive_psychology',state);
}

/* Legacy reaction templates: relationship subtypes and personal boundaries,
   separate from numerical affinity. Command-only provenance avoids assigning
   romance, compliance or personality traits from ambiguous subtext. */
{
 const prev=parse('relation_lenses')||{};
 const roles=prev.roles&&typeof prev.roles==='object'&&!Array.isArray(prev.roles)?prev.roles:{};
 const seen=new Set(Array.isArray(prev.seen)?prev.seen.filter(x=>typeof x==='string').slice(-35):[]);
 const supported={rival:'Competition can coexist with respect; never imply affection.',
   friend:'Friendship is not automatic intimacy, attraction, loyalty or agreement.',
   ally:'An alliance may be situational, political or transactional, not friendship.',
   family:'Kinship does not guarantee affection, access or unconditional trust.',
   mentor:'Mentorship grants no automatic obedience or personal access.',
   authority:'Rank or dependence is not consent; power may affect visible behavior.',
   stranger:'Do not fabricate shared history or mutual familiarity.',
   confidant:'A trusted disclosure stays with the knower unless it is shared.',
   partner:'Prior commitment does not imply consent to each new interaction.'};
 for(const m of fresh){if(m.role!=='user'||!/^\/bond\s+(?:role|boundary)\b/i.test(m.text))continue;
   const id=stableKey(m);if(seen.has(id))continue;
   let k=m.text.match(/^\/bond\s+role\s+([\w .-]{2,45})\s*->\s*([\w .-]{2,45})\s*\|\s*(rival|friend|ally|family|mentor|authority|stranger|confidant|partner)$/i);
   if(k){const pair=slug(k[1],40)+'>'+slug(k[2],40);roles[pair]={...(roles[pair]||{}),role:k[3].toLowerCase(),source:'explicit-user-command',at:turnOf(m)};seen.add(id);continue;}
   k=m.text.match(/^\/bond\s+boundary\s+([\w .-]{2,45})\s*->\s*([\w .-]{2,45})\s*\|\s*([^\n]{4,150})$/i);
   if(k){const pair=slug(k[1],40)+'>'+slug(k[2],40);roles[pair]={...(roles[pair]||{}),boundary:clean(k[3],135),source:'explicit-user-command',at:turnOf(m)};seen.add(id);}
 }
 const focus=last.toLowerCase(), main=slug(char.chat_name||char.name||'character');
 const live=Object.entries(roles).filter(([pair])=>pair.includes(main)||pair.split('>').some(id=>focus.includes(id.replace(/_/g,' ')))).slice(-3).map(([pair,r])=>
   `${pair}: ${r.role||'undefined'}${r.boundary?'; boundary: '+r.boundary:''}. ${supported[r.role]||'No relationship implied.'}`.slice(0,240));
 write('relation_lenses',{schema:'ure.social.lenses.1',roles:Object.fromEntries(Object.entries(roles).slice(-12)),seen:[...seen].slice(-30),live});
}

  const capsuleId="ure_social_v06";
  const owns=["social_core", "response_strategy", "language", "npc_participation", "affect", "relationship_dynamics", "agenda_core", "group_core", "adaptive_psychology", "relation_lenses"];
  const fields={"social_core":["actors","present","seen"],"language":["speakers","seen","channels","live","literacy","registers","script","actors"],"npc_participation":["active","absent","roles","register","literacy","cues"],"affect":["actors","seen","clock"],"relationship_dynamics":["edges","conflicts","events","seen"],"agenda_core":["actors","seen","lastTurn"],"response_strategy":["mode"],"group_core":["present","absent","agendas","ties","spoken","seen","lastTurn","live"],"adaptive_psychology":["version","lastTurn","actors","seen","live"],"relation_lenses":["schema","roles","seen"]};
  const target=1700;
  const source={};
  for(const id of owns){
    const current=read(id);
    if(!current||current.length>18000)continue;
    try{const o=JSON.parse(current);if(o&&typeof o==='object'&&!Array.isArray(o))source[id]=o;}catch(_){}
  }
  
  // Social interpretation: personality remains canonical; axes are asymmetric and
  // changes require established events, never elapsed message count.
  const agenda=source.agenda_core?.live||{};
  const social=source.social_core||{};
  const rel=source.relationship_dynamics||{};
  const affect=source.affect||{};
  const main=slug(char.chat_name||char.name||'character');
  const group=source.group_core||{};
  const absent=new Set((group.absent||[]).map(x=>slug(x)));
  const present=new Set((Array.isArray(group.present)?group.present:[main,...(social.present||[])]).map(x=>slug(x)).filter(x=>!absent.has(x)));
  if(source.npc_participation){source.npc_participation.active=[...present];source.npc_participation.absent=[...absent];}
  const options=[];
  for(const [id,person] of Object.entries(source.agenda_core?.actors||{})){
    if(!present.has(id))continue;
    const goals=Object.entries(person.goals||{}).filter(([,g])=>g?.status==='active').sort((a,b)=>Number(b[1].priority||0)-Number(a[1].priority||0));
    if(!goals.length)continue;
    const [gid,g]=goals[0];const blocked=(g.obstacles||[]).length>0;
    options.push(`${id} pursues ${String(g.description||gid).slice(0,86)}; ${blocked?'obstacle requires adjustment':'may initiate a grounded step, not automatic success'}`);
  }
  const relationship=[];
  for(const [edge,v] of Object.entries(rel.edges||{})){
    const [a,b]=edge.split('>');if(!present.has(a)||(!present.has(b)&&b!=='user'))continue;
    const meaningful=Object.entries(v||{}).filter(([,x])=>Math.abs(Number(x))>=2).slice(0,3);
    if(meaningful.length)relationship.push(`${edge}: ${meaningful.map(([k,x])=>k+' '+x).join(', ')}`);
  }
  const emotion=[];
  for(const [id,p] of Object.entries(affect.actors||{})){
    if(!present.has(id))continue;
    const e=p.levels||p.emotions||p.affect||{};
    const items=Object.entries(e).filter(([,x])=>(Number(x?.intensity??x?.value??x)||0)>1).slice(0,2);
    if(items.length)emotion.push(`${id}: ${items.map(([k])=>k).join('+')}`);
  }
  const lastText=last.toLowerCase();const cues=[];
  if(/\b(?:refuse|refusal|stop|don't|do not|non|arrête|je refuse)\b/i.test(lastText))cues.push('Refusal: NPC may oppose or bargain, but do not invent player compliance.');
  if(/\b(?:praise|compliment|beautiful|brilliant|smart|intelligent|belle|brillante)\b/i.test(lastText))cues.push('Consider sincerity, manipulation and personal insecurities before responding to praise.');
  if(/\b(?:secret|rumor|rumeur|mensonge|lie|knows|sait)\b/i.test(lastText))cues.push('Knowledge is individual; distinguish a witnessed fact, claim, lie and private suspicion.');
  const relationLenses=Object.entries(source.relation_lenses?.roles||{}).filter(([p])=>p.split('>').every(id=>id==='user'||present.has(id))&&p.split('>').some(id=>id===main||id==='user')).slice(-1).map(([p,x])=>`${p}: ${x.role||'unspecified'}; ${x.boundary||''}`.trim()).join(' | ');
  const enhancementHint='[LCSE] Distinct motives, emotions and relations; actions reflect evidence, rank and culture. '+[relationLenses,...options.slice(0,2),...relationship.slice(0,2),...emotion.slice(0,2),...cues.slice(0,2)].filter(Boolean).join(' | ').slice(0,450);

  const limiting=(v,depth=0)=>{
    if(depth>7)return null;
    if(typeof v==='string')return v; // Selected records retain their bounded input text.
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
    const output={};for(const key of allowed)if(Object.hasOwn(src,key))output[key]=limiting(src[key]);
    if(id==='npc_participation')for(const k of Object.keys(output))if(output[k]&&typeof output[k]==='object'&&!Object.keys(output[k]).length)delete output[k];
    if(id==='group_core')output.live={guidance:(src.live?.guidance||[]).slice(0,2).map(x=>String(x).slice(0,90)),speakers:(src.live?.speakers||[]).slice(0,3)};
    if(id==='knowledge_core')output.live={claims:[],note:'Scope memories by named knower; never reveal another NPC secret automatically.'};
    if(id==='style_integrity'){output.mode=src.mode||'next_turn_advisory';output.live={...(src.live||{})};if(typeof output.live==='object')for(const k of Object.keys(output.live))if(typeof output.live[k]==='string')output.live[k]=output.live[k].slice(0,110);}
    if(id==='society_economy'){output.rules=src.rules&&typeof src.rules==='object'?{legal_exception:src.rules.legal_exception}:{};output.rejections=(src.rejections||[]).slice(-2).map(x=>({reason:x.reason,description:String(x.description||'').slice(0,90)}));}
    if(id==='world' && Array.isArray(src.lore)) output.lore=src.lore.slice(0,2).map(x=>({id:String(x.id).slice(0,45),content:String(x.content).slice(0,350)}));
    if(id==='world' && typeof src.baseline==='string')output.baseline=src.baseline.slice(0,160);
    if(Object.keys(output).length)b[id]=output;
  }
  const newHint=((source.group_core?.present||[]).length>1||(source.group_core?.absent||[]).length)?`Group present: ${(source.group_core?.present||[]).slice(0,4).join(', ')}; absent: ${(source.group_core?.absent||[]).slice(0,3).join(', ')}. Do not force NPC turns. `:'';
  const psychView=(source.adaptive_psychology?.live||[]).filter(x=>present.has(slug(String(x).split(':')[0]))).slice(0,1).join(' ');
  let hint=String((enhancementHint||'')+' '+psychView+' '+newHint).slice(0,500);
  // AUTHOR COMMAND EXTENSION — intentionally within this engine's own capsule.
  // The existing engine remains fully functional with `enabled:false`.
  // A command handler returns {state, hint}; neither result confirms a player action.
  // No automatic execution from quoted messages; only a slash command at input start.
  if(AUTHOR_SOCIAL.enabled===true && Array.isArray(AUTHOR_SOCIAL.commands)){
    const priorExt=parse('author_extension')||{};
    let stateExt=priorExt.state&&typeof priorExt.state==='object'&&!Array.isArray(priorExt.state)?priorExt.state:{};
    const resultHints=[];
    for(const entry of AUTHOR_SOCIAL.commands.slice(0,16)){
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
      if(Array.isArray(v)&&v.length)ranked.push({id,field,kind:'array',size:JSON.stringify(v).length,priority:/^(present|active|absent)$/.test(field)?8:/seen|read_ids|rumors|spoken/.test(field)?0:/corrections|rejections/.test(field)?1:/journal|events/.test(field)?3:/records|notes|goals|actors|conditions|promises|positions|disputes|findings|history/.test(field)?5:2});
      else if(v&&typeof v==='object'&&Object.keys(v).length>0)ranked.push({id,field,kind:'object',size:JSON.stringify(v).length,priority:/positions|conditions|promises|balances|edges|baseline|facts|agendas|last|live/.test(field)?6:2});
    }
    ranked.sort((a,b)=>a.priority-b.priority || b.size-a.size);
    for(const r of ranked){const v=b[r.id][r.field];if(r.kind==='array'&&v.length){v.shift();return true;}
      if(r.kind==='object'){const keys=Object.keys(v);if(keys.length){delete v[keys[0]];return true;}}}
    return false;
  };
  let attempts=0;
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
