# Skill router

## Mandatory suite-wide free-only and shared skills
Before every applicable task, apply `rules/FREE_ONLY_RELEASE.md` and `skills/FREE_TIER_AND_BUDGET.md`, in addition to the daily guideline check. This overrides earlier paid-tier/upgrade/paid-provider/premium asset recommendations. No required paid feature, third-party account/service, external dependency or invented native limit. Use `references/COMMON_SKILL_MAP.md` to route the shared layout, authoring/review, cross-content canon and mechanics/code skills to local native evidence. Preserve the existing scorecard and native fields; unknown plan limits or required feature availability imply provisional, not verified free release. Return directly usable native content where supported, otherwise clearly labelled manual fields. Bridge alone handles foreign conversion. Do not require the creator to run a CLI or provide separate mandatory annexes.

| Request | Read |
|---|---|
| Companion, world, multi-character, starting messages | companion-authoring.md, narrative-review.md; character-dynamics.md when relevant |
| Lorebook, worldbuilding, semantic retrieval | lorebook-review.md; npc-and-discovery.md when relevant |
| Persistent state, mechanics, variables, event gates | playbook-engineering.md |
| Native Saucepan JSON creation and backup maintenance | native-builder.md |
| Bio, avatar, tags | presentation.md |
| Collection, post, prompt (manual) | publication.md, presentation.md |
| Universal continuity engine | playbook-engineering.md, references/URE_CORE.md |
| Canon, narrative continuity, player agency | narrative-review.md, scene-consequences.md, canon-and-memory.md |
| Dialogue revision | dialogue-naturalness.md |
| Batch maintenance, backup correction, semantic evidence | maintenance.md, references/MAINTENANCE.md |
| Audit, score, optimize, release | audit-and-optimize.md, quality-and-release.md |
| Slow burn, resistance, payoff pacing, multi-cast differentiation | character-dynamics.md |
| NPCs, secrets, world motion, investigation | npc-and-discovery.md |
| Chat-log memory extraction, update, compression | behavioral-memory.md |
Read references/PLATFORM_BASELINE.md before platform claims; native field mapping in references/NATIVE_FORMATS.md. Use only relevant skills, no mandatory external dependencies.

For authoring standards consult references/COMMUNITY_AUTHORING.md.

For modular mechanics, simulation and Luau review: mechanics-composition.md and references/MECHANICS_LIBRARY.md. For single/ensemble/world editorial workbenches and lore/memory: editorial-workbench.md.

For long-play continuity and compression, use `behavioral-memory.md` together with `references/MEMORY_LEDGER.md`; for explicit story-time simulation use `references/URE_CLOCK.md`.

Game saves: consult `references/GAME_SAVE_PROTOCOL.md` and `templates/game-save/`.

For substantive reviews, apply `rules/EVIDENCE_REVIEW.md` (manual or optional `review-checklist KIND` / `evidence-review worksheet.json`). Derive coverage from actual evidence; retain unresolved issues and flag feature changes before comparing. Keep original scorecard weights and native boundaries.

## Shared context ledger (required for relevant content review)
Use `skills/CONTEXT_LEDGER.md` before and after changes, with actual low/typical/worst assembled prompt scenarios. Optional `python context_ledger.py templates/context-ledger.request.json` performs arithmetic only. Existing specialized calculators remain available; no default planning limit is proof of free access. Never require the user to run it or include its worksheet in native exports.


For long conversation review, consult `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md` (Long selected-history review). Audit one selected contiguous history up to 2,000 complete exchanges with the optional `trace-long` route; preserve original evidence indices, review gaps, branch boundaries and native-state uncertainty. Manual equivalent remains valid. No mandatory command, new native field or automatic grade.


For branch, alternate opening, or before/after review, apply the paired long-history comparison procedure in `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md`. Optional `trace-long-compare` handles two selected histories of up to 2,000 exchanges each; exact hashes, independently reviewed passages, explicit context and resource versions, and non-causal candidate labels are required. Use the existing rubric and manual review if the source cannot be represented losslessly.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use existing maintenance, portfolio, library, dependency and chapter routes; separate companion core and chapter-based lore from Playbook state/phase ownership, collections and posts. Reuse reviewed native builders, never invent native associations. This is content inventory maintenance, not the playable roster engine. Recheck native formats, current free-only/guidelines and behavior before delivery.


The existing `resource-profile` CLI / `profile` workbench reports `opening_matrix` for Companions, from `starting_scenarios[i].message` only (not titles or card text). Review lexical candidates contextually; see the native authoring/review skill.

## Advanced state simulation
Use `skills/ADVANCED_STATE.md` for confirmed-event expected-state design, atomic transactions, timelines, quests, graph travel, seeded draws and checkpoint reconstruction. Optional authoring helper `advanced_state.py`; native deployment is separate and must use existing platform-specific evidence and lifecycle gates.


## Dynamic confirmed-event simulation
Use `skills/DYNAMIC_STATE.md` and optional `dynamic_state.py` for recurring state, bounded movement, derived statistics, atomic resource production/transfer, alternative quest outcomes and source-bound branch/projection. This is authoring-side only; preserve the existing native routes and gates. 


## Confirmed native resource owner (optional)
Use `skills/CONFIRMED_NATIVE.md` and `SPAICE_CORE.confirmed_native.pack` for a reviewed explicit numbered-action resource/time plan. One packed variable, one rule; no cross-Playbook atomicity claim. Preserve existing native routes and source.


For confirmed dynamic plans, `skills/CONFIRMED_NATIVE.md` now selects packed v2 only when rolls are present; keep v1 otherwise.


For reviewed explicit-command spatial or quest plans use `skills/CONFIRMED_NATIVE.md`; retain the prior prose and native routes.
