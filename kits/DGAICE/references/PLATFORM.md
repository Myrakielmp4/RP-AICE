# DreamGen

DreamGen Scenario Editor: plot, setting, style, history, characters, locations, objects, openings, style demonstrations are documented. Roleplay and story writing have different control expectations: roleplay never speaks/acts for player; story writing may follow author direction. Do not turn story examples into mandatory player choices. Keep established history separate from planned events; use named reusable elements, avoid contradictory duplicate facts, preserve each opening. No verified trigger-based lore or native import schema in this release. Use manual editor placement and verify actual mode, selected model context, speaker assignment, opening choice and writing examples. No script runtime claimed.

Public references, checked 2026-11-27:
https://v2.dreamgen.com/docs/scenario-editor
https://dreamgen.com/role-playing
https://dreamgen.com/story-writing

No actual platform import or runtime test. Worksheet field names and required fields are local design conventions, not native limits.

## 0.2.0-alpha verification (2026-11-27)

- https://v2.dreamgen.com/docs/scenario-editor — opening interaction types/properties, optional descriptions, examples separate from history, character labels, plot/setting/history distinctions.
- https://v2.dreamgen.com/docs/how-to-role-play — Take-Turns/Spectate/NPC Only, narrative toggle, continue as user/NPC/custom, pin/hidden/excluded interaction controls. A user can intentionally choose to let the AI act as their character; DGAICE's strict agency default is a project rule, not a platform prohibition.
- https://dreamgen.com/ — context capacities depend on model and plan. Use observed capacity and measured tokenizer costs, not fixed limits.
- https://dreamgen.com/story-writing — narrative author guidance.

The structured scenario validator implements a local editorial profile. It does not claim exact native JSON serialization, native label restrictions, retrieval/packing priority or runtime equivalence. No account or native test was performed. See SCENARIO_WORKFLOW.md for the documented/local distinction.

A DreamGen scenario with a nonblank Setting and a playable opening can be delivered without Plot or a predefined Cast. Do not fabricate plot or cast solely to satisfy the worksheet. A blank setting is not sufficient. Preserve the selected mode and explicit opening speaker mappings. See https://v2.dreamgen.com/docs/scenario-editor (consulted 2026-12-02).


## 2026-12-06 — Scenario Editor and roleplay guide recheck

Opened official [Scenario Editor](https://v2.dreamgen.com/docs/scenario-editor) and [How to Role-Play](https://v2.dreamgen.com/docs/how-to-role-play). Confirmed optional plot and other elements, ordered narrative/character/instruction interactions, Hidden/Excluded roles, Sticky retention priority, user-facing opening descriptions, model-facing example descriptions and earlier-example priority. Take-Turns detects the player turn; Spectate plays all characters; NPC Only restricts spontaneous new characters and stops at configured limits rather than detecting the player turn. Narrative toggle and per-session editable scenario copies are documented. Local role protection, labels, splitting contract and context policy remain editorial safeguards, not native restrictions or a serializer. No fixed context entitlement, account-side execution, import or complete policy verification claimed.
