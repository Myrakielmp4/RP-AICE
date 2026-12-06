// JAICE trigger table: conditional, bounded, no user-action assumption.
if (typeof context === "object" && context && context.character && context.chat) {
  const latest = typeof context.chat.last_message === "string" ? context.chat.last_message.toLowerCase() : "";
  const rules = [
    { pattern: /\b(?:storm|temp[eê]te)\b/i, line: "Weather may be unsettled; describe observable conditions before consequences." },
    { pattern: /\b(?:apologize|sorry|pardon)\b/i, line: "An NPC may consider an apology, but reconciliation is not automatic." },
    { pattern: /\b(?:trade|march[eé])\b/i, line: "Merchants pursue their own prices and interests; avoid effortless agreement." }
  ];
  const match = rules.find(rule => rule.pattern.test(latest));
  const current = typeof context.character.scenario === "string" ? context.character.scenario : "";
  const cleaned = current.replace(/\n\[JAICE_TRIGGER: [^\]\r\n]*\]/g, "");
  if (match) {
    const marker = "\n[JAICE_TRIGGER: " + match.line + "]";
    if (cleaned.length + marker.length <= 24000) context.character.scenario = cleaned + marker;
    else if (cleaned !== current) context.character.scenario = cleaned;
  } else if (cleaned !== current) context.character.scenario = cleaned;
}
