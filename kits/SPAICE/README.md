# SPAICE — Saucepan AI Content Enhancer

**Final package completeness:** derive an independent checklist from the request, original and native route; compare all required fields, variants, links and assets against the actual delivered files or inline fields. Read back the final ZIP/folder and reviewed bytes where available; missing or unresolved items prevent complete delivery claims. See `skills/INFORMATION_CONSERVATION.md`. Manual equivalent if tools unavailable. No native QA annex.


**Final delivery conservation:** compare the complete original and actual delivered resource sets in both directions. Reconcile all original units and classify every new one; do not reconstruct missing canon by invention. Use `skills/INFORMATION_CONSERVATION.md` for exact uncovered spans, explicit deduplication and order review. Manual equivalent when execution is unavailable.


**Source-bound diagnostics:** Before grading, correcting or optimizing, use `rules/EVIDENCE_REVIEW.md` (or its local equivalent). Quote actual artifact evidence, distinguish symptoms from causes, preserve source, and recheck the complete final candidate and affected dependencies. No invented proof, no automatic credit for an unchanged cause. The manual review remains sufficient for hosts without execution; optional snapshot arithmetic does not establish semantic or native correctness.


**Mandatory scoring scope:** Use `rules/SCORING.md` and the local evidence review procedure before grading or comparing revisions. A partial score is never a global grade; show full coverage, missing checks, unresolved findings and source evidence. A fix needs actual resolution evidence. The ZIP is a standalone conversational LLM kit; work directly in chat, use manual review if code execution is unavailable, and never invent a test or require creator-side installation. Deliver complete native content or verified editor-ready fields, not just a score.


## P0 — Conservation before delivery (mandatory)

Read the complete P0 section in `skills/INFORMATION_CONSERVATION.md` before optimizing, reconstructing or converting. Preserve the entire original; map every unit to the actual delivered, usable destination. No raw loss or invented replacement. Unknown source, activation or equivalence stays provisional; known loss blocks replacement. A score, builder status or `accepted_losses` cannot override this rule.


## Information conservation (mandatory)
Apply `skills/INFORMATION_CONSERVATION.md` before and after every optimization, conversion, rebuild or substantive revision. Compare the complete baseline and complete destination resources. No unique source information may disappear; a reformulation or relocation must preserve meaning and effective availability. An archive alone is not equivalent to active retention. Unmapped or lost source information blocks replacement; unknowns remain provisional. A lower-level build or score is never sufficient.

**V 0.78.0.2026.12.06 · 2026-11-28 · RP-AICE Suite**

![SPAICE cookbook emblem](assets/SPAICE.png)

Icon: `assets/SPAICE.ico` (multi-resolution).

Direct LLM-operated toolkit derived from JAICE 1.0.0, not a standalone app or a mandatory pipeline. Attach this archive to a project that can read ZIPs (or extract it). Set `PROJECT_INSTRUCTIONS.txt` as the project instructions and ask the host to read `AGENT.md` and `CORE.md`. Provide actual content or describe the creation. The host consults skills as needed and delivers complete requested fields/files.

| Component | Role |
|---|---|
| AGENT.md / CORE.md | Active instructions and workflow |
| skills/ | Companion, lorebook, playbook, native generation, presentation, semantic review and QA |
| rules/ | Scoring and resource deployment |
| references/ | Observed platform contracts, provenance, limitations |
| templates/ | Native-shaped drafts and editor specs (not certified restore files) |
| SPAICE_CORE/ / spaice.py | Optional local observed-shape checks and inherited semantic, dialogue, trace and scoring helpers |
| tools/tests/ | Local regressions, not deployed content |

## Status
Companion and lorebook structure based on actual project exports; collection contract partial from prior validator evidence. Playbook design combines the V.2 community guide with the creator-supplied native test export; known rule/condition/action shapes and chapter references are checked, and a private JSON candidate can be built. User confirmed native import of simple and complex Companion, Lorebook and Playbook probes; full schema and runtime, native restore, retrieval and moderation remain unverified. Companion tag snapshot supplied by user is enforced; future changes, fandom tags, lorebook tag inventory and other limits remain unverified. No login or publishing automation. See `references/PLATFORM_BASELINE.md`, `references/NATIVE_BUILDER.md` and `VALIDATION.md`.

0.3 adds attributed community authoring guidance, character/NPC/discovery and memory workflows, and optional `lint-chapter` / `review-memory` helpers. These do not simulate semantic retrieval.

## Scope and native import preflight
SPAICE is exclusively for Saucepan. Platform-to-platform conversion and foreign format validators are outside its scope. Shared conceptual methods may be reused without importing foreign platform constraints.
`python spaice.py inspect companion.json` enforces the supplied Companion tag inventory and includes rough context/public-description warnings. `python spaice.py companion-diagnostics companion.json --core-tokens 7303` accepts actual displayed counts. See `references/IMPORT_EVIDENCE.md`.

## Native candidate generation
`build-saucepan` compiles explicitly reviewed Saucepan fields and optional explicit references or generated placeholder UUIDs into a private Saucepan-shaped candidate. See `references/NATIVE_BUILDER.md`. No import, identity verification or publication is performed.

## Native Playbook research
`playbook-probes` prepares isolated private experiments for missing rule, gate, scenario and template shapes. Inferred fields remain blocked by the ordinary builder. See `references/PLAYBOOK_EXPERIMENTS.md`. No runtime certification.

## Editor-level Playbook design
0.8 adds `editor-plan-audit` and `editor-gate-preview` for SPAICE-only design JSON: inspect budgets, LLM allowlists and fallback, variable/action types, overlapping thresholds, and manually supplied state-only chapter availability. See `references/PLAYBOOK_EDITOR_EVIDENCE.md` and `templates/playbooks/editor-plan.example.json`. No native execution or import; native builder stays strict.

## 0.9 — Manual publications and Universal Roleplay Engine Core
Collections, Posts and Prompts use formatted copy-ready fields, never fabricated import JSON. `python spaice.py publication-render templates/publication/collection.request.json` returns copy sheet and field values. `python spaice.py ure-pack templates/ure/options.json` returns the URE starter requests, editor plan, core addendum and setup. Use `reviewed:true` only after editorial review; attach actual exported matching lorebook via `attached_lorebook`. Conditional gates require manual entry. See `skills/publication.md` and `references/URE_CORE.md`.

## 0.10 — Quality and maintenance
Use `audit-set` with a named map of supplied resource objects; `audit-batch` with an explicit manifest of relative JSON paths (relative to the manifest). `repair-backup` takes reviewed field edits with a matching canonical source hash and explicit old values or absent-field assertions; optional `--payload-out` writes a new file exclusively. `semantic-request` and `semantic-validate` bind authored text excerpts to the actual content revision. These helpers neither call a model nor certify semantics. See `references/MAINTENANCE.md` and `references/JAICE_PARITY.md`.

`audit-archives manifest.json` audits explicitly named Saucepan JSON members across ZIPs without extraction or source modification; archive names are relative to the manifest. Optional `repair_policy` simulates exact duplicate opener-lock corrections and explicit valid tag replacements. `plan-candidate request.json` returns source-bound unreviewed edits; use `repair-backup` only after reviewing all changes. See `references/CORPUS_VALIDATION.md` and `templates/maintenance/archive-manifest.json`. Results are local, not native import tests.

## 0.12 — Functional recovery and mechanics library
`mechanics-catalog`, `mechanics-compose`, `recipe-list`, `recipe-read`, `simulate-plan`, `luau-review`, `luau-review-playbook`, `template-list`, `template-read`, `findings-delta`. See `references/PARITY_12.md` and `references/MECHANICS_LIBRARY.md`. Original Saucepan editor plans and private candidates after review; no native gate serialization or runtime certification. New original authoring workbenches in `templates/authoring/`.

## 0.13 — Dependency analysis and repeatable Playbook scenarios
`plan-dependencies plan.json` inventories declared writes, reads, gate dependencies and lexical issues. `simulate-plan` supports explicitly supplied script/LLM outcome fixtures. `plan-test suite.json` checks final state and gate assertions. See `references/PLAYBOOK_TESTING.md`. No native code execution.

## 0.14 — Reviewed memory and explicit clock
`memory-prepare`, `memory-apply`, `memory-project`: source-bound editorial ledger, preserved superseded entries, audience-specific projections and whole-entry byte budgets. `clock-pack`, `clock-step`: optional absolute story-hour and needs simulation; no time inferred from messages. See `references/MEMORY_LEDGER.md` and `references/URE_CLOCK.md`.

## 0.15 — Semantic lore diagnostics
`lore-inventory`, `lore-preview`, `lore-test`: inventory, gate-aware lexical proxy and explicit test cases. See `references/SEMANTIC_RETRIEVAL_QA.md`. Not native semantic retrieval. The latest complete cumulative release supersedes earlier alpha archives in the active Drive folder.

## 0.16 — Composed clock-driven simulation
`mechanics-compose templates/mechanics/clock-composition.options.json` merges the explicit clock, needs and other chosen modules into one Playbook and one lorebook. `clock:true` requires `needs`; optional `clock_rates` accepts hunger/thirst/fatigue integer rates 0–100. When simulation is selected, the independent story_day counter is retired (day offset derived from story_hour); existing non-clock compositions unchanged. Review the chosen epoch, initial values and chapter gates; no automatic state migration from an existing chat. See `references/URE_CLOCK.md`.

## Confirmed economy (0.17)

`python spaice.py economy-pack templates/ure/economy.request.json` creates a standalone reviewed-candidate workflow. `economy-step` models a confirmed transaction locally. With `mechanics-compose`, select `economy` and set `transactions:true`, optionally `initial_balance` and clock settings. See [URE_ECONOMY.md](references/URE_ECONOMY.md). Use one owner for balance and sequence.

Specialize Playbooks by autonomous functional domain (creator observation, 2026-11-25): data/functions are isolated. Never assume cross-Playbook reads, writes, function calls or ordering. Give every changing fact one authoritative owner. Shared canonical lore and explicit established narrative events may inform each domain, but are not a synchronized bus. Use `portfolio-audit` and `references/PLAYBOOK_SPECIALIZATION.md`; retain composition only for interdependent mechanics.

## 0.19 — Specialist library
`specialist-list`, `specialist-pack DOMAIN`, `specialist-replay REQUEST.json`: six independent, explicit-confirmation domain packs (stats, relations, combat, techniques, tournament, evolution). See `references/SPECIALIST_PLAYBOOKS.md` and `templates/specialists/`. These are bounded single-subject starter engines; adapt canon and budgets before review, never assume cross-book data exchange.

## 0.20 — Runtime evidence and disposable laboratory
`python spaice.py runtime-lab` produces two private synthetic Playbook candidates with identical local variable IDs, separate names, bounded before/after counters, a boolean and a text marker. No additional LLM rules. Use Logic Tester for phase-local checks and a disposable chat for isolation, regeneration and display tests. The main chat itself may still consume credits. See `references/RUNTIME_LAB.md`. Creator reports no maximum number of Playbooks in a chat, isolated state/functions, and primitive persistent types. No claim that Lua tables survive between invocations or that the LLM can see all state. The portfolio auditor's 100-item cap is a local workload guard, not a platform limit.

For game-oriented bots and portable save/load checkpoints, use `references/GAME_SAVE_PROTOCOL.md` and `templates/game-save/`. Never claim native persistence or restore without verified owner state.

Default game checkpoint transport: RPS1 copyable `/save` → `/load` chat block. Use owner-encoded rows, no invented checksums or native visibility claims. Restore mutable settings, not immutable code.

### Literal term controls (0.22)
`term-pack` generates native contains conditions with fixed numeric/boolean actions or a guarded script for all primitive types. `term-step` previews local updates. `save-load-rule` emits a before-generation RPS1 load fragment for the existing owner. See [TERM_CONTROLS](references/TERM_CONTROLS.md). No additional LLM rules. No native execution claim.
`save-capture-rule` optionally exposes the encoded owner row in one additional text variable, without truncation. Check variable/script budget and native visibility; this is not automatic chat injection.

`reply-event-pack` and `reply-event-step`: opt-in bounded post-generation outcome handshake, see [REPLY_EVENTS](references/REPLY_EVENTS.md) and [29 editor examples](references/PLAYBOOK_EXAMPLES_29.md).

## Deterministic game domains
`game-domain-pack`, `game-domain-step`, `game-save-portfolio`: standalone calendar, seeded dice and compact inventory, with an integrated three-owner RPS1 demo. See `references/GAME_DOMAINS.md`; local tests only, no confirmed status/LLM visibility or cross-owner atomicity.

## General content workbench — 0.25
`resource-profile`, `workspace-snapshot`, `release-check` and `avatar-inspect` add exact field metrics, a revision-bound local catalog/debt register, explicit release review gates and optional image decoding. See `references/EDITORIAL_WORKBENCH.md` and `templates/workbench/`. Applicable to ordinary Companions, Lorebooks, Playbooks and editorial publications, not just games. Pillow is optional for image decoding; no mandatory install or runtime dependency for deployed resources.

## Catalog-driven games (0.26)
See `references/CATALOG_ENGINE.md`. Generic catalog builder, DBP1 construction plan, imported expedition, RPS1 checkpoints and independent native candidates; canonical metadata is versioned, unresolved prerequisites blocked.

### 0.27: Catalog planning
`catalog-review`, `catalog-available` and `catalog-quote` provide local preflight; Maker supports atomic numbered batches, and transient exports expire. Existing save formats retained. See `references/CATALOG_ENGINE.md`.

### 0.29: catalog operations
`catalog-pack`, `catalog-step`, `catalog-quote`, `catalog-save`, `catalog-blueprint` accept an explicit `operations_policy` (Maker only). `catalog-operations-status` reports outages and repairs. One wallet, deterministic incidents, damage closure and RPS1; DBP1 transfers only operational snapshot. See `references/CATALOG_OPERATIONS.md` and `templates/catalogs/operations-workshop.request.json`. Optional literal source types: 27 gates; not a complete content classification.

### 0.31: complete portable dungeon transfer
`portable-dungeon-pack`, `portable-dungeon-step`, `portable-dungeon-status`, `portable-dungeon-save`: matching Maker RPS1 directly starts a fresh Portable Breaker; keep complete immutable origin and independent expedition progress. DBP1 remains a legacy lossy projection. See `references/PORTABLE_DUNGEON.md`.

### Same-owner personnel placement and originality screening
Optional `staffing_policy` alongside `layout_policy` adds explicit same-sector assignment of configured active personnel entries; one compact digit per person, no second purchase and no duplicate budget. Breaker uses imported room assignments. `/staff` gives assignments, `/inspect ID` gives actual room. See `references/STAFFING_AND_ORIGINALITY.md` and `templates/catalogs/staffing-workshop.request.json`. Authoring builder accepts `--staffing`. No player save files or final creator test.

## 0.37 — Operational raid simulation

## Generic construction and expedition toolkit

Use `templates/catalogs/generic-workshop.request.json` and the other `*-workshop.request.json` examples as original synthetic fixtures. `catalog-pack`, `catalog-step`, `catalog-modules`, `catalog-group-review`, `dungeon-route-lots`, and `portable-dungeon-*` accept creator-supplied catalogs and explicit policies. Optional layout, staffing, economy, raid, equipment, memory and notebook mechanisms are profile-bound. Equipment `repair_supply` enables `/dc N service ID` to repair one durability point against the configured supply cost. Runtime saves use `/save` and text pasted with `/load` only. Authoring JSON exports are not gameplay saves. See the catalog, topology, raid and encounter-ledger references.

This distribution includes no private creator content or private regression data. Keep all personal creations in separate workspaces. No native runtime verification or publication is implied.

## 0.47 — Atomic roster transactions
`/ro DOMAIN N batch OP:ID:ARG,OP:ID:ARG` groups 1–8 ordered existing operations (240 ASCII bytes maximum). One sequence, all-or-nothing local updates; each intermediate state must be valid. Use explicit unassign/unequip before transfers. Same RPS1 format, same eight variables, one script and no extra LLM rules. See `references/ROSTER_AND_MODULES.md`. Native write atomicity, regeneration and export visibility still require verification.

## 0.48 — Optional roster progression
Supply `progression: [0, 10, 50, 100]` in an explicitly reviewed roster catalog to enable compact per-member XP and derived levels. `xp MEMBER AMOUNT` is a confirmed event and works inside existing atomic batches. One added text variable; no extra script or paid rule. Existing non-progression catalogs retain their original RPS1 identity. New profiles require a fresh state; no silent migration. See `references/ROSTER_AND_MODULES.md` and `templates/roster/workshop-progression.request.json`.

## 0.49 — Optional evolution paths and skill unlocks
Add `advancement` to a progression-enabled roster. `evolve MEMBER STAGE` is an explicit direct-child transition, level-gated and compatible with atomic batches. Skills and available stages are derived by `roster-status` from catalog, level and ancestry. No extra persistent variable, no automatic evolution or combat/skill effects. Existing catalogs and saves retain their identity. See `templates/roster/workshop-advancement.request.json` and `references/ROSTER_AND_MODULES.md`.

## 0.50 — Optional teams and formations
Add `teams` to the roster catalog (see `templates/roster/workshop-teams.request.json`). `team MEMBER SLOT` moves a hired member to a unique vacant position, `0` releases it; station assignment remains independent. `roster-status` derives team membership and occupancy. Fixed-width decimal people records keep the same state-variable count and reduce maximum advanced checkpoint size. No automatic effects or migration.

Community-method supplement: consult `references/COMMUNITY_METHODS_2026-11-27.md` for source-attributed identity/lore/state ownership, ordinary-scene QA, retrieval vs interpretation, and controlled shared-campaign pilots. Optional `templates/CONTENT_INTEGRATION_PILOT.md` records positive/negative cases and reproducible findings. Foreign platform behavior is not a native contract.

For optional native observation recording, use `rules/NATIVE_ACCEPTANCE.md` and `audit-acceptance`. Snapshot-bound results describe declared evidence only, not a runtime certification or a requirement for ordinary content creation.

### Transcript intake (0.52.1-alpha)

The local transcript analyzer rejects duplicate JSON keys, nonfinite JSON values and invalid comparison labels. Reports use the platform-specific schema identifier derived from the same constant as the input schema. Existing valid transcripts remain supported. Observed-text heuristics are not native execution or proof of model identity.

For substantive reviews, use `rules/EVIDENCE_REVIEW.md` to derive coverage from explicit check-level evidence for the selected content kind. Preserve stable findings and feature inventories; do not claim comparable progress from changed scope or evidence. The optional `review-checklist` and `evidence-review` commands implement the same method; no execution is required. Existing scorecard and native contracts remain authoritative.

## Guideline freshness (required for relevant content work)

Mandatory guideline freshness gate: before every relevant content request, use `references/GUIDELINE_FRESHNESS.md` and `references/GUIDELINE_SOURCE_INDEX.md`. Compare the actual current date with the last successful verification of every applicable policy source and scope (NOT archive version/date or official effective date). If different, unknown or incomplete, consult the current authoritative sources using available host browsing before assessing content; same-day reuse only for identical verified scope, recheck if policy/scope changes. If access fails or is forbidden, disclose stale/partial/unverified status, do not claim current compliance, and keep editorial work provisional. Record sources, date, revision or unknown, changes and unresolved checks. This mandatory freshness procedure supersedes older optional-verification language; no installation or native runtime required.


Apply `rules/FREE_ONLY_RELEASE.md` (including `skills/FREE_TIER_AND_BUDGET.md`) and the applicable common skills in `references/COMMON_SKILL_MAP.md`. Use `templates/FREE_RELEASE_REVIEW.md` as an inline internal checklist, not a mandatory extra artifact. No premium recommendation; policy/free readiness stays separate from existing quality scores.

## Shared context ledger (required for relevant content review)
Use `skills/CONTEXT_LEDGER.md` before and after changes, with actual low/typical/worst assembled prompt scenarios. Optional `python context_ledger.py templates/context-ledger.request.json` performs arithmetic only. Existing specialized calculators remain available; no default planning limit is proof of free access. Never require the user to run it or include its worksheet in native exports.


## Advanced public layout — V 0.66.0.2026.11.29
Apply `skills/ADVANCED_PUBLIC_LAYOUT.md` for display-copy work before using older presentation templates. Companion preview and long public description: use native lengths and Markdown candidate per `skills/presentation.md`; no HTML/CSS assumption. Also use existing `templates/publication/` for collection, post and prompt metadata. Preserve short/long distinction, actual tags, links and image IDs. Use plain fallback until free editor support verified. The optional `public_layout.py` helper produces static candidates only; no creator installation. Release phase: alpha.


## Specialized presentation catalog
For type-specific display copy, repeated blocks, compact layout, visual review and source-preserving conversion, consult `skills/PUBLIC_LAYOUT_CATALOG.md` and `templates/public-layout/catalog/`. Optional helper `layout_catalog.py`; no creator dependency, no native certification. Use current exact-field free evidence.

## Source-bound ensemble review and correction
For linked resources apply `skills/RESOURCE_COHERENCE.md` before optimizing or redistributing facts; record explicit activation profiles and unknown coverage. Use `skills/EDITORIAL_CORRECTION.md` for exact source-bound revisions and recheck all affected dependents. Existing native validators and scorecards retain authority; graph and edit helpers are optional assistant-side evidence checks, never runtime or native certification. Use Companion card, selected starting scenario and bound Lorebook/Playbook context; no inferred durable state, execution ordering or free Playbook availability. Public description, collection and post are distinct. Follow native canon contract and public generic-only distribution inventory.

## Tavern-family interchange
Source-preserving JSON preflight, exact-format relay planning, mirror-safe text revision and readback comparison. See `skills/TAVERN_INTERCHANGE.md` and `references/TAVERN_INTERCHANGE_ROUTE.md`.

## Deep semantic review
For substantive character, scene and linked-resource reviews, use the semantic continuity pass in `skills/RESOURCE_COHERENCE.md`: psychology, directional relations, actor-specific knowledge, causal chronology, instruction scope and native placement. Apply the existing scorecard and source-bound editorial correction only after contextual review; optional `audit_semantics` in `resource_coherence.py` checks reviewer-declared annotations, never semantic truth. Companion card carries stable personality, relationships and knowledge limits; starting scenario and selected opening carry scene-specific facts. Use Lorebook chapters for retrievable knowledge, Playbook only for verified conditional mechanics. Separate public description; do not assume semantic retrieval, state persistence, execution order or free Playbook availability.

## Longitudinal behavior review
For supplied multi-turn conversations or behavioral testing, apply `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md` alongside the existing narrative, semantic, scoring and native evidence routes. Review personality, voice, directional relations, initiative, agency, memory, progression, mechanics and continuity from exact turn evidence. The optional annotated trace extension checks source-bound state transitions, prerequisites and declared coverage, and reports recurring non-adjacent replies; it neither extracts meaning nor scores automatically. Keep Companion, selected Starting Scenario, retrieved Lorebook chapters, Playbook state owners and actual recorded context distinct. Playbook/semantic retrieval probes do not prove native writes or free availability. Work directly in chat; no required installation, runtime, native schema or annex. Distinguish supplied observations, synthetic tests and native execution; leave uncovered criteria unresolved.


For long conversation review, consult `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md` (Long selected-history review). Audit one selected contiguous history up to 2,000 complete exchanges with the optional `trace-long` route; preserve original evidence indices, review gaps, branch boundaries and native-state uncertainty. Manual equivalent remains valid. No mandatory command, new native field or automatic grade.


For branch, alternate opening, or before/after review, apply the paired long-history comparison procedure in `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md`. Optional `trace-long-compare` handles two selected histories of up to 2,000 exchanges each; exact hashes, independently reviewed passages, explicit context and resource versions, and non-causal candidate labels are required. Use the existing rubric and manual review if the source cannot be represented losslessly.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use existing maintenance, portfolio, library, dependency and chapter routes; separate companion core and chapter-based lore from Playbook state/phase ownership, collections and posts. Reuse reviewed native builders, never invent native associations. This is content inventory maintenance, not the playable roster engine. Recheck native formats, current free-only/guidelines and behavior before delivery.

For advanced confirmed-event simulation, see `skills/ADVANCED_STATE.md` and `templates/internal-review/advanced-state.request.json.example`. Internal reference model only; existing native routes remain authoritative.


For optional systemic confirmed-event simulations, follow `skills/SYSTEMIC_STATE.md`. Reuse the existing lifecycle and verified native routes. Internal reference model only; no automatic native writes or required creator files.


## Confirmed native resource owner (optional)
Use `skills/CONFIRMED_NATIVE.md` and `SPAICE_CORE.confirmed_native.pack` for a reviewed explicit numbered-action resource/time plan. One packed variable, one rule; no cross-Playbook atomicity claim. Preserve existing native routes and source.


For confirmed dynamic plans, `skills/CONFIRMED_NATIVE.md` now selects packed v2 only when rolls are present; keep v1 otherwise.


## Confirmed native candidates — fourth lot

Optional quest_native.pack adds v3 flags, prerequisite DAG quests, terminal alternate outcomes and action conditions within the same one-owner scalar, retaining v1/v2 and existing builders. See `skills/CONFIRMED_NATIVE.md` for limits and examples.


**Narrative-first:** see `skills/MECHANICS_CODE_COMMON.md` for the mandatory context-protection gate; advanced simulation is opt-in, not the default bot workflow.

## Optional community books

For optional community resources, use the [suite's pinned community reference](../../docs/COMMUNITY_LIBRARY.md) and its machine-readable inventory in the repository; never assume that a book is installed, required, or readable by another Playbook. When working from a standalone kit without the suite docs, consult the separate Community Books repository or the supplied native sources. Treat phase and storage behavior as reported until tested in the editor.
The 2026-12-06 inspection of the public collection found 15 Saucepan lorebooks and 13 Playbooks. The 13 Playbooks declare 3–15 variables each, one `run_code` action in phase 1 each and no starting-context lorebook attachments. These are observed export structures, not hosted execution results. Review attachment UUIDs, phase availability, request provenance, clearing of handled requests, and output bounds for each actual use.

## V 0.77.7.2026.12.06 — Phase diagnostics and regression alignment

The editor-plan audit remains the authoritative blocking phase gate. A before-phase condition reading the current generated response, including a nested condition or LLM fallback, is an invalid plan, not an unmodeled simulation step. Reject it before any state update, supplied outcome or gate preview. `plan-dependencies` returns the blocking `PHASE_SOURCE` diagnostic (underlying audit code `PHASE_INPUT`) with the source path and rule ID when available; it does not invent a dependency inventory for an invalid plan. Previous companion messages and after-phase generated responses are distinct valid sources under the reported contract. Neither this audit nor local replay establishes native runtime behavior.

## V 0.78.0.2026.12.06 — Lore and Playbook contextual review

For selected-scope contextual review, `lore-inventory` reports each supplied book's exact original chapter body characters/UTF-8 bytes separately from approximate normalized chunks and title+newline+chunk+newline proxy bytes. Available/unavailable chunks and proxy bytes partition the examined inventory; raw books assume all supplied chapters are available for this local comparison, not actual attachment, and editor plans use the supplied conceptual gate state. `lore-preview` labels that basis and leaves actual injected tokens unknown. Normalize CRLF/CR only in the shared approximate splitter, not in source exports. `lore-test` honors a top-level state for all cases without a case-specific state; an explicit case state (including {}) replaces it, not merges it, and each case starts independently from declared defaults plus that state's overrides. Invalid baseline state is rejected even when cases replace it; raw books cannot accept state. Keep lexical ranking, whole-chunk selection, duplicate handling and the byte budget as local diagnostic conventions, never native semantic retrieval or secrecy evidence.

For structurally reviewable native Playbooks, `inspect` includes context_inventory with known phase_1/phase_2 run_code and expression source UTF-8 bytes, explicit status visibility and text defaults, template source sizes and absent/null/declared distinctions. Unknown rule/action/phase forms remain separately identified; their cost is not included in known source totals. No inventory is emitted for a structurally blocked definition. Hidden status is not proof of hidden model context; empty template or zero phase code is not proof of zero injections. Text defaults are not live state. Compare actual assembled prompt and returned/observed data separately across before/after generation, preserving existing gate and ownership checks. Keep scopes independent; do not infer cross-Playbook sharing, order, native execution or token limits. No paid calls, new runtime or mandatory attachments.
