# Wyvern content authoring and review

Read references/PLATFORM.md and references/STORYENGINE.md for the existing verified constraints. The platform-specific material and original native field templates remain authoritative for format details. Do not transfer Janitor-only limits or invent capabilities.

## Specific work
Distinguish character chat, character scenario, world and StoryEngine attachment. Author world, party, Lexicon and lore in the correct scope. For requested StoryEngine code, use documented Lua for mutation and Handlebars for rendering; review declared values, ownership, reset, invalid arguments and repeat actions. Manual traces are sufficient for provisional review. Use standalone content logic only; no client or runtime development.

## Review cycle
Read actual source content and identify requested native output, field placement, stable canon, scene, dynamic behavior and public/private scope. Evaluate concrete samples, including an ordinary interaction, disagreement, changed circumstances, alternate opener and missing/contradictory context where relevant. Check expected vs observed effects; if native evidence is absent, give a reasoned manual review and identify uncertain mechanics. Review only applicable dimensions using rules/SCORING.md; record raw/strict scores and coverage. Revise actual content and return complete affected resources; compare equivalent evidence, not merely counts. Do not create a separate content repository, mandatory worksheet, scripts for unsupported features, or development of the destination application.


Use `rules/EVIDENCE_REVIEW.md` and `references/EVIDENCE_CHECKLIST.json` for evidence-led creation QA, review, optimization and revision comparison. Apply manually in conversation if host tools are unavailable. The checklist is a set of review questions, not native feature requirements.

Check actual character/world host, slots and sender; review StoryEngine state, commands, migration and Lexicon lifecycle using references/STORYENGINE.md. Separate local simulator assumptions from native evidence.

For creation, review, optimization and maintenance, apply `references/CANON_CONTINUITY.md` and `references/CONTROLLED_INTEGRATION_REVIEW.md`. Preserve source-bound facts, independent openings and audience boundaries; compare revisions against the same baseline. The optional quote checker validates the record, not meaning or native behavior. No mandatory register file.

## Required editorial optimization method
For substantive creation, review, correction, optimization and maintenance, apply `skills/NARRATIVE_OPTIMIZATION.md`, `skills/CONTEXT_OPTIMIZATION.md` and `skills/PLATFORM_OPTIMIZATION.md` (paths from archive root). These extend the existing short workflows. Use `references/WORKED_OPTIMIZATION.md` for a complete worked correction and `references/OPTIMIZATION_PARITY.md` for scope and known gaps. Apply the methods directly in conversation; no new mandatory file, scoring system or executable. Guidelines freshness, original native format contracts and Bridge conversion ownership remain mandatory.


Apply `rules/FREE_ONLY_RELEASE.md` (including `skills/FREE_TIER_AND_BUDGET.md`) and the applicable common skills in `references/COMMON_SKILL_MAP.md`. Use `templates/FREE_RELEASE_REVIEW.md` as an inline internal checklist, not a mandatory extra artifact. No premium recommendation; policy/free readiness stays separate from existing quality scores.

## Character Scenario — native editor delivery (2026-12-01)

For Wyvern Character Scenarios deliver the actual editor-ready Name, Display Description (reader-facing), Default Scenario (shared AI context), role labels and stable macro keys, optional character pools/weights, attached lore, and each independent Greeting. Each Greeting has its own name, reader-facing description, ordered Message Content with sender slot per message (1–20 messages), and optional linked persona references. Do not turn successive messages into alternative greetings or merge speakers into one message. `{{char}}` refers to each message's sender; use `{{scenarioChar "key"}}` for another slot and verify pronoun macros and renamed keys. Do not add a speaker-name prefix that the editor adds automatically. Preserve each greeting, sender, message order, text and optional associations when revising. The linked world provides lore in character mode, not a world session. Test each greeting with assigned roles, including player choice, inaccessible links and empty pools, if native access exists; otherwise label manual checks provisional.

The existing local worksheet `templates/character_scenario.editor.json` accepts structured `slots` (label, key, optional pool plan text) and `openings` (name, description, ordered messages with sender key and content, optional linked_personas list). Both structured fields are used together. Legacy string lists remain valid drafts but require manual reconciliation of sender and greeting boundaries. No new import format: copy fields into the editor; do not import the worksheet. Pool and persona references are authoring plans, not verified account IDs or native attachment checks. Never infer missing associations, flatten messages or truncate excess; return the complete requested content and flag issues for review. Python remains optional.

Sources: official WyvernWiki, [Creating](https://wiki.wyvern.chat/en/Features/Character-Scenarios/Creating) and [Slots, greetings, and macros](https://wiki.wyvern.chat/en/Features/Character-Scenarios/Slots-Greetings-Macros), indexed text retrieved 2026-12-01; direct page fetch incomplete. This is documentation evidence, not native execution or complete current policy/free-tier verification.
