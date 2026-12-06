# Verified documentation — 2026-11-27
https://help.aidungeon.com/story-cards-import-and-export
https://help.aidungeon.com/faq/story-cards
https://help.aidungeon.com/faq/plot-components
https://help.aidungeon.com/scripting

Story Card array requires keys/value; type/title/description/useForCharacterCreation optional. Official prose and example disagree on Boolean spelling; use example spelling, verify against live export. Local subset rejects empty imports and exact duplicates. Unknown runtime, editor limits, hooks and script APIs require separate testing.

## 0.2.0 evidence reviewed 2026-11-27
- https://help.aidungeon.com/faq/what-goes-into-the-context-sent-to-the-ai — required/dynamic context allocations, action scan and relevance.
- https://help.aidungeon.com/how-do-i-manage-context — trigger substring matching and significant spaces.
- https://help.aidungeon.com/faq/story-cards — entry vs title/notes, exact spaces, activation, 5,000-card documented cap; preview/spoiler behavior should be checked in editor.
- https://help.aidungeon.com/faq/what-are-scenarios — placeholder questions and scenario fields.
- https://help.aidungeon.com/faq/how-do-scenario-options-work — multiple-choice leaf independence and Story Card/script inheritance exceptions.
- https://help.aidungeon.com/faq/whats-the-difference-between-scenarios-and-worlds — Character Creator types and choices.
- https://help.aidungeon.com/faq/how-do-i-write-scripts-and-use-scripting — hooks, state, info, limits, native Script Test.
The allocation and activation models are local simulations. No account-side validation or unsupported native formats invented. The initial import documentation uses two spellings for the creator flag; keep the example `useForCharacterCreation` and verify against actual exports.

## Story Card capacity — 2026-12-02
Official Story Cards FAQ and import/export guide rechecked: maximum 5,000 cards per Adventure/Scenario; JSON import replaces the collection, and selecting multiple files does not combine them. The common local validator checks capacity for builds, scenario validation and merged arrays. Preserve oversized originals; resolve capacity through explicit editorial review, not automatic truncation or serial imports. Boolean field spelling uncertainty remains; no native import tested.


## 2026-12-06 — Story Card context and replacement documentation

Reopened official [import/export guide](https://help.aidungeon.com/story-cards-import-and-export), [Story Cards FAQ](https://help.aidungeon.com/faq/story-cards) and [context allocation guide](https://help.aidungeon.com/faq/what-goes-into-the-context-sent-to-the-ai). They describe full replacement imports, 5,000-card cap, case-insensitive triggers with significant surrounding spaces, Entry-only narrative lore prefixed by World Lore, and separate Character Creator type/notes roles. The import technical section identifies exact keys/value duplicates; the FAQ describes identical ordered trigger strings less precisely. The existing conservative merge review remains unchanged; no claim that shared triggers necessarily invalidate native cards. Required elements, dynamic allocations and recent/frequent relevance are documented; exact ranking/rounding and runtime behavior remain unverified. Local source/body inventory and selection comparisons do not infer native token costs, assembled context, or actual retrieval. No native schema expansion.
