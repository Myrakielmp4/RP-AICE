# Wyvern

Wyvern: distinguish four authoring modes. Character chat and character scenario remain character mode even when world lore is linked. World uses world scenario, locations, party and world state. StoryEngine attaches to supported hosts; host mode is not fabricated by lore or attachment. Track engine-scoped memory separately from ordinary world/chat memory. Lua handles state changes, Handlebars renders state; never use a render path to mutate. Do not copy APIs between scopes. Define attachment alias, declared values, rule/command triggers, validated arguments, defaults, ownership, reset and tests. Verify greeting sender/slot, alternative greetings versus consecutive messages; test character-only, world, world-lore-in-character, missing party, repeated action, reset, invalid arguments. Lorebooks, world Lexicon and chat Lexicon have distinct lifecycles; preserve activation conditions, visibility and retrieval evidence. No native script execution or export schema certified. Template scripts are design worksheets, not deployable scripts.

Public references, checked 2026-11-27:
https://wiki.wyvern.chat/en/Features/StoryEngine/Lua-Handlebars
https://wiki.wyvern.chat/Features/StoryEngine
https://wiki.wyvern.chat/en/Features/Character-Scenarios/Slots-Greetings-Macros
https://wiki.wyvern.chat/en/Features/Worlds/Lua
https://wiki.wyvern.chat/Advanced/Lexicon
https://wiki.wyvern.chat/Features/Lorebooks

No actual platform import or runtime test. Worksheet field names and required fields are local design conventions, not native limits.

## Character Scenario — native editor delivery (2026-12-01)

For Wyvern Character Scenarios deliver the actual editor-ready Name, Display Description (reader-facing), Default Scenario (shared AI context), role labels and stable macro keys, optional character pools/weights, attached lore, and each independent Greeting. Each Greeting has its own name, reader-facing description, ordered Message Content with sender slot per message (1–20 messages), and optional linked persona references. Do not turn successive messages into alternative greetings or merge speakers into one message. `{{char}}` refers to each message's sender; use `{{scenarioChar "key"}}` for another slot and verify pronoun macros and renamed keys. Do not add a speaker-name prefix that the editor adds automatically. Preserve each greeting, sender, message order, text and optional associations when revising. The linked world provides lore in character mode, not a world session. Test each greeting with assigned roles, including player choice, inaccessible links and empty pools, if native access exists; otherwise label manual checks provisional.

The existing local worksheet `templates/character_scenario.editor.json` accepts structured `slots` (label, key, optional pool plan text) and `openings` (name, description, ordered messages with sender key and content, optional linked_personas list). Both structured fields are used together. Legacy string lists remain valid drafts but require manual reconciliation of sender and greeting boundaries. No new import format: copy fields into the editor; do not import the worksheet. Pool and persona references are authoring plans, not verified account IDs or native attachment checks. Never infer missing associations, flatten messages or truncate excess; return the complete requested content and flag issues for review. Python remains optional.

Sources: official WyvernWiki, [Creating](https://wiki.wyvern.chat/en/Features/Character-Scenarios/Creating) and [Slots, greetings, and macros](https://wiki.wyvern.chat/en/Features/Character-Scenarios/Slots-Greetings-Macros), indexed text retrieved 2026-12-01; direct page fetch incomplete. This is documentation evidence, not native execution or complete current policy/free-tier verification.
