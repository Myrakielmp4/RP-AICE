# STAICE common skill map — 0.17.0-beta

Primary scope: Character cards, personas, World Info, prompts, presets, Quick Replies/STscript, regex.

Distinguish local app availability from actual free inference and third-party distribution. Use native STscript only for warranted deterministic needs, verified installed version and commands. No arbitrary JS sandbox assumption; no mandatory extension, remote API, API key, paid backend or model download.

Common methods are transplanted from JAICE's authoring/review, bio, dialogue, scene, script, context and canon workflows; SPAICE's lifecycle, behavioral memory and mechanics composition; STAICE's automation/memory; VFAICE's character/world/presentation and native resource workflows. They are editorial methods, not native capability claims. Apply only to supported free resources; when a category is absent, mark not applicable, or use a manual/text alternative only if requested and faithful. Do not port foreign API names, field caps, markup, SDKs or file types. Bridge performs foreign conversions; destination specialist evaluates resulting content.

| Required competency | Shared skill | Evidence and application |
|---|---|---|
| Creation, review, scoring, repair and maintenance | `skills/CONTENT_QUALITY_COMMON.md` | Select relevant actual native fields; apply existing rubric, return actual revision, re-evaluate equivalent scope. |
| Layout, public copy and avatar | `skills/PRESENTATION_COMMON.md` | Verify free formatting per field; native markup only; plain text fallback. |
| Free context, field/byte/usage limits | `skills/FREE_TIER_AND_BUDGET.md` | `references/FREE_PLAN_EVIDENCE.md`; current scope check and three budget scenarios. |
| Shared canon, continuity, memory, cross-resource integration | `skills/SHARED_CANON_COMMON.md` | Compare actual linked content, ownership, branching and combined context. |
| Code/data, scripts/mechanics, runtime limits | `skills/MECHANICS_CODE_COMMON.md` | Only verified native, free-compatible APIs and formats; no dependencies. |
| Policy, release, rights and provider scope | `rules/FREE_ONLY_RELEASE.md` | `references/GUIDELINE_FRESHNESS.md` and `references/GUIDELINE_SOURCE_INDEX.md`. |

## Platform-specific routes (existing)
- `skills/authoring.md`
- `skills/world-info.md`
- `skills/automation.md`
- `skills/mechanics.md`
- `references/PLATFORM_BASELINE.md`

## Existing skills and rules retained
- `skills/SKILL.md` — Skill router
- `skills/authoring.md` — Character authoring
- `skills/automation.md` — STscript and Quick Replies
- `skills/conversion.md` — Native compatibility, batch review and Bridge handoff
- `skills/extensions.md` — Regex and optional extensions
- `skills/mechanics.md` — Design and review of roleplay mechanics
- `skills/memory.md` — Memory and game state
- `skills/prompts.md` — Prompt configuration
- `skills/review.md` — Evidence-led review
- `skills/world-info.md` — World Info
- `rules/DEPLOYMENT.md` — Deployment rules
- `rules/NATIVE_ACCEPTANCE.md` — Native acceptance — release gate
- `rules/PROFILES.md` — Capability profiles — use the lowest sufficient level
- `rules/RELEASE.md` — Cumulative releases — one active archive
- `rules/SCORING.md` — STAICE scorecard — v1 provisional rubric
- `rules/WORKFLOWS.md` — Practical workflows — authoring and review

Select relevant native templates from the existing kit; shared guidelines do not invent a native field/schema.


## Advanced public layout — V 0.21.0.2026.11.29
Apply `skills/ADVANCED_PUBLIC_LAYOUT.md` for display-copy work before using older presentation templates. SillyTavern Creator’s Notes (`data.creator_notes` in portable V2) is the display-oriented destination, NOT Character Note/depth prompt, description or system prompt. Official Character Design documentation checked 2026-11-28: https://docs.sillytavern.app/usage/core-concepts/characterdesign/ confirms Markdown/HTML and first lines as list preview; does not establish exact sanitizer, CSS properties or installed version. Explicit macros/presets may inject notes; check effective context. Markdown first, HTML only with exact editor evidence; no backend entitlement inferred. The optional `public_layout.py` helper produces static candidates only; no creator installation. Release phase: beta.


## Specialized presentation catalog
For type-specific display copy, repeated blocks, compact layout, visual review and source-preserving conversion, consult `skills/PUBLIC_LAYOUT_CATALOG.md` and `templates/public-layout/catalog/`. Optional helper `layout_catalog.py`; no creator dependency, no native certification. Use current exact-field free evidence.

## Source-bound ensemble review and correction
For linked resources apply `skills/RESOURCE_COHERENCE.md` before optimizing or redistributing facts; record explicit activation profiles and unknown coverage. Use `skills/EDITORIAL_CORRECTION.md` for exact source-bound revisions and recheck all affected dependents. Existing native validators and scorecards retain authority; graph and edit helpers are optional assistant-side evidence checks, never runtime or native certification. Use card description, scenario, chosen greeting, Character Note, attached World Info, active prompt preset and STscript/Quick Reply only when actually enabled. Account for insertion depths, selective activation and recursion; do not assume Creator Notes enter prompts. Verify local backend and tokenizer separately.

- Tavern-format source preservation and compatibility preflight: `skills/TAVERN_INTERCHANGE.md`; local route `references/TAVERN_INTERCHANGE_ROUTE.md`.

## Deep semantic review
For substantive character, scene and linked-resource reviews, use the semantic continuity pass in `skills/RESOURCE_COHERENCE.md`: psychology, directional relations, actor-specific knowledge, causal chronology, instruction scope and native placement. Apply the existing scorecard and source-bound editorial correction only after contextual review; optional `audit_semantics` in `resource_coherence.py` checks reviewer-declared annotations, never semantic truth. Use card description/personality and selected greeting, actual character note and prompt preset; distinguish attached, embedded, global and inactive World Info. Do not assume a particular backend, insertion depth, recursion, regex or STscript/Quick Reply is enabled. Creator Notes are public/editorial unless explicit injection is evidenced.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use existing native character cards, Persona, independent World Info and embedded primary Character Book, presets, Quick Replies/STscript and actual chat/global bindings. Preserve alternate greeting, branch, private memory and extension boundaries. No assumption of runtime priority or global activation. Recheck native formats, current free-only/guidelines and behavior before delivery.
