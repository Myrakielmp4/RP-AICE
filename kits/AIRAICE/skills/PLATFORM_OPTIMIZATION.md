# AI Revival — specialized editorial optimization

Read existing PLATFORM.md and guideline freshness gate first. This guide adds editorial procedures, not new runtime capabilities.

## Optimize directly for persona compilation
Default to a complete persona system message and independent greetings for direct editor use; do not require a Tavern card. For imports, read source fields in documented compilation order (system/default instruction, name, description, personality, scenario, examples, additional instructions). Treat post-history placement as changed after import; resolve instructions rather than relying on recency. Verify macro effects (`{{char}}`, `{{user}}`, `<BOT>`, `<USER>`, `{{original}}`) and examine actual compiled preview if supplied. Do not equate source text size with compiled length. Compare separate text units and observed limits: 32,000 compiled characters, 4,000 per greeting, ten alternate greetings and 12 MB card per existing dated source. Conservative checker uses source UTF-16 units and does not check all these constraints. Never truncate silently. If limit threatens, remove redundant examples and relocate optional lore into retained source, not a fictional imported book. Essential constraints must be in persona prompt because embedded lorebooks are not imported.

## Optimize agency and independent openings
Define character identity, causal backstory, changing goals, justified reactions and voice. Keep a single coherent agency/format instruction. Avoid user identity assignments after macro replacement: “you are the captain” is not equivalent to a free-role scenario. For each greeting check independent scene state and macro behavior. Do not merge group-only greetings into ordinary greetings without a deliberate adaptation. Examples are not canon; use few contrasting examples with readable actor names. Retain all originals, including unavailable assets, and report any changed feature as a loss/adaptation. Bridge performs foreign conversions.

## Persona Hub and public exposure
A private persona prompt can include hidden narrative facts, but a published prompt may be visible to others. Separate private memory, personal information and creator-only notes from the public persona. If secret content is intrinsic, propose a private draft or a public-safe variant that does not falsely claim equivalence. Review actual visibility, title, description, tags, avatar rights and content warnings against refreshed rules. Never publish automatically. Check public preview independently from narrative quality; no provider policy guarantees from a compatible card.


For state ownership, transition evidence and recovery regression, use `skills/MECHANICS_LIFECYCLE.md`. Use the compiled persona and selected greeting; keep essential rules in supported persona fields, not omitted embedded lore. Compare actual compiled text and macros; private facts must not leak into public Hub. No script runtime or persistent native state assumed.
