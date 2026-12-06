# Practical workflows — authoring and review

## Information conservation (mandatory)
Apply `skills/INFORMATION_CONSERVATION.md` before and after every optimization, conversion, rebuild or substantive revision. Compare the complete baseline and complete destination resources. No unique source information may disappear; a reformulation or relocation must preserve meaning and effective availability. An archive alone is not equivalent to active retention. Unmapped or lost source information blocks replacement; unknowns remain provisional. A lower-level build or score is never sufficient.

Choose the shortest applicable workflow. These are instructions for the STAICE host, not new runtime components. Examples use synthetic placeholders; replace them with user-approved canon before delivery. No native test is implied by an offline command passing.

## Routing matrix
| Request | Read | Private checks | Deliver only |
|---|---|---|---|
| Character / ensemble | skills/authoring.md, templates/cards/editor.md, rules/SCORING.md | inspect, agency; review greetings separately | V2 JSON or PNG, V3 only when justified; optional lore |
| Shared setting | skills/world-info.md, references/WORLD_INFO_COMPATIBILITY.md | inspect, audit-world, preview-world | Standalone World Info JSON; no mandatory character |
| Exclusive character lore | skills/world-info.md, references/CARD_COMPATIBILITY.md | embed-world, inspect card, compare-native | Card containing book; no duplicate standalone book |
| Persona | skills/authoring.md, templates/personas/editor.md | manual field and knowledge review | Editor-ready persona text; no invented import schema |
| Context / generation | skills/prompts.md, references/PROMPT_COMPATIBILITY.md | audit-preset, audit-prompt-plan | Requested settings or editor instructions, no account connection data |
| Persistent state | skills/memory.md, skills/mechanics.md | audit-chat, audit-mechanics, checkpoint and case checks | Native rules or explicitly justified scoped automation; no private checkpoint workbench |
| Automation | skills/automation.md, references/AUTOMATION_COMPATIBILITY.md | audit-script, audit-qr, audit-automation | Requested manual QR set or tested opt-in automation |
| Text processing | skills/extensions.md, references/REGEX_COMPATIBILITY.md | audit-regex, audit-regex-pipeline; optional preview-regex | Requested scoped native Regex rule; disabled unless activation justified |
| Native maintenance / Bridge handoff | skills/conversion.md, references/BATCH_COMPATIBILITY.md | inspect, compare-native, audit-batch | Native candidates; cross-platform transfer goes exclusively to Bridge |
| Native acceptance | rules/NATIVE_ACCEPTANCE.md | audit-acceptance; manual target observations | Private report only; not a runtime dependency |

## A. Portable character (P0)
1. Inventory source facts and separate private secrets, public notes, LLM-visible canon and player role. Use `templates/cards/card-v2.json` as a field model. Fill identity, history, psychology, voice, behavior, scene and greetings with distinct responsibilities. Leave unsupported overrides empty.
2. Review every opening for agency; do not narrate the player's reactions, thoughts or choices. Include alternate greetings only when they genuinely offer different situations. Review voice and canon manually; run `inspect` and `agency` if using the CLI. A clean heuristic is not proof of good writing.
3. If an avatar PNG is supplied, use `embed-png IMAGE.png CARD.json OUT.png`; optionally `extract-png OUT.png CHECK.json` then `compare-native CARD.json CHECK.json`. Do not package the original plus a second identical deliverable unless requested. Visual fidelity is a separate manual check.
4. Check with the actual target and backend for import and behavior (N01/N04). Deliver only the requested native card, with associated resources if necessary.

## B. World Info, standalone versus embedded (P0)
1. Use a constant entry for setting facts that must be available; repeat only truly critical guardrails in an appropriate always-needed prompt field. Context budget can still omit lore. Use precise primary keys and optional secondary conditions for situational knowledge.
2. Start from `templates/world-info/world.json` and adapt the fields. Run `inspect`, `audit-world`, and `preview-world WORLD.json MESSAGES.json --scan-depth N` with positive, negative and ambiguous activation examples; preview is limited to first-pass literal matching.
3. Keep shared lore standalone. For exclusive lore use `embed-world WORLD.json BOOK.json --name NAME` and insert the returned object into `data.character_book` of a V2 card. Do not import BOOK.json as a standalone world. For V3 use the explicit native conversion path and inspect again. Re-extract using `extract-world` and review warnings before comparing; derived metadata can change legitimately.
4. Test isolated native binding and actual injection (N03), with no duplicate copies loaded. Additional linked lorebooks are independent exports, not implicitly embedded.

## C. Configured native content (P1)
Select one justified feature at a time: an actual prompt configuration, memory feature or display-only Regex. Record the target model and configuration rather than inventing limits. `templates/prompts/plan.json.example` intentionally has unknown counts; fill measured or explicitly estimated values before asserting fit. Use disabled `templates/regex/rule.json` for a disposable editor test; do not apply to historical messages before scope review. Compare a synthetic exported solo chat with a private checkpoint, not an automatic restore. Run applicable N05–N07; return only the native resource or configuration requested.

## D. Explicit automation (P2)
Begin with a state/authority plan and the private mechanics template. Use the manual-only Quick Reply template for an isolated harmless read operation. Verify local vs global scope, duplication, event order and branch/replay behavior. Add automatic triggers only with explicit need and verification of dependencies. Run applicable N08–N10. Never bundle an entire engine for a small feature, promise exactly-once behavior from an event flag, or run untrusted content as code.

## E. Batch and maintenance
Inventory native artifacts and explicit dependencies with the private batch example. Keep originals, review duplicate/name collision warnings and blocked dependencies rather than silently merging or deleting. Compare same-kind revisions and report actual differences. Use the same scoring scope for before/after review. Send foreign-platform inputs to RP-AICE Bridge; accept its reviewed native candidates for the ordinary workflows above. Do not deploy the batch registry or conversion report.

## Verification boundaries
Tests in `tests/test_workflows.py` exercise supplied templates and composed local operations, including PNG extraction, native-format migration, World Info embedding, declared state comparison and checkpoint divergence. They do not execute SillyTavern, verify semantic model behavior, or authorize a stable release. Use N01–N10 on an actual target installation for those claims. See `templates/README.md` for precise artifact roles and `rules/RELEASE.md` for tool publication, which is distinct from content delivery.

For controlled integration pilots use `references/CONTROLLED_INTEGRATION_REVIEW.md`; the existing native acceptance profile remains separate.
