# Skill router

## Mandatory suite-wide free-only and shared skills
Before every applicable task, apply `rules/FREE_ONLY_RELEASE.md` and `skills/FREE_TIER_AND_BUDGET.md`, in addition to the daily guideline check. This overrides earlier paid-tier/upgrade/paid-provider/premium asset recommendations. No required paid feature, third-party account/service, external dependency or invented native limit. Use `references/COMMON_SKILL_MAP.md` to route the shared layout, authoring/review, cross-content canon and mechanics/code skills to local native evidence. Preserve the existing scorecard and native fields; unknown plan limits or required feature availability imply provisional, not verified free release. Return directly usable native content where supported, otherwise clearly labelled manual fields. Bridge alone handles foreign conversion. Do not require the creator to run a CLI or provide separate mandatory annexes.

| Task | Read |
|---|---|
| Character, ensemble, world, persona | authoring.md |
| World Info, context and prompt composition | world-info.md; prompts.md |
| STscript, variables, Quick Replies, automation | automation.md |
| Regex, extensions, advanced integrations | extensions.md |
| Memory, save/load | memory.md; automation.md |
| Roleplay mechanics, state design, case review | mechanics.md; memory.md |
| Bridge handoff, native compatibility, batch and release | conversion.md; ../rules/DEPLOYMENT.md |
| Scoring, narrative, trace | review.md; ../rules/SCORING.md |

Controlled integration pilot: `../references/CONTROLLED_INTEGRATION_REVIEW.md`, optional `../templates/CONTENT_INTEGRATION_PILOT.md`.

Evidence-led scoring and comparison: `review.md` and `../references/EVIDENCE_REVIEW.md` (optional worksheet and calculator; no required installation).

## Shared context ledger (required for relevant content review)
Use `skills/CONTEXT_LEDGER.md` before and after changes, with actual low/typical/worst assembled prompt scenarios. Optional `python context_ledger.py templates/context-ledger.request.json.example` performs arithmetic only. Existing specialized calculators remain available; no default planning limit is proof of free access. Never require the user to run it or include its worksheet in native exports.


For long conversation review, consult `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md` (Long selected-history review). Audit one selected contiguous history up to 2,000 complete exchanges with the optional `trace-long` route; preserve original evidence indices, review gaps, branch boundaries and native-state uncertainty. Manual equivalent remains valid. No mandatory command, new native field or automatic grade.


For branch, alternate opening, or before/after review, apply the paired long-history comparison procedure in `references/ROLEPLAY_TRACE_AUDIT_PROTOCOL.md`. Optional `trace-long-compare` handles two selected histories of up to 2,000 exchanges each; exact hashes, independently reviewed passages, explicit context and resource versions, and non-causal candidate labels are required. Use the existing rubric and manual review if the source cannot be represented losslessly.


## Context and memory placement
For context or memory redistribution, apply `skills/CONTEXT_PLACEMENT.md` with `skills/CONTEXT_LEDGER.md`, native memory/mechanics skills and source-bound coherence/review. The optional `context_placement.py` audits declared activation, required exact passages, duplicate coactive text, scoped writers and comparable token arithmetic; it does not edit content, prove activation or certify free release.


## State lifecycle engineering
For substantive mechanics creation, correction or integration, apply `skills/MECHANICS_LIFECYCLE.md` with the native design, simulation and source-bound context/coherence routes. Use independent expected and observed state sequences with exact artifact binding, explicit event/checkpoint IDs and missing coverage. The optional `mechanics_lifecycle.py` is read-only review tooling, not a runtime or native export. Existing native validators, scoring, free-only and guideline gates remain authoritative.


## Universe and roster maintenance
For multi-content creation, correction, consolidation or maintenance, apply `skills/UNIVERSE_MAINTENANCE.md` with the existing source-bound graph, revision, context and mechanics skills. The optional `universe_maintenance.py` compares supplied inventories and reports transitive impacts, scoped fact and duplicate candidates, and affected profiles. It never rewrites or merges resources. Use existing native character cards, Persona, independent World Info and embedded primary Character Book, presets, Quick Replies/STscript and actual chat/global bindings. Preserve alternate greeting, branch, private memory and extension boundaries. No assumption of runtime priority or global activation. Recheck native formats, current free-only/guidelines and behavior before delivery.


Use `python staice.py opening-matrix card.json` or `STAICE_CORE.cards.opening_matrix` on valid V1/V2/V3 JSON. Keep primary, alternate and V3 group-only greetings distinct; compare audience scope explicitly. Review lexical candidates contextually; see the native authoring/review skill.

For reusable narrative mechanics and generic lore authoring, consult `skills/GENERIC_SEMANTIC_LORE.md` and `templates/generic-lore/library.json.example`. Select only required families; use the local optional `generic_lore.py` composer for a disabled native draft, never as a runtime or required dependency. Merge essential core guidance into verified persistent fields.


For confirmed-snapshot arithmetic (34 recipes, including fixed calendars, geometry, confirmed dice, fictional resources and linked calculations) and selectable native script candidates, use `skills/PROGRAMMABLE_MECHANICS.md`. No automatic event/state mutation, no required CLI or new runtime.

For multiple dependent calculations from one confirmed actor/branch/epoch, use the ordered `compose_linked` route in `skills/PROGRAMMABLE_MECHANICS.md`. Rebuild all linked outputs after changed inputs; no runtime propagation or automatic state mutation.

For confirmed stateful mechanics, use the bounded journal in `skills/PROGRAMMABLE_MECHANICS.md` and `simulate_actions` / `verify_checkpoint` in the existing composer. Review confirmed events and one state authority; simulation is local and not a native commit.

## Advanced state simulation
Use `skills/ADVANCED_STATE.md` for confirmed-event expected-state design, atomic transactions, timelines, quests, graph travel, seeded draws and checkpoint reconstruction. Optional authoring helper `advanced_state.py`; native deployment is separate and must use existing platform-specific evidence and lifecycle gates.


## Dynamic confirmed-event simulation
Use `skills/DYNAMIC_STATE.md` and optional `dynamic_state.py` for recurring state, bounded movement, derived statistics, atomic resource production/transfer, alternative quest outcomes and source-bound branch/projection. This is authoring-side only; preserve the existing native routes and gates. 

## Confirmed STscript checkpoint transitions
For a reviewed fixed confirmed-action journal with explicit manual execution, consult `skills/CONFIRMED_TRANSITION.md` and optional `confirmed_transition.build`. Single local receipt owner; no native calculation, auto-activation or authenticated state. Keep pure-prose and existing numeric routes as appropriate.
