# Reviewed World Info / Character Book interchange — 0.17.0-alpha

**P0 override:** `accepted_losses` is a candidate-only diagnostic acknowledgement, not approval of data loss, equivalence, publication or replacement. Apply `skills/INFORMATION_CONSERVATION.md` to the complete original and actual delivered resource set. A retained-only source row cannot satisfy effective retention.


## Scope and evidence

SillyTavern-specific interchange of static lorebook data. It does not evaluate conditions, execute code, translate regular expressions, or certify another engine's support for ST extensions. Reference sources consulted 2026-11-27:

- SillyTavern `release/public/scripts/world-info.js`, `convertCharacterBook`, `newWorldInfoEntryDefinition`, `world_info_logic`, `world_info_position`: https://raw.githubusercontent.com/SillyTavern/SillyTavern/release/public/scripts/world-info.js
- SillyTavern `release/src/endpoints/characters.js`, `convertWorldInfoToCharacterBook`: https://raw.githubusercontent.com/SillyTavern/SillyTavern/release/src/endpoints/characters.js
- https://docs.sillytavern.app/usage/core-concepts/worldinfo/
- https://github.com/kwaroran/character-card-spec-v3/blob/main/SPEC_V3.md
- Local STAICE 0.14.1-beta, `STAICE_CORE/worldinfo.py` and `templates/world-info/world.json` (both directions verified on the template, not a live import).

## Commands

```
python bridge.py plan-lore-profile request.json --output plan.json
python bridge.py build-lore-profile reviewed-request.json --output lore.json
```

Request includes exact `source` object, `source_format`, `target_format`, and `target_profile: "sillytavern"`. Supported routes:

- `st-world-info` (standalone entries object) -> `ccv2-book` or `ccv3-book` (raw Character Book object, not a whole card).
- `ccv2-book`, `ccv3-book`, or explicit `st-character-book` (SillyTavern's hybrid export, not generic V3) -> `st-world-info`.

To extract an embedded book from an existing card, first use the appropriate PNG/CHARX extraction command if necessary; then select `data.character_book` explicitly. To attach a book, use the destination authoring tool after review. Do not copy a complete card or a plan into the World Info import field. No changes to existing portable character and basic lore routes; those remain separately bounded.

Copy the plan's source and candidate SHA-256 into the original request, set `reviewed` and `classification_reviewed` to true only after actual review, and list the exact `losses[].path` values in `accepted_losses`. The builder recomputes the plan, requires exact loss acknowledgements and hashes, and emits only `payload` when writing the output file. Existing output is never overwritten. Preserve original file, plan, assets and attachments separately.

## Mapped controls

| World Info | Character Book / ST extension |
|---|---|
| uid, key, keysecondary, content, comment | id, keys, secondary_keys, content, comment |
| constant, selective, disable, order | constant, selective, inverted enabled, insertion_order |
| position | standard before/after + extensions.position for exact ST code 0–7 |
| selectiveLogic | extensions.selectiveLogic; 0 AND_ANY, 1 NOT_ALL, 2 NOT_ANY, 3 AND_ALL |
| probability, useProbability | extensions.probability, useProbability; integer 0–100 or null with roll explicitly disabled |
| caseSensitive, matchWholeWords, scanDepth | case_sensitive, match_whole_words, scan_depth extensions |
| excludeRecursion, preventRecursion, delayUntilRecursion | exclude_recursion, prevent_recursion, delay_until_recursion extensions |
| group, groupWeight, groupOverride, useGroupScoring | group, group_weight, group_override, use_group_scoring extensions |
| sticky, cooldown, delay | same-name extensions |
| depth, role, outletName, displayIndex | depth, role, outlet_name, display_index extensions |
| matchPersonaDescription, matchCharacterDescription, matchCharacterPersonality, matchCharacterDepthPrompt, matchScenario, matchCreatorNotes | matching ST snake_case extensions; review privacy and whether the same scan sources exist |

Neutral automationId, vectorized, triggers and ignoreBudget may be retained, but active values are rejected. Only exact known mirrored extensions are accepted in standalone entries; conflicting or orphan mirror values fail. Distinct book-level name, description, scan depth, token budget, recursive scanning, non-derived memo flag and distinct entry name are listed when they lack separate output fields. Generic priority is blocked rather than confused with insertion order. Missing numeric embedded IDs are allocated deterministically, avoiding collisions with existing IDs. Array/object order and tie-breaking are not certified; numeric UID sort in the World Info-to-book route is deterministic. Review displayIndex and equal order ties. Null values and omitted controls may be handled differently by applications; verify defaults, inherited settings and budgets before deployment.

Explicit hybrid `st-character-book` recognizes the ST exporter compatibility field `use_regex`; its removal is listed for review. This does not accept generic CCv3 `use_regex:true`, nor translate actual slash regexes, dynamic keyword macros or decorator lines. The V3 candidate sets `use_regex:false` and retains ST extensions; this is **not** an assurance of portable semantics. No engine-specific matching code is run. `originalData` and additional world-level metadata, opaque extensions, unknown controls, active automation/vector retrieval/budget bypass/generation triggers, noncanonical UIDs, malformed values and empty collections are rejected. Character filters and runtime state are not mapped. Local limits: 4096 entries, 8 MiB each for source/candidate JSON; CLI request bound 16 MiB. These are Bridge safeguards, not platform limits.

Check attachment/visibility, classification, privacy, global scan scope, token budget, recursive activation, insertion order, timing and groups in a private test conversation. Do not use the generated ST-specific extensions on another platform without an independently documented adapter and explicit review.

## V 0.39.0.2026.11.29 — Consolidated adapter routes

The shared `standard_book`, `literal_keys`, `prefix_source_paths` and `reviewed_lore_payload` helpers are implemented in the existing `bridge_core/lore_profiles.py`. ST, Risu and Agnai retain their destination-specific validators, result formats and pre-existing raw routes. Common parsing checks duplicate explicit IDs (numeric `7` and `7.0` are a collision), exact known structural subset, local size bounds, and the explicit version. Common keyword checks reject dynamic macros and slash-prefixed expressions; individual adapters retain extra restrictions, e.g. Risu's comma delimiter and Agnai's glob characters. Manual SpicyChat, Moescape and Caveduck use the same literal-key guard. No shared trigger engine or activation simulation is introduced.

The CCv3 standalone envelope is precisely `{"spec":"lorebook_v3","data":{...}}`; its spec does not define a separate `spec_version` field. In the bounded adapter, unknown top-level fields are rejected, not stripped. Preserve any nonconforming original in the archive and review manually. Existing `ccv3-book` means the raw book only.

| Route | Request source_format | Request target_format | Output |
|---|---|---|---|
| plan/build-lore-profile | st-world-info | lorebook-v3 | V3 wrapper containing ST-profile extensions |
| plan/build-lore-profile | lorebook-v3 | st-world-info | Native-shaped World Info candidate |
| plan/build-risu-lore | lorebook-v3 | existing implicit Risu target | bounded native-shaped Risu candidate |
| plan/build-agnai-memory | lorebook-v3 | existing implicit Agnai target | Memory Book editor candidate |

All ST-profile requests still require `target_profile: "sillytavern"`. Full-envelope source hash and final candidate hash bind the review. Mappings use `/data/entries/...` on the wrapped side; losses use `/data/...` when relevant, while `@runtime` stays a non-path review item. No automatic acceptance or overwrite. A raw book and its wrapped counterpart can generate identical candidates, but their source hashes are different. The shared gate requires exact accepted-loss paths and actual boolean approvals. Keep the original file bytes, not just the hash.

### Semantic boundaries (documentary check 2026-11-29)

| Control | ST profile | Risu bounded profile | Agnai bounded profile |
|---|---|---|---|
| Enabled/disabled | invert disable/enabled exactly | refuse disabled entries | retain enabled |
| Primary literal keys | retained | comma-delimited only if unambiguous | native glob subset; foreign glob syntax refused |
| Secondary keys / selective | retain ST logic in ST extensions | existing bounded selective route only; recheck matching | active secondary logic refused |
| Constant | retained | existing alwaysActive subset | active constant refused |
| Separate budget priority | refuse generic priority rather than conflate | refuse generic priority | explicit priority and weight kept separate |
| Position/depth/role/probability/groups/timing | retain supported ST extension controls | opaque extensions refused; standard position reported lost | opaque extensions refused; standard position reported lost |
| Book-wide recursion/scan/budget | settings reported for manual configuration on ST output | reported loss; requires native reconfiguration | active recursion refused; scan/budget/false recursion reported for review |
| Regex, decorators, automation | outside bounded literal conversion | outside bounded literal conversion | outside bounded literal conversion |

Do not treat values retained in an extension as active behavior in another engine. ST-specific V3 output is not a universally portable V3 lorebook. The common checks intentionally do not translate regex dialects, dynamic macros, recursive closure, selection groups, temporal counters, scan sources, or native defaults. Explicitly review these on the destination when not represented.

Sources read 2026-11-29 (web snapshots; exact installed version not tested):
- CCv3 spec, Lorebook Fields: https://github.com/kwaroran/character-card-spec-v3/blob/main/SPEC_V3.md — standalone envelope, optional priority distinct from insertion order, disabled and decorator semantics.
- SillyTavern World Info: https://docs.sillytavern.app/usage/core-concepts/worldinfo/ — probability, inclusion groups, scan sources, native matching controls.
- Agnai Memory Books: https://github.com/agnaistic/agnai/blob/dev/instructions/memory.md — wildcard matching and distinct priority/weight.
- RisuAI wiki Lorebook (indexed excerpt only): https://github.com/kwaroran/RisuAI/wiki/Lorebook — key matching and insertion order; no complete current runtime verification.

Synthetic tests include roundtrip of existing ST controls with full V3 envelope, source identity collisions, unsupported metadata, literal guards, review fingerprints and disabled-state behavior. No live platform import/export, entitlement or policy checks.

V 0.40.0: the existing module also centralizes the static native lore source inventory and per-control review for the vFlip, Saucepan and Janitor adapters. See PRIMARY_LORE_ROUTES.md. This is not a universal lorebook engine.


## V 0.56.3 — Target scope

`ccv2-embedded` and `ccv3-embedded` are source selectors only. `st-world-info` accepts exactly `ccv2-book`, `ccv3-book` or `lorebook-v3` as targets; it cannot output a whole card. Create or attach the resulting book through the destination specialist after review. Missing explicit source placement continues to block the strict World Info route.
