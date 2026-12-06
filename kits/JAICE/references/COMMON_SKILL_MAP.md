# JAICE common skill map — 1.5.0

Primary scope: Character text, public bio, lorebook JSON, standalone ES6+ scripts, avatars.

Bot fields are text. Separate public bio and model-facing fields. Use verified passive HTML/CSS/Markdown and `BIO_PUBLISHING.md`; class names and save behavior need readback. Apply current Janitor runtime contract, not other JS APIs. Project baseline 400,000 UTF-8 bytes per script resource and 9,000-token global reference budget are working evidence, not free-model context entitlement or bot field caps.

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
- `skills/bot-authoring.md`
- `skills/bio-presentation.md`
- `skills/janitor-script-runtime.md`
- `skills/script-engineering.md`
- `references/PLATFORM_BASELINE.md`

## Existing skills and rules retained
- `skills/SKILL.md` — Skill router
- `skills/audit-and-optimize.md` — Audit, optimization and progress
- `skills/audit-bot.md` — Bot audit
- `skills/avatars-and-cards.md` — Avatars and import cards
- `skills/bio-presentation.md` — Public bio presentation
- `skills/bot-authoring.md` — Native bot authoring
- `skills/bot-template-workflow.md` — Native bot field workflow
- `skills/canon-and-memory.md` — Canon, openings and memory verification
- `skills/context-coupling.md` — Context coupling
- `skills/control-flow-and-maintainability.md` — Control flow and maintainability
- `skills/dialogue-naturalness.md` — Dialogue naturalness
- `skills/html-css-markdown.md` — HTML, CSS and Markdown review
- `skills/janitor-bot-production.md` — Bot production
- `skills/janitor-content-guidelines.md` — Publication and content-guideline review
- `skills/janitor-script-runtime.md` — Janitor.AI sandbox engineering
- `skills/javascript-callbacks-and-clones.md` — Callbacks, error handling and duplication
- `skills/javascript-mastery.md` — JavaScript ES6+ semantic review
- `skills/javascript-quality-practices.md` — Quality practices
- `skills/javascript-review.md` — ES6+ script creation and review
- `skills/js-scope-and-reference-parity.md` — Scope, class methods and reference expectations
- `skills/lorebook-review.md` — Lorebook creation and review
- `skills/memory-and-world.md` — State, lore and world continuity
- `skills/narrative-review.md` — Narrative and character review
- `skills/public-presentation.md` — Public bot presentation
- `skills/quality-and-release.md` — Quality and delivery
- `skills/reference-lint-and-architecture.md` — Mechanical reference review
- `skills/scene-consequences.md` — Scene consequences
- `skills/script-engineering.md` — Developing and repairing ES6+ scripts
- `skills/scripts-and-lorebooks.md` — Scripts and lorebooks
- `skills/template-crash-and-lifecycle.md` — Template and marker lifecycle
- `skills/ure-engineering.md` — Adapting advanced script templates
- `rules/DEPLOYMENT.md` — Native deployment and context rules
- `rules/SCORING.md` — JAICE scorecard — v1 provisional rubric

Select relevant native templates from the existing kit; shared guidelines do not invent a native field/schema.


## Advanced public layout — V 1.9.0.2026.11.29
Apply `skills/ADVANCED_PUBLIC_LAYOUT.md` for display-copy work before using older presentation templates. Character public Bio: existing `references/BIO_PUBLISHING.md` and `templates/bots/{single,duo,world}/02_Bio.html` are design evidence, not proof of native free save. Advanced passive HTML only on current verified native editor path; otherwise Markdown if verified, then text. Keep Personality, Scenario, First Message and scripts separate. No required publisher extension. The optional `public_layout.py` helper produces static candidates only; no creator installation. Release phase: stable.


## Specialized presentation catalog
For type-specific display copy, repeated blocks, compact layout, visual review and source-preserving conversion, consult `skills/PUBLIC_LAYOUT_CATALOG.md` and `templates/public-layout/catalog/`. Optional helper `layout_catalog.py`; no creator dependency, no native certification. Use current exact-field free evidence.

## Source-bound ensemble review and correction
For linked resources apply `skills/RESOURCE_COHERENCE.md` before optimizing or redistributing facts; record explicit activation profiles and unknown coverage. Use `skills/EDITORIAL_CORRECTION.md` for exact source-bound revisions and recheck all affected dependents. Existing native validators and scorecards retain authority; graph and edit helpers are optional assistant-side evidence checks, never runtime or native certification. Use native Personality, Scenario, selected First Message, lorebook entries and standalone scripts. Do not infer ordering or dynamic scenario writes: review actual script path and distinguish source, conditional injection and memory. Public Bio stays out of runtime unless evidence shows otherwise. Use canon_matrix, opening_matrix and script review when applicable.

- Tavern-format source preservation: `skills/TAVERN_INTERCHANGE.md`; `references/TAVERN_INTERCHANGE_ROUTE.md`.

## Deep semantic review
For substantive character, scene and linked-resource reviews, use the semantic continuity pass in `skills/RESOURCE_COHERENCE.md`: psychology, directional relations, actor-specific knowledge, causal chronology, instruction scope and native placement. Apply the existing scorecard and source-bound editorial correction only after contextual review; optional `audit_semantics` in `resource_coherence.py` checks reviewer-declared annotations, never semantic truth. Character personality and voice belong in Personality; scenario state and chosen First Message establish the opening. Use actual JSON lore entries and verified script injection paths for knowledge/mechanics. Bio is public. Recheck opening_matrix, canon_matrix, narrative_semantics and hybrid audit; keep player agency and historical script-runtime limits separate.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use native character/Persona fields, linked static JSON lore or standalone ES6+ resources, actual trigger/Scenario memory and the existing deployment and canon contracts; do not infer automatic linkage or script scope. Preserve the independent openings and required synchronized rules. Recheck native formats, current free-only/guidelines and behavior before delivery.
