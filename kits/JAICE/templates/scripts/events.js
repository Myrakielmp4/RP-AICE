// JAICE small world beat; never changes the player's body, thoughts, or decisions.
if (typeof context === "object" && context && context.character && context.chat && typeof context.character.scenario === "string") {
  const count = Number.isInteger(context.chat.message_count) ? context.chat.message_count : 0;
  const beats = [
    "A distant bell rings once, then the settlement grows quiet.",
    "A courier crosses the square carrying a sealed note.",
    "A loose shutter rattles in the wind before settling."
  ];
  const raw = context.character.scenario;
  const prefix = "[JAICE_EVENT:";
  const owned = beats.map(body => "\n" + prefix + " " + body + "]");
  // Only an exact, single, complete output of this template may be removed.
  const start = raw.indexOf(prefix);
  const previous = start > 0 ? owned.find(tag => raw.slice(start - 1, start - 1 + tag.length) === tag) : undefined;
  const end = previous ? start - 1 + previous.length : -1;
  const safe = start < 0 || (previous && raw.lastIndexOf(prefix) === start &&
    (start < 2 || raw[start - 2] !== "\r") && (end === raw.length || raw[end] === "\n"));
  if (safe) {
    const cleaned = start < 0 ? raw : raw.slice(0, start - 1) + raw.slice(end);
    if (count > 3 && Math.random() < 0.08) {
      const event = beats[Math.floor(Math.random() * beats.length)];
      const tag = "\n[JAICE_EVENT: " + event + "]";
      if (cleaned.length + tag.length <= 24000) context.character.scenario = cleaned + tag;
      else if (cleaned !== raw) context.character.scenario = cleaned;
    } else if (cleaned !== raw) context.character.scenario = cleaned;
  }
}
