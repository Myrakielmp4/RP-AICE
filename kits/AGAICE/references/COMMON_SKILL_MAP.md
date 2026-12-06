# AGAICE common skill map — 0.9.0-alpha

Primary scope: Native/Legacy/V2 character, Memory/Character Books, Library scenarios, events, embeds and presets.

Distinguish native persona from public description, V2 mirrors and Legacy losses. Use keywords, priority/weight, per-character scope and documented event flags; no arbitrary script runtime. Verify free context/model and embed availability; no paid-model prompt format assumptions.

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
- `references/CHARACTER_FORMATS.md`
- `references/MEMORY_AND_EVENTS.md`
- `skills/CHARACTER_OPTIMIZATION.md`
- `skills/MEMORY_OPTIMIZATION.md`

## Existing skills and rules retained
- `skills/BEHAVIORAL_REVIEW.md` — Behavioral and scene review — manual case-based protocol
- `skills/CHARACTER_OPTIMIZATION.md` — Character optimization — normative conversational skill
- `skills/CONTENT_AUTHORING.md` — Agnai Chat content authoring and review
- `skills/MEMORY_OPTIMIZATION.md` — Agnai memory, resource allocation and context optimization
- `skills/SKILL.md` — ---
- `rules/EVIDENCE_REVIEW.md` — Evidence-led Agnai Chat review — 0.3.0-alpha
- `rules/SCORING.md` — RP-AICE portable scorecard — v1 provisional rubric
- `rules/SCORING_PROFILES.md` — Specialized scoring profiles — companion to the existing rubric

Select relevant native templates from the existing kit; shared guidelines do not invent a native field/schema.


## Advanced public layout — V 0.12.0.2026.11.29
For relevant display-copy work, apply `skills/ADVANCED_PUBLIC_LAYOUT.md` and the existing daily guidelines/free-only gates. **Native route:** Cosmetic description / V2 creator_notes. Native description is cosmetic except generation use; V2 notes distinct; preserve persona and appearance prompts. Check hosted and provider scope separately.

Use the existing `templates/PUBLIC_PRESENTATION.md` and `references/PLATFORM_GUIDELINES.md` for exact field/policy evidence. No new native format or newly verified entitlement is asserted. For preview/copy fields with unknown markup, use text, keep visual theme as a design brief only, and use current verified native editor styling if available.
The optional `public_layout.py` helper is assistant-side only. Preserve native schemas, public/model separation and source copy. Phase: alpha.


## Specialized presentation catalog
Use `skills/PUBLIC_LAYOUT_CATALOG.md` and `templates/public-layout/catalog/` for ordered public sections, specialized templates, compact rendering, visual scoring and conversion. Optional helper `layout_catalog.py`; local routes are in `route_catalog_profile.py`. Respect exact-field free evidence. Native fields and schemas remain unchanged.

## Source-bound ensemble review
For linked resources use `skills/RESOURCE_COHERENCE.md`, `references/COHERENCE_EXAMPLE.md` and the existing native canon/context/correction skills. Review actual coactivation and exact source evidence; the optional helper is not a native schema or runtime. Re-audit dependent resources after authorized correction. Review selected character, active book entries, library scenario and event state. Do not equate cosmetic description, embeds or another actor’s memory with active persona.

- Tavern-format source preservation and compatibility preflight: `skills/TAVERN_INTERCHANGE.md`; local route `references/TAVERN_INTERCHANGE_ROUTE.md`.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## Mechanics lifecycle review
For mechanics design, correction and regression, apply `skills/MECHANICS_LIFECYCLE.md` with `skills/MECHANICS_CODE_COMMON.md`, existing native review and source-bound context placement. The optional `mechanics_lifecycle.py` compares declared state snapshots and lifecycle vectors; it never executes native content or certifies state persistence, semantic equivalence or free release.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Maintain canonical native/Legacy/V2 character identity and exact source separately; map Memory Books and Character Books, Library scenario references, event/flag contracts and participant-specific prompt scope. Review every dependent scenario, preset and event condition after a lore or flag change. Do not equate copied Memory Book entries with shared native identity; verify actual associations, triggers and free access. Recheck native formats, current free-only/guidelines and behavior before delivery.
