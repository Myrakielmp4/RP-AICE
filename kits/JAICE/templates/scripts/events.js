// JAICE small world beat; never changes the player's body, thoughts, or decisions.
if (typeof context === "object" && context && context.character && context.chat) {
  const count = Number.isInteger(context.chat.message_count) ? context.chat.message_count : 0;
  const beats = [
    "A distant bell rings once, then the settlement grows quiet.",
    "A courier crosses the square carrying a sealed note.",
    "A loose shutter rattles in the wind before settling."
  ];
  const raw = typeof context.character.scenario === "string" ? context.character.scenario : "";
  const cleaned = raw.replace(/\n\[JAICE_EVENT: [^\]\r\n]*\]/g, "");
  if (count > 3 && Math.random() < 0.08) {
    const event = beats[Math.floor(Math.random() * beats.length)];
    const tag = "\n[JAICE_EVENT: " + event + "]";
    if (cleaned.length + tag.length <= 24000) context.character.scenario = cleaned + tag;
    else if (cleaned !== raw) context.character.scenario = cleaned;
  } else if (cleaned !== raw) context.character.scenario = cleaned;
}
