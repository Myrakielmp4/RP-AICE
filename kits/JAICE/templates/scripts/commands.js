// JAICE semantic commands; only writes scenario, never edits chat history or player agency.
if (typeof context === "object" && context && context.character && context.chat) {
  const input = typeof context.chat.last_message === "string" ? context.chat.last_message.trim() : "";
  const commands = {
    "/status": "Summarize observable location, NPC activity, and unresolved hazards without inventing the player's feelings.",
    "/recap": "Summarize only verified past events. Label uncertain details as uncertain.",
    "/options": "Present plausible opportunities without choosing one on behalf of the player."
  };
  const key = input.toLowerCase();
  const current = typeof context.character.scenario === "string" ? context.character.scenario : "";
  const clean = current.replace(/\n\[JAICE_COMMAND: [^\]\r\n]*\]/g, "");
  if (Object.prototype.hasOwnProperty.call(commands, key)) {
    const note = "\n[JAICE_COMMAND: " + commands[key] + "]";
    if (clean.length + note.length <= 24000) context.character.scenario = clean + note;
    else if (clean !== current) context.character.scenario = clean;
  } else if (clean !== current) context.character.scenario = clean;
}
