// Bounded scenario memory. Persistence is not guaranteed by the platform.
// /remember key: value; /forget key. Only an unambiguous, valid owned capsule is edited.
if (typeof context === "object" && context && context.character && context.chat) {
  const open = "\n[JAICE_MEMORY_V1]";
  const close = "[/JAICE_MEMORY_V1]";
  const initial = typeof context.character.scenario === "string" ? context.character.scenario : "";
  const start = initial.indexOf(open);
  const end = start < 0 ? -1 : initial.indexOf(close, start + open.length);
  const validKey = k => /^[A-Za-z0-9_-]{1,28}$/.test(k) && !["__proto__", "constructor", "prototype"].includes(k);
  let facts = Object.create(null);
  let valid = start < 0 ? !initial.includes(close) : end > start && initial.lastIndexOf(open) === start && initial.lastIndexOf(close) === end;
  if (valid && start >= 0) {
    try {
      const parsed = JSON.parse(initial.slice(start + open.length, end));
      valid = parsed !== null && typeof parsed === "object" && !Array.isArray(parsed);
      if (valid) {
        const entries = Object.entries(parsed);
        valid = entries.length <= 8 && entries.every(([k,v]) => validKey(k) && typeof v === "string" && v.length <= 160);
        if (valid) for (const [k,v] of entries) facts[k] = v;
      }
    } catch (err) { valid = false; }
  }
  const text = typeof context.chat.last_message === "string" ? context.chat.last_message.trim() : "";
  const remember = text.match(/^\/remember\s+([A-Za-z0-9_-]{1,28})\s*:\s*(.{1,160})$/i);
  const forget = text.match(/^\/forget\s+([A-Za-z0-9_-]{1,28})$/i);
  const add = remember && validKey(remember[1]) && remember[2].trim();
  const remove = forget && validKey(forget[1]);
  if (valid && (add || remove)) {
    // Keep authored facts; refuse a ninth key rather than silently evicting one.
    if (add && (Object.prototype.hasOwnProperty.call(facts, remember[1]) || Object.keys(facts).length < 8)) facts[remember[1]] = remember[2].trim();
    if (remove) delete facts[forget[1]];
    const base = start >= 0 ? initial.slice(0, start) + initial.slice(end + close.length) : initial;
    // Escape delimiters inside JSON values without altering their decoded content.
    const serialized = JSON.stringify(facts).replace(/\[/g, "\\u005b").replace(/\]/g, "\\u005d");
    const memory = Object.keys(facts).length ? open + serialized + close : "";
    // Local overlay ceiling, not a platform token limit. Size the complete context separately.
    if (memory.length <= 8192) context.character.scenario = base + memory;
  }
}
