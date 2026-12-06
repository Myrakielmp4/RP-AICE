// JAICE sandbox baseline: independent ES6+ script; no imports, external calls, or globals written.
// This template demonstrates defensive reads and a bounded semantic overlay.
if (typeof context === "object" && context && context.character && context.chat) {
  const message = typeof context.chat.last_message === "string" ? context.chat.last_message : "";
  const scenario = typeof context.character.scenario === "string" ? context.character.scenario : "";
  const clean = scenario.replace(/\n\[Ambient cue: [^\]\r\n]*\]/g, "");
  if (message.trim().length > 0 && /\b(?:hello|bonjour|salut)\b/i.test(message)) {
    const note = "\n[Ambient cue: An NPC may acknowledge a greeting naturally; never decide the player's reply.]";
    if (clean.length + note.length <= 24000) {
      context.character.scenario = clean + note;
    } else if (clean !== scenario) context.character.scenario = clean;
  } else if (clean !== scenario) context.character.scenario = clean;
}
