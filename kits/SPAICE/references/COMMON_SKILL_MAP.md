# SPAICE common skill map — 0.55.0-alpha

Primary scope: Companions, lorebooks, Playbooks, collections, posts, prompts, avatars.

Use native schema and field evidence; preserve image IDs and linked resources. Use text-first and semantic lore when Playbook access or Luau capabilities are unverified. No assumed JS, global context order, durable cross-Playbook table or paid model. Verify actual editor and free limits separately.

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
- `skills/companion-authoring.md`
- `skills/playbook-engineering.md`
- `skills/editorial-workbench.md`
- `skills/presentation.md`
- `references/NATIVE_FORMATS.md`

## Existing skills and rules retained
- `skills/SKILL.md` — Skill router
- `skills/audit-and-optimize.md` — Audit and optimization
- `skills/behavioral-memory.md` — Behavioral memory (optional editorial workflow)
- `skills/canon-and-memory.md` — Canon and memory
- `skills/character-dynamics.md` — Character dynamics and bias design
- `skills/companion-authoring.md` — Companion creation
- `skills/dialogue-naturalness.md` — Dialogue naturalness
- `skills/editorial-workbench.md` — Editorial workbenches and release checks
- `skills/general-content-lifecycle.md` — General content lifecycle
- `skills/lorebook-review.md` — Semantic lorebook authoring and audit
- `skills/maintenance.md` — Maintenance and evidence-led audit
- `skills/mechanics-composition.md` — Mechanics composition and validation
- `skills/narrative-review.md` — Narrative and character review
- `skills/native-builder.md` — Native Saucepan creation and maintenance
- `skills/npc-and-discovery.md` — NPC, world motion and discovery
- `skills/playbook-engineering.md` — Playbook engineering
- `skills/presentation.md` — Public presentation, avatar and collections
- `skills/publication.md` — Collections, Posts and Prompts — manual editor delivery
- `skills/quality-and-release.md` — Quality and release
- `skills/scene-consequences.md` — Scene consequences
- `rules/DEPLOYMENT.md` — Deployment and context
- `rules/EVIDENCE_REVIEW.md` — Evidence-led review — SPAICE 0.53.0-alpha
- `rules/NATIVE_ACCEPTANCE.md` — Native acceptance evidence — private, optional
- `rules/SCORING.md` — SPAICE scorecard — v1 provisional rubric

Select relevant native templates from the existing kit; shared guidelines do not invent a native field/schema.


## Advanced public layout — V 0.59.0.2026.11.29
Apply `skills/ADVANCED_PUBLIC_LAYOUT.md` for display-copy work before using older presentation templates. Companion preview and long public description: use native lengths and Markdown candidate per `skills/presentation.md`; no HTML/CSS assumption. Also use existing `templates/publication/` for collection, post and prompt metadata. Preserve short/long distinction, actual tags, links and image IDs. Use plain fallback until free editor support verified. The optional `public_layout.py` helper produces static candidates only; no creator installation. Release phase: alpha.


## Specialized presentation catalog
For type-specific display copy, repeated blocks, compact layout, visual review and source-preserving conversion, consult `skills/PUBLIC_LAYOUT_CATALOG.md` and `templates/public-layout/catalog/`. Optional helper `layout_catalog.py`; no creator dependency, no native certification. Use current exact-field free evidence.

## Source-bound ensemble review and correction
For linked resources apply `skills/RESOURCE_COHERENCE.md` before optimizing or redistributing facts; record explicit activation profiles and unknown coverage. Use `skills/EDITORIAL_CORRECTION.md` for exact source-bound revisions and recheck all affected dependents. Existing native validators and scorecards retain authority; graph and edit helpers are optional assistant-side evidence checks, never runtime or native certification. Use Companion card, selected starting scenario and bound Lorebook/Playbook context; no inferred durable state, execution ordering or free Playbook availability. Public description, collection and post are distinct. Follow native canon contract and public generic-only distribution inventory.

- Tavern-format source preservation: `skills/TAVERN_INTERCHANGE.md`; `references/TAVERN_INTERCHANGE_ROUTE.md`.

## Deep semantic review
For substantive character, scene and linked-resource reviews, use the semantic continuity pass in `skills/RESOURCE_COHERENCE.md`: psychology, directional relations, actor-specific knowledge, causal chronology, instruction scope and native placement. Apply the existing scorecard and source-bound editorial correction only after contextual review; optional `audit_semantics` in `resource_coherence.py` checks reviewer-declared annotations, never semantic truth. Companion card carries stable personality, relationships and knowledge limits; starting scenario and selected opening carry scene-specific facts. Use Lorebook chapters for retrievable knowledge, Playbook only for verified conditional mechanics. Separate public description; do not assume semantic retrieval, state persistence, execution order or free Playbook availability.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use existing maintenance, portfolio, library, dependency and chapter routes; separate companion core and chapter-based lore from Playbook state/phase ownership, collections and posts. Reuse reviewed native builders, never invent native associations. This is content inventory maintenance, not the playable roster engine. Recheck native formats, current free-only/guidelines and behavior before delivery.
