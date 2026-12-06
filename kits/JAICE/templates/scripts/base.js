// JAICE sandbox baseline: independent ES6+ script; no imports, external calls, or globals written.
// This template demonstrates defensive reads and a bounded semantic overlay.
if (typeof context === "object" && context && context.character && context.chat && typeof context.character.scenario === "string") {
  const message = typeof context.chat.last_message === "string" ? context.chat.last_message : "";
  const scenario = context.character.scenario;
  const prefix = "[Ambient cue:";
  const owned = ["An NPC may acknowledge a greeting naturally; never decide the player's reply."].map(body => "\n" + prefix + " " + body + "]");
  // Only an exact, single, complete output of this template may be removed.
  const start = scenario.indexOf(prefix);
  const previous = start > 0 ? owned.find(tag => scenario.slice(start - 1, start - 1 + tag.length) === tag) : undefined;
  const end = previous ? start - 1 + previous.length : -1;
  const safe = start < 0 || (previous && scenario.lastIndexOf(prefix) === start &&
    (start < 2 || scenario[start - 2] !== "\r") && (end === scenario.length || scenario[end] === "\n"));
  if (safe) {
    const clean = start < 0 ? scenario : scenario.slice(0, start - 1) + scenario.slice(end);
    if (message.trim().length > 0 && /\b(?:hello|bonjour|salut)\b/i.test(message)) {
      const note = "\n[Ambient cue: An NPC may acknowledge a greeting naturally; never decide the player's reply.]";
      if (clean.length + note.length <= 24000) {
        context.character.scenario = clean + note;
      } else if (clean !== scenario) context.character.scenario = clean;
    } else if (clean !== scenario) context.character.scenario = clean;
  }
}
