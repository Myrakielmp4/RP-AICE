'use strict';
/* JAICE internal QA harness, NOT a JanitorAI script or end-user executable.
   Executes only scripts explicitly supplied to the assistant's local test call.
   Node vm is NOT a hardened security boundary: never run untrusted remote code. */
const vm = require('node:vm');
let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', part => {
  input += part;
  if (input.length > 3000000) { process.stderr.write('Input too large\n'); process.exit(2); }
});
process.stdin.on('end', () => {
  try {
    const req = JSON.parse(input);
    if (!Array.isArray(req.scripts) || !Array.isArray(req.messages) ||
        !req.scripts.length || req.scripts.length > 8 ||
        !req.messages.length || req.messages.length > 120) throw Error('Bad input');
    const limit = Number.isFinite(req.time_ms) ? Math.max(10, Math.min(1000, Math.trunc(req.time_ms))) : 150;
    const start = req.character && typeof req.character === 'object' ? req.character : {};
    const baseline = typeof start.scenario === 'string' ? start.scenario : '';
    const baselinePersonality = typeof start.personality === 'string' ? start.personality : '';
    let persistedScenario = baseline, persistedPersonality = baselinePersonality;
    const turns = [];
    const findings = [];
    const history = [];
    for (let i=0; i<req.messages.length; i++) {
      const last = req.messages[i];
      if (typeof last !== 'string') throw Error('Message must be a string');
      history.push({role:'user', is_user:true, content:last, message:last});
      const character = {...start, scenario:req.persist === false ? baseline : persistedScenario,
                         personality:req.persist === false ? baselinePersonality : persistedPersonality};
      const chat = {last_message:last, lastMessage:last, last_messages:history, lastMessages:history,
                    messages:history, message_count:i+1};
      for (const script of req.scripts) {
        if (!script || typeof script.source !== 'string' || script.source.length > 400000) throw Error('Invalid script');
        const sandbox = {context:{character,chat}};
        try {
          vm.runInNewContext(script.source,sandbox,{timeout:limit,
            contextCodeGeneration:{strings:false,wasm:false},filename:String(script.name||'sandbox.js').slice(0,100)});
        } catch (e) {
          findings.push({rule:'SIM_RUNTIME_ERROR',severity:'blocking',turn:i+1,script:String(script.name||'sandbox.js').slice(0,100),
                         message:String(e && e.message || e).slice(0,500)});
        }
      }
      persistedScenario = typeof character.scenario === 'string' ? character.scenario : baseline;
      persistedPersonality = typeof character.personality === 'string' ? character.personality : baselinePersonality;
      turns.push({turn:i+1,scenario:persistedScenario,scenario_bytes:Buffer.byteLength(persistedScenario,'utf8'),
                  personality:persistedPersonality,personality_bytes:Buffer.byteLength(persistedPersonality,'utf8')});
    }
    process.stdout.write(JSON.stringify({success:findings.length===0,turns,findings}));
  } catch(e) {
    process.stderr.write(String(e && e.stack || e).slice(0,800)+'\n');process.exitCode=1;
  }
});
