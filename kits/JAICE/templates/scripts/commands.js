// JAICE semantic commands; only writes scenario, never edits chat history or player agency.
if (typeof context === "object" && context && context.character && context.chat && typeof context.character.scenario === "string") {
  const input = typeof context.chat.last_message === "string" ? context.chat.last_message.trim() : "";
  const commands = {
    "/status": "Summarize observable location, NPC activity, and unresolved hazards without inventing the player's feelings.",
    "/recap": "Summarize only verified past events. Label uncertain details as uncertain.",
    "/options": "Present plausible opportunities without choosing one on behalf of the player."
  };
  const key = input.toLowerCase();
  const current = context.character.scenario;
  const prefix = "[JAICE_COMMAND:";
  const owned = Object.values(commands).map(body => "\n" + prefix + " " + body + "]");
  // Only an exact, single, complete output of this template may be removed.
  const start = current.indexOf(prefix);
  const previous = start > 0 ? owned.find(tag => current.slice(start - 1, start - 1 + tag.length) === tag) : undefined;
  const end = previous ? start - 1 + previous.length : -1;
  const safe = start < 0 || (previous && current.lastIndexOf(prefix) === start &&
    (start < 2 || current[start - 2] !== "\r") && (end === current.length || current[end] === "\n"));
  if (safe) {
    const clean = start < 0 ? current : current.slice(0, start - 1) + current.slice(end);
    if (Object.prototype.hasOwnProperty.call(commands, key)) {
      const note = "\n[JAICE_COMMAND: " + commands[key] + "]";
      if (clean.length + note.length <= 24000) context.character.scenario = clean + note;
      else if (clean !== current) context.character.scenario = clean;
    } else if (clean !== current) context.character.scenario = clean;
  }
}
