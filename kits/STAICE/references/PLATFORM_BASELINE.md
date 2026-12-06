# Evidence baseline — 2026-11-26
Actual sources inspected: JAICE 1.1.0 (191 ZIP members) and SPAICE 0.50.0-alpha (303 ZIP members), from the central Drive. Shared review architecture and six JAICE modules reused; SPAICE workflow for state/authoring/editor evidence informs the new skills. No source modifications; no test content imported. Shared modules retain some historical JAICE comments and historical comments; the budget helper requires an explicit budget. 

## Documented capabilities
- Character Design and Characters: https://docs.sillytavern.app/usage/core-concepts/characterdesign/ and https://docs.sillytavern.app/usage/characters/ — fields, alternate greetings, notes, linked lore, group features.
- Portable V2 spec: https://raw.githubusercontent.com/malfoyslastname/character-card-spec-v2/main/spec_v2.md — envelope, data fields and embedded character_book. V2 PNG chara metadata implemented locally; V3 not certified.
- World Info: https://docs.sillytavern.app/usage/core-concepts/worldinfo/ — dynamic activation, placement, budgets, conditions, automation IDs. Numeric positions checked against https://github.com/SillyTavern/SillyTavern/blob/release/public/scripts/world-info.js (release branch snapshot, not pinned commit).
- STscript: https://docs.sillytavern.app/usage/st-script/ — scoped/global vars, slash commands, pipelines, Quick Replies and lorebook operations. No arbitrary JS sandbox equivalent.
- Personas: https://docs.sillytavern.app/usage/core-concepts/personas/
- Prompt Manager: https://docs.sillytavern.app/usage/prompts/prompt-manager/ ; Context Template: https://docs.sillytavern.app/usage/prompts/context-template/ ; Author's Note: https://docs.sillytavern.app/usage/core-concepts/authors-note/
- Regex: https://docs.sillytavern.app/extensions/regex/ ; extension development: https://docs.sillytavern.app/for-contributors/writing-extensions/ ; extensions inventory: https://docs.sillytavern.app/extensions/.

These are documented capabilities, not native test results. No target installation version, backend, prompt dump, actual V3/card/QR/Regex exports or extension manifests were supplied. Native formats beyond the implemented subset are editor workbenches only. No fixed 400 KB or 9000 tokens inherited. Verify installed version and model before claiming runtime guarantees.

## Scope clarification — 2026-11-26
Rechecked official documentation: STscript is the built-in slash-command engine, with closures, loops, variables, Quick Replies and automatic events; ordinary character definitions and World Info contents remain declarative. World Info Automation ID links to a matching QR; multiple activated entries with the same ID cause one execution in that activation, not guaranteed idempotence across generation retries. Local variables persist in chat metadata, global variables in settings.json. Macro expansion is distinct from code execution. Sources: https://docs.sillytavern.app/usage/st-script/ ; https://docs.sillytavern.app/usage/core-concepts/worldinfo/ ; https://docs.sillytavern.app/usage/core-concepts/macros/ ; https://docs.sillytavern.app/usage/core-concepts/slashcommands/ . UI extensions run in browser context; server plugins require enableServerPlugins=true and are not sandboxed. https://docs.sillytavern.app/for-contributors/writing-extensions/ ; https://docs.sillytavern.app/for-contributors/server-plugins/ . Documentation only, no target runtime test.

## 0.2.0-alpha — V3 implementation update
See CARD_COMPATIBILITY.md for V3 spec and SillyTavern parser source evidence. V3 static subset and PNG dual metadata are now locally tested; previous V3 identification-only statements describe the earlier baseline, not the current release.

## 0.4.0-alpha — Automation update
See AUTOMATION_COMPATIBILITY.md for Quick Reply V2 source evidence and the limited host audit. Earlier statements that QR exports are editor-only describe the old baseline.

## 0.8.0-alpha — Prompt configuration update
See PROMPT_COMPATIBILITY.md for the documented split between API families, native Chat Completion preset subset and declared-count budget. No actual backend or installed target verified.

## World Info context review — 2026-12-06

Rechecked https://docs.sillytavern.app/usage/core-concepts/worldinfo/ : titles and trigger metadata are not inserted as entry content; activation depends on actual configured scan and selection settings, and budget may prevent otherwise eligible entries from appearing. Constant and order-based selection must not be reconstructed from a sum of text lengths. Match-whole-words is documented for single-word keys; the local Python preview remains an approximation, not the native implementation. `preview-world --volume` and repeated `--also-world` count original candidate/undetermined content with explicitly named independent sources, not combined native injection, macro expansion, formatting or tokenizer output. No live editor or installed backend verified.
