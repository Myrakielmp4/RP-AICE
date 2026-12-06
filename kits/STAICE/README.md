# STAICE — SillyTavern AI Content Enhancer

**Final package completeness:** derive an independent checklist from the request, original and native route; compare all required fields, variants, links and assets against the actual delivered files or inline fields. Read back the final ZIP/folder and reviewed bytes where available; missing or unresolved items prevent complete delivery claims. See `skills/INFORMATION_CONSERVATION.md`. Manual equivalent if tools unavailable. No native QA annex.


**Final delivery conservation:** compare the complete original and actual delivered resource sets in both directions. Reconcile all original units and classify every new one; do not reconstruct missing canon by invention. Use `skills/INFORMATION_CONSERVATION.md` for exact uncovered spans, explicit deduplication and order review. Manual equivalent when execution is unavailable.


**Source-bound diagnostics:** Before grading, correcting or optimizing, use `references/EVIDENCE_REVIEW.md`. Quote actual artifact evidence, distinguish symptoms from causes, preserve source, and recheck the complete final candidate and affected dependencies. No invented proof, no automatic credit for an unchanged cause. The manual review remains sufficient for hosts without execution; optional snapshot arithmetic does not establish semantic or native correctness.


**Mandatory scoring scope:** Use `rules/SCORING.md` and the local evidence review procedure before grading or comparing revisions. A partial score is never a global grade; show full coverage, missing checks, unresolved findings and source evidence. A fix needs actual resolution evidence. The ZIP is a standalone conversational LLM kit; work directly in chat, use manual review if code execution is unavailable, and never invent a test or require creator-side installation. Deliver complete native content or verified editor-ready fields, not just a score.


## P0 — Conservation before delivery (mandatory)

Read the complete P0 section in `skills/INFORMATION_CONSERVATION.md` before optimizing, reconstructing or converting. Preserve the entire original; map every unit to the actual delivered, usable destination. No raw loss or invented replacement. Unknown source, activation or equivalence stays provisional; known loss blocks replacement. A score, builder status or `accepted_losses` cannot override this rule.


## Information conservation (mandatory)
Apply `skills/INFORMATION_CONSERVATION.md` before and after every optimization, conversion, rebuild or substantive revision. Compare the complete baseline and complete destination resources. No unique source information may disappear; a reformulation or relocation must preserve meaning and effective availability. An archive alone is not equivalent to active retention. Unmapped or lost source information blocks replacement; unknowns remain provisional. A lower-level build or score is never sufficient.

**V 0.43.0.2026.12.06 · 2026-11-28 · RP-AICE Suite**

LLM-hosted authoring, review, scoring, optimization, native-format compatibility and maintenance toolkit for SillyTavern. Attach this ZIP to a conversational AI project, use PROJECT_INSTRUCTIONS.txt and read AGENT.md/CORE.md. English content by default; reply in the user's language. Start with `QUICKSTART.md` for the short P0 workflow. Optional Python 3.10+ standard-library tooling is for the host, not a required installation. STAICE is neither a SillyTavern extension nor an RP engine; it contains no deployed universe, character or gameplay pack. Templates are optional and fictional placeholders only.

## Layout
- `AGENT.md`, `CORE.md`, `PROJECT_INSTRUCTIONS.txt`: operating workflow.
- `skills/`, `rules/`, `references/`: task-specific authoring, review, platform evidence and deployment.
- `templates/`: native candidates and editor workbenches, including memory and extension contracts.
- `STAICE_CORE/`, `staice.py`, `tests/`: optional offline validation/build tools.

## Scope boundary
RP-AICE Bridge owns all cross-platform conversions. STAICE receives reviewed SillyTavern candidates for native authoring and validation. V1/V2/V3 migration, PNG packaging and native World Info embedding/extraction remain internal compatibility tools, not foreign-platform adapters. See `skills/conversion.md`.

## Optional commands
From the STAICE directory: `python staice.py --help`.
- `inspect FILE.json|FILE.png` — common static report for V1/V2/V3, World Info, Regex, Quick Reply V2, supported Chat Completion presets and PNG card metadata. Detailed QR/Regex report callers must use `audit-qr`/`audit-regex` since 0.12.
- `build-card FIELDS.json OUT.json` — V2 from explicit native fields.
- `build-card-v3 FIELDS.json OUT.json` — V3 from explicit native fields.
- `convert-card CARD.json OUT.json --target 2|3` — conservative V2/V3 conversion; opt in to known losses with `--allow-loss` (not for decorators).
- `build-world ENTRIES.json OUT.json` — native WI from explicit entry objects.
- `embed-world WORLD.json BOOK.json --name NAME [--portable]` — output a character_book object (not a complete card); default preserves mapped SillyTavern extension controls; portable mode refuses advanced behavior.
- `extract-world CARD_OR_BOOK.json WORLD.json` — convert a supported embedded book to native World Info. Warnings on stderr; unknown/unmapped data blocks conversion.
- `audit-world WORLD.json` — duplicate content, shared keys, possible recursion cycles and configuration hazards.
- `preview-world WORLD.json MESSAGES.json --scan-depth N [--case-sensitive] [--whole-words] [--volume] [--also-world OTHER.json ...]` — first-pass literal matching preview, with undetermined entries; optional per-book and aggregate original content volumes. Repeat `--also-world` for the explicitly selected stack. No actual activation engine or token counter.
- `build-qr REQUEST.json OUT.json [--allow-auto]` — native Quick Reply V2 from `{name, rows}`; manual by default.
- `audit-qr SET.json` — structure and automation hazards; `audit-script SCRIPT.txt` — limited static command classification.
- `audit-automation REQUEST.json` — `{sets, worlds}` arrays of supplied QR and standalone WI objects; dependency and duplicate automation audit.
- `audit-chat CHAT.jsonl` — offline selected-message consistency check for supported solo JSONL.
- `make-checkpoint CHAT.jsonl REQUEST.json OUT.json` — private host-side review checkpoint; explicit `{game, branch, revision, state}`.
- `check-checkpoint CHECKPOINT.json CHAT.jsonl --game GAME --branch BRANCH` — classify selected-message history match; no native restore. See `references/MEMORY_COMPATIBILITY.md`.
- `build-regex REQUEST.json OUT.json [--allow-enable]` — native Regex candidate; disabled and display-only by default.
- `audit-regex RULE.json` / `audit-regex-pipeline SCOPES.json` — structural and cross-scope review; `SCOPES` contains `global`, `preset`, `character` arrays.
- `preview-regex RULE.json TEXT.txt` — explicit bounded editor-style preview, optional Node.js 18+; no macros or native session.
- `audit-mechanics DESIGN.json` — host-only design lint (profiles, domains, dependencies, writer ownership, no-commit cases).
- `check-mechanic-case DESIGN.json OBSERVED.json --index N` — compare supplied state observation to an explicit expected snapshot; no execution.
- `audit-batch REQUEST.json` — private explicit native JSON inventory with duplicate payloads, name collision warnings and declared dependency blockers; no conversion or file modification.
- `audit-preset PRESET.json` — supported native Chat Completion preset structure, order references and connection-field warning; no values echoed.
- `audit-prompt-plan PLAN.json` — host-only declared context arithmetic for either API family; no rendering, tokenization or automatic trimming.
- `migrate-v1 OLD.json OUT.json` — explicit V1 → V2, preserves extra source fields in an inert namespaced extension.
- `embed-png IMAGE.png CARD.json OUT.png` / `extract-png IMAGE.png OUT.json` — V2 `chara` or V3 `ccv3` metadata; `--dual` creates a V2 fallback only when downgrade needs no explicit loss. V3 takes precedence on read; original files never overwritten.
- `agency CARD.json`, `dialogue ORIGINAL.txt REVISED.txt`, `score REQUEST.json`, `budget REQUEST.json`, `trace TRACE.json`.
- `audit-acceptance REPORT.json` — validate declared native evidence per target/profile, never certify the runtime.
- `compare-native BEFORE.json AFTER.json` — strict same-kind native card/World Info comparison, without field values; review any normalization.
- `python -m unittest discover -s tests -v` — local regressions.

No network, no automatic script execution or installation. Optional Regex preview invokes only the bundled helper with pattern and text as data. Native import and exact backend-dependent prompt assembly must be checked in SillyTavern. No assumed universal token or file-size cap. See VALIDATION.md and references/PLATFORM_BASELINE.md.

## Default scope
Most projects require only a Character Card and, where useful, a lorebook. See `rules/PROFILES.md` for when to use optional macros, STscript/Quick Replies or separately installed integrations. No executable code belongs in ordinary card text. A linked World Info automation ID references an independently configured Quick Reply, not an embedded sandbox. See `rules/RELEASE.md` for the one-active-version policy.

## Release maturity
Beta: cumulative offline tooling is regression-tested; native acceptance is pending. Follow `rules/NATIVE_ACCEPTANCE.md` with an isolated target installation before asserting runtime compatibility. Use `--help` and `--version` to identify the host tools.

For practical authoring and maintenance paths, see `rules/WORKFLOWS.md`; template roles and expected placeholder checks are indexed in `templates/README.md`.

For behavior-first authoring, conditional traits and controlled integration QA, consult `references/CONTROLLED_INTEGRATION_REVIEW.md` and the optional `templates/CONTENT_INTEGRATION_PILOT.md`. Existing native contracts and scorecards retain priority; no new required fields or runtime mechanics.

### Transcript intake (0.14.1-beta)

The local transcript analyzer rejects duplicate JSON keys, nonfinite JSON values and invalid comparison labels. Reports use the platform-specific schema identifier derived from the same constant as the input schema. Existing valid transcripts remain supported. Observed-text heuristics are not native execution or proof of model identity.

### Evidence-led review (0.15.0)
Use `references/EVIDENCE_REVIEW.md` directly in chat. Optional `review-checklist KIND` and `evidence-review PLAN [--previous PLAN]` derive per-dimension coverage from individual documented checks, preserve stable issues and block false progress comparisons when feature inventory, applicability or evidence basis changes. Existing scoring weights, native contracts and Bridge handoff are unchanged.

## Guideline freshness (required for relevant content work)

Mandatory guideline freshness gate: before every relevant content request, use `references/GUIDELINE_FRESHNESS.md` and `references/GUIDELINE_SOURCE_INDEX.md`. Compare the actual current date with the last successful verification of every applicable policy source and scope (NOT archive version/date or official effective date). If different, unknown or incomplete, consult the current authoritative sources using available host browsing before assessing content; same-day reuse only for identical verified scope, recheck if policy/scope changes. If access fails or is forbidden, disclose stale/partial/unverified status, do not claim current compliance, and keep editorial work provisional. Record sources, date, revision or unknown, changes and unresolved checks. This mandatory freshness procedure supersedes older optional-verification language; no installation or native runtime required.


Apply `rules/FREE_ONLY_RELEASE.md` (including `skills/FREE_TIER_AND_BUDGET.md`) and the applicable common skills in `references/COMMON_SKILL_MAP.md`. Use `templates/FREE_RELEASE_REVIEW.md` as an inline internal checklist, not a mandatory extra artifact. No premium recommendation; policy/free readiness stays separate from existing quality scores.

## Shared context ledger (required for relevant content review)
Use `skills/CONTEXT_LEDGER.md` before and after changes, with actual low/typical/worst assembled prompt scenarios. Optional `python context_ledger.py templates/context-ledger.request.json.example` performs arithmetic only. Existing specialized calculators remain available; no default planning limit is proof of free access. Never require the user to run it or include its worksheet in native exports.


## Advanced public layout — V 0.28.0.2026.11.29
Apply `skills/ADVANCED_PUBLIC_LAYOUT.md` for display-copy work before using older presentation templates. SillyTavern Creator’s Notes (`data.creator_notes` in portable V2) is the display-oriented destination, NOT Character Note/depth prompt, description or system prompt. Official Character Design documentation checked 2026-11-28: https://docs.sillytavern.app/usage/core-concepts/characterdesign/ confirms Markdown/HTML and first lines as list preview; does not establish exact sanitizer, CSS properties or installed version. Explicit macros/presets may inject notes; check effective context. Markdown first, HTML only with exact editor evidence; no backend entitlement inferred. The optional `public_layout.py` helper produces static candidates only; no creator installation. Release phase: beta.


## Specialized presentation catalog
For type-specific display copy, repeated blocks, compact layout, visual review and source-preserving conversion, consult `skills/PUBLIC_LAYOUT_CATALOG.md` and `templates/public-layout/catalog/`. Optional helper `layout_catalog.py`; no creator dependency, no native certification. Use current exact-field free evidence.

## Source-bound ensemble review and correction
For linked resources apply `skills/RESOURCE_COHERENCE.md` before optimizing or redistributing facts; record explicit activation profiles and unknown coverage. Use `skills/EDITORIAL_CORRECTION.md` for exact source-bound revisions and recheck all affected dependents. Existing native validators and scorecards retain authority; graph and edit helpers are optional assistant-side evidence checks, never runtime or native certification. Use card description, scenario, chosen greeting, Character Note, attached World Info, active prompt preset and STscript/Quick Reply only when actually enabled. Account for insertion depths, selective activation and recursion; do not assume Creator Notes enter prompts. Verify local backend and tokenizer separately.

## Tavern-family interchange
Source-preserving JSON preflight, exact-format relay planning, mirror-safe text revision and readback comparison. See `skills/TAVERN_INTERCHANGE.md` and `references/TAVERN_INTERCHANGE_ROUTE.md`.

## Deep semantic review
For substantive character, scene and linked-resource reviews, use the semantic continuity pass in `skills/RESOURCE_COHERENCE.md`: psychology, directional relations, actor-specific knowledge, causal chronology, instruction scope and native placement. Apply the existing scorecard and source-bound editorial correction only after contextual review; optional `audit_semantics` in `resource_coherence.py` checks reviewer-declared annotations, never semantic truth. Use card description/personality and selected greeting, actual character note and prompt preset; distinguish attached, embedded, global and inactive World Info. Do not assume a particular backend, insertion depth, recursion, regex or STscript/Quick Reply is enabled. Creator Notes are public/editorial unless explicit injection is evidenced.

## Longitudinal behavior review
For supplied multi-turn conversations or behavioral testing, apply `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md` alongside the existing narrative, semantic, scoring and native evidence routes. Review personality, voice, directional relations, initiative, agency, memory, progression, mechanics and continuity from exact turn evidence. The optional annotated trace extension checks source-bound state transitions, prerequisites and declared coverage, and reports recurring non-adjacent replies; it neither extracts meaning nor scores automatically. Use selected Character Card greeting, persona, actual World Info, prompt preset and character note. Audit one selected swipe/branch; keep Regex/Quick Reply/STscript and state checkpoints separate from generated narrative. No inferred backend or native execution. Work directly in chat; no required installation, runtime, native schema or annex. Distinguish supplied observations, synthetic tests and native execution; leave uncovered criteria unresolved.


For long conversation review, consult `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md` (Long selected-history review). Audit one selected contiguous history up to 2,000 complete exchanges with the optional `trace-long` route; preserve original evidence indices, review gaps, branch boundaries and native-state uncertainty. Manual equivalent remains valid. No mandatory command, new native field or automatic grade.


For branch, alternate opening, or before/after review, apply the paired long-history comparison procedure in `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md`. Optional `trace-long-compare` handles two selected histories of up to 2,000 exchanges each; exact hashes, independently reviewed passages, explicit context and resource versions, and non-causal candidate labels are required. Use the existing rubric and manual review if the source cannot be represented losslessly.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use existing native character cards, Persona, independent World Info and embedded primary Character Book, presets, Quick Replies/STscript and actual chat/global bindings. Preserve alternate greeting, branch, private memory and extension boundaries. No assumption of runtime priority or global activation. Recheck native formats, current free-only/guidelines and behavior before delivery.

For reusable narrative mechanics and generic lore authoring, consult `skills/GENERIC_SEMANTIC_LORE.md` and `templates/generic-lore/library.json.example`. Select only required families; use the local optional `generic_lore.py` composer for a disabled native draft, never as a runtime or required dependency. Merge essential core guidance into verified persistent fields.


For confirmed-snapshot arithmetic (34 recipes, including fixed calendars, geometry, confirmed dice, fictional resources and linked calculations) and selectable native script candidates, use `skills/PROGRAMMABLE_MECHANICS.md`. No automatic event/state mutation, no required CLI or new runtime.

For multiple dependent calculations from one confirmed actor/branch/epoch, use the ordered `compose_linked` route in `skills/PROGRAMMABLE_MECHANICS.md`. Rebuild all linked outputs after changed inputs; no runtime propagation or automatic state mutation.

For confirmed stateful mechanics, use the bounded journal in `skills/PROGRAMMABLE_MECHANICS.md` and `simulate_actions` / `verify_checkpoint` in the existing composer. Review confirmed events and one state authority; simulation is local and not a native commit.

For advanced confirmed-event simulation, see `skills/ADVANCED_STATE.md` and `templates/internal-review/advanced-state.request.json.example`. Internal reference model only; existing native routes remain authoritative.


For optional systemic confirmed-event simulations, follow `skills/SYSTEMIC_STATE.md`. Reuse the existing lifecycle and verified native routes. Internal reference model only; no automatic native writes or required creator files.

### Confirmed journal handoff
Optional `confirmed_transition.build` prepares guarded manual STscript checkpoint transitions. Read `skills/CONFIRMED_TRANSITION.md`. Retain the confirmed journal; the native receipt is not a game-state store. No mandatory HUD or automatic activation.


**Narrative-first:** see `skills/MECHANICS_CODE_COMMON.md` for the mandatory context-protection gate; advanced simulation is opt-in, not the default bot workflow.

## Optional community World Info resources

See the [pinned community library](../../docs/COMMUNITY_LIBRARY.md) and its [inventory](../../docs/COMMUNITY_LIBRARY.json). The inspected snapshot contains 15 SillyTavern World Info books with 1,003 entries, five constant entries and no secondary-key lists. All entries exclude recursive activation and prevent further recursion. Six books include root-level scan/budget/recursion metadata; verify actual application settings instead of assuming those fields set runtime budgets. 585 entries carry `useRegex: false`; local literal preview now tolerates this exact flag without changing the source or treating it as a native regex switch. Other unsupported controls remain undetermined. The collection has narrative World Info projections, not equivalent deterministic STscript implementations. Select relevant books; avoid duplicate embedding and measure actual injection in the target runtime.

## Multi-book contextual review (V 0.43.0.2026.12.06)

For contextual optimization of several World Info books, compare the actual selected resources on identical representative messages with explicit scan depth, case and whole-word settings. Use the existing first-pass preview independently per source; optional `preview-world ... --volume` and repeated `--also-world FILE.json` add original content counts and preserve each book's local UID namespace. Candidate, undetermined, not-selected and disabled volumes partition the source inventory; enabled-constant and constant-candidate volumes are overlapping subsets. Report characters and UTF-8 bytes, never estimated tokens as measured injection. Do not silently deduplicate equal UID or text across books, choose a budget, or treat unsupported controls as inactive. Select only applicable books, retain all relevant safety and canon rules, and review overlapping triggers in context. The same words can refer to distinct domains (e.g. ecological carrying capacity vs inventory capacity); scope before rewriting. Actual global/character/chat/persona bindings, budget selection, recursion, prompt assembly, tokenization and response reserve require separate evidence and the context ledger. A lower candidate volume is not proof of equivalent roleplay behavior.

```sh
python staice.py preview-world species.json messages.json --scan-depth 1 --whole-words --volume --also-world worlds.json
```

Compare the identical message file and matching settings against a larger selected scope. The helper is optional host-side QA, not an export or a required attachment.
