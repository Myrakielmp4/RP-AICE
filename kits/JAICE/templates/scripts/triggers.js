// JAICE trigger table: conditional, bounded, no user-action assumption.
if (typeof context === "object" && context && context.character && context.chat && typeof context.character.scenario === "string") {
  const latest = typeof context.chat.last_message === "string" ? context.chat.last_message.toLowerCase() : "";
  const rules = [
    { pattern: /\b(?:storm|temp[eê]te)\b/i, line: "Weather may be unsettled; describe observable conditions before consequences." },
    { pattern: /\b(?:apologize|sorry|pardon)\b/i, line: "An NPC may consider an apology, but reconciliation is not automatic." },
    { pattern: /\b(?:trade|march[eé])\b/i, line: "Merchants pursue their own prices and interests; avoid effortless agreement." }
  ];
  const match = rules.find(rule => rule.pattern.test(latest));
  const current = context.character.scenario;
  const prefix = "[JAICE_TRIGGER:";
  const owned = rules.map(rule => rule.line).map(body => "\n" + prefix + " " + body + "]");
  // Only an exact, single, complete output of this template may be removed.
  const start = current.indexOf(prefix);
  const previous = start > 0 ? owned.find(tag => current.slice(start - 1, start - 1 + tag.length) === tag) : undefined;
  const end = previous ? start - 1 + previous.length : -1;
  const safe = start < 0 || (previous && current.lastIndexOf(prefix) === start &&
    (start < 2 || current[start - 2] !== "\r") && (end === current.length || current[end] === "\n"));
  if (safe) {
    const cleaned = start < 0 ? current : current.slice(0, start - 1) + current.slice(end);
    if (match) {
      const marker = "\n[JAICE_TRIGGER: " + match.line + "]";
      if (cleaned.length + marker.length <= 24000) context.character.scenario = cleaned + marker;
      else if (cleaned !== current) context.character.scenario = cleaned;
    } else if (cleaned !== current) context.character.scenario = cleaned;
  }
}
