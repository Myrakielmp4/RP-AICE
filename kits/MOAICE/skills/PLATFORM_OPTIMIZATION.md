# Platform-specific optimization — single-entry retrieval, private Memory Box and group chat

Read `references/RETRIEVAL_MODEL.md`, `references/CANON_CONTINUITY.md` and `references/GUIDELINE_FRESHNESS.md` before applying this method. Existing documented limits and assumptions take precedence; no new native claim.

## Character, persona and group
Keep the character's stable motivations, body, capabilities and voice in fixed personality. Scenario states only current scene; examples demonstrate speech and behavior without assigning a current player identity. A user persona may supply identity only if selected; do not publish or infer its contents. Give group characters distinct objectives and knowledge, use names consistently and plan the main speaker according to documented group behavior. Do not make every actor omniscient or force participation. Test alternate player requests and no response.

## Retrieval-aware editorial decisions
Design a complete independently useful entry: one retrieved entry may be available even when multiple books match. The existing model conservatively treats the single-entry constraint across books; native arbitration is unknown. Put essential constraints in fixed text. Where facts must appear together for one scene, combine related facts within a coherent entry rather than depend on two simultaneous injections. Do not combine unrelated canon to defeat competition. Use specific contextual keywords, with aliases only when intentional, and check both positive and negative history windows. Do not invent priority, per-book quotas or recursive activation. Compare quiet, intended and overlapping cases and reserve the maximum candidate cost in the local context estimate, not the sum. The documented 4096 characters concerns retrieved lore; conservative full-entry fit is not a guaranteed per-entry limit. Measure with the actual tokenizer if available; avoid treating 500-character guidance as a hard cap.

## Memory and presets
Separate user Memory Box from shared lore. Preserve the provenance of each stored fact, distinguish an assertion from an established event, and revise stale facts after a branch change with permission. Never use private memory as public character material. Distinguish creator-recommended presets from a user's current settings. Keep the same character and opening when comparing presets; changing generation sliders is not a remedy for a contradictory definition. Use editor transfer only and verify actual selected book and persona.


For state ownership, transition evidence and recovery regression, use `skills/MECHANICS_LIFECYCLE.md`. Use references/RETRIEVAL_MODEL.md. Separate selected group speaker, shared lore, private Memory Box and source event evidence. Review single-entry competition without assuming native arbitration; never publish private memory or require paid memory. Manual recovery is a review expectation, not a native restore API.
