# Evidence-led review — SPAICE 0.53.0-alpha

## Source-bound diagnosis and repair review

For each meaningful finding, identify the actual resource/field and revision, quote the shortest sufficient passage (or identify the precise structured value, asset, or observed test), explain the expected versus actual behavior, the applicable rule and scope, and why this is a defect rather than an intentional choice. Distinguish observed symptom, confirmed root cause, and competing hypotheses. Group symptoms only when the same cause is demonstrated; do not merge different actors, branches, activation scopes or defects merely because their wording is similar. Do not invent missing facts, platform capabilities, test runs, quotes or file locations. A missing source remains unknown. Review each content type using its existing local checklist and applicable constraints: for characters/personas/scenarios, identity, agency, voice and opening-specific continuity; for lore/world resources, facts, scope, positive and negative triggers and dependencies; for scripts/Playbooks, actual native contract, boundary cases and persistent state; for images/public copy, intended presentation and fidelity. Do not demand unsupported features or gratuitous mechanics.

For an optimization/repair, preserve the unabridged baseline. Recheck the actual complete delivered candidate against the original evidence, affected resources, negative cases and conservation gate. If only a symptom was edited, the cause remains open. A different note or revision label does not prove a fix. An unchanged causal quotation with a changed dependent field can be a legitimate dependency repair, but needs an explicit dependency or behavior recheck, not automatic improvement credit. Recheck other affected openings, consumers and branches. Separate local/static, simulated, native observed and editorial evidence. Compare only equivalent score scopes. Present the concrete findings, prioritized corrections, actual changed content and unresolved items; no mandatory report file or command.

Optional existing `evidence_review` worksheet extension: `source_snapshot: {fields: {stable_field_id: exact_text}, sha256: digest(fields)}` uses the existing editorial revision canonical digest. An active textual issue uses `witnesses: [{field,start,end,quote}]`, a fixed issue `resolution_witnesses` pointing to the actual candidate, with zero-based Unicode code-point offsets and exclusive end. The previous worksheet carries the original witnesses. Invalid spans/digests and witnesses without snapshots are rejected. Missing, mixed legacy/snapshot, unpaired fixed or unchanged causal-quotation evidence suppresses the global declared-review score and comparable progress where applicable. Previously fixed issues without their original active witness require a separate historical review; do not manufacture one. Snapshot mode is for supplied textual evidence, not proof of actual complete source inventory, meaning, native behavior, correctness, policy or free eligibility. Nontext findings and external observations require the appropriate existing evidence route and manual review. Legacy worksheets remain declared reviewer notes, not source verification. Exact matching is not semantic validation, nor permission to replace a source. The creator need not provide this internal worksheet: perform equivalent manual checks in chat if the host lacks code execution. No new native schemas, runtime, paid prerequisite or annex.

Worked synthetic case: original greeting `You agree to leave.` overrides the player's decision. Candidate `Will you leave?` leaves the decision open. Recheck the scenario and all other openings; do not declare the bot globally fixed from this sentence alone. Changing only the public bio while the original greeting is unchanged cannot establish repair of that greeting. A source excerpt whose offsets do not match the actual field is invalid evidence, even if the quote sounds plausible.


## Evidence-qualified scoring — mandatory reporting

A score is a quality diagnostic, not release approval. Retain the existing local rubric, weights, penalties and historical arithmetic. A weighted mean over reviewed dimensions alone is a **partial review score**, not an overall grade. Display the strict score with its scope, full/partial/unknown dimensions, full reviewed weight, unresolved checks and issues. Do not rank, advertise or present a partial 100 as a complete score. No evidence means unscored. Never penalize missing evidence as a confirmed defect, nor count unknowns as passes. Only show a global declared-review score when every applicable dimension is fully reviewed and no unverified or unsupported fixed finding remains. The optional calculator exposes `score_scope`, `global_review_score` (null when incomplete), `unsubstantiated_fixed_ids` and unchanged legacy raw/strict/lenient arithmetic. A confirmed blocker remains a blocker at any coverage. Even a complete declared review is not proof of actual inspection, native execution, policy/free readiness, conservation or publishability.

Use the evidence checklist for substantive reviews. Mark an issue fixed only after a real recheck of the changed artifact, with location and resolution evidence, even on the first review. Compare the same revision scope, kind, rubric, feature inventory and actual checks/basis/exclusions; changed check attribution is not proof of repair. Exclude dimensions containing unverified findings or unsupported fixes on either side from comparable deltas; no global delta unless both reviews are complete and equivalent. Explain changes of coverage separately from quality. Apply exactly the same rules manually if the LLM cannot execute code. Do not require a separate worksheet or installation. Deliver requested corrected or created content and explain remaining issues in the conversation. Bridge compares conversion fidelity, not independent destination quality grades.

Example: a bot with only fully reviewed intent (weight 20) and no confirmed findings has a partial strict score of 100/100, full coverage 20%, no global score. A complete declared review with a confirmed blocker keeps the strict cap of 59; a passing syntax test never certifies story behavior.


Use this method directly in chat for substantive reviews; the optional host calculator never replaces the reviewer. No extra user files, commands or installation are required. The existing weights and penalties in SCORING.md remain authoritative. Review the supplied revision, not an imagined future correction.

1. Identify artifact kind, stable scope, revision and agreed features (stable IDs). List unavailable inputs and distinguish agreed canon, unknowns and proposals.
2. Select the corresponding checklist below. Use the complete applicable common checklist plus the kind-specific checks. Read the relevant authoring skills and native contracts. Record an actual location, observation and evidence basis for each reviewed check, including checks with no defect. An absent observation is unknown, not a pass. Optional checks may be not applicable only with a specific reason. Do not equate reviewing an assumption with validating the assumption.
3. Record each distinct confirmed defect once in its primary dimension with stable ID, linked check ID, severity, status, evidence, location, correction. Record uncertain issues separately as unverified. A confirmed defect requires a reviewed check. Preserve prior open/accepted/deferred findings until explicitly fixed with resolution evidence. Reassessment of severity or dimension requires evidence. Compare the same kind, scope, feature inventory, evidence basis and coverage; report changed features even if intentional. Do not present an omitted feature as a repair.
4. Determine coverage per dimension: full if all applicable checks reviewed, partial if some reviewed, unknown otherwise. Ignore dimensions with zero weight. Apply SCORING.md, report raw/strict, reviewed/full coverage, unresolved debt, priority corrections and the limits of evidence. A provisional 100 is not perfection. No evidence means unscored. Review removed required features as intent defects; do not assume every removed feature was required.
5. In a revision, recheck affected behavior and regressions, keep comparable scope, and rerun the same checks. Compare only equivalent full dimensions as permitted by the scorecard. If feature inventory, check status, basis or exclusion reason changes, do not report an overall delta; establish a comparable baseline first.

Evidence basis: `editorial` (read actual content), `source_documented` (dated source with limits), `native_export` (observed export shape only), `local_test` (actual local execution), `simulated` (explicit assumptions/fixtures), `native_observed` (actual platform observation). These labels are declarations, not authentication. Use `rules/NATIVE_ACCEPTANCE.md` or the referenced native-acceptance workflow where relevant for snapshot-bound observation; never infer import or runtime certification from a review. For a check with mixed evidence, record all observations and use a conservative basis; separate evidence that would change the conclusion. No paid Playbook experiments without explicit authorization.

## Optional host tools

`python spaice.py review-checklist KIND` returns the applicable check IDs, dimensions, questions and optional flags. `python spaice.py evidence-review worksheet.json` accepts `{"plan": {...}, "previous": {...}}` (previous optional, exact preceding worksheet). `templates/maintenance/evidence-review.request.json` is a synthetic illustration, not required input or native data. The helper calculates coverage and uses the existing scorecard; it does not inspect content, execute Playbooks or prove reviewer assertions.

## Manual checklist

The tables below are generated from the same registry as the optional helper. Use the applicable subset for each kind, not all kinds indiscriminately.

### companion

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `context.relevance` | Review information placement, relevance and avoidable duplication. | No |
| `context.budget` | Review actual or estimated context cost, distinguishing unknown quantities. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.agency` | Review every opener and example for player agency; distinguish an agreed premise from imposed responses. | No |
| `function.behavior` | Review conditional traits, voice, plausible knowledge, initiative, relationships and consequences across ordinary and stressful scenes. | No |
| `function.group` | Review speaker selection, role separation and knowledge boundaries in configured group chats; do not assume Playbook support. | Yes |
| `context.prompt_stack` | Review core instructions, scenario variants, attached lore, memory and model-facing versus public fields. | No |
| `presentation.voice` | Review dialogue and narrative craft across greeting variants and public copy. | No |

### playbook

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `context.relevance` | Review information placement, relevance and avoidable duplication. | No |
| `context.budget` | Review actual or estimated context cost, distinguishing unknown quantities. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.rules` | Review event phases, triggers, conditions, ordered actions, failure handling and chapter-gate polarity against observed contracts. | No |
| `function.state` | Review variable types, ownership, initialization, bounds, transitions, reset/retry behavior and save/restore assumptions. | No |
| `function.cost` | Review extra paid LLM rules, explicit permission, write allowlists and failure fallback; prefer deterministic rules or Luau when sufficient. | No |
| `function.runtime` | Review observed editor/native shapes separately from simulated outcomes and unknown execution; never infer persistent tables or rollback. | No |
| `function.transitions` | Review boundary cases, competing writes, cancellation, repeat and invalid action behavior. | No |
| `context.injection` | Review state visibility, chapter selection and injected text independently of stored state. | No |
| `maintenance.execution` | Review isolated Playbook ownership, local versus native Luau evidence, dependencies and unknown editor syntax. | No |

### collection

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.references` | Review intended membership, access, referenced resources and ordering where applicable; distinguish manually entered fields from unverified imports. | No |
| `maintenance.membership` | Review stable links, missing members and avoidable duplication. | No |
| `presentation.navigation` | Review descriptions, discovery, visual hierarchy and intended audience. | No |

### lorebook

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `context.relevance` | Review information placement, relevance and avoidable duplication. | No |
| `context.budget` | Review actual or estimated context cost, distinguishing unknown quantities. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.retrieval` | Review chapter granularity, semantic cues, eligibility gates and positive/negative retrieval observations separately from lexical proxies. | No |
| `function.interpretation` | Review whether retrieved facts produce intended behavior without leaking secrets; distinguish model interpretation from retrieval. | No |
| `function.consistency` | Review chapter scope, contradictory claims, provenance and character knowledge boundaries. | No |
| `context.chapters` | Review chapter size, irrelevant activation, overlap and injected versus stored content. | No |
| `maintenance.binding` | Review book/chapter IDs, references and gate targets without inventing existing remote identities. | No |

### avatar

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `intent.fidelity` | Review fidelity to approved identity, canon and style. | No |
| `presentation.composition` | Review composition, legibility, anatomy and visual consistency. | No |
| `presentation.media` | Review image quality and actual delivered format at intended display size. | No |

### resource_set

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `context.relevance` | Review information placement, relevance and avoidable duplication. | No |
| `context.budget` | Review actual or estimated context cost, distinguishing unknown quantities. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.integration` | Review integration, conflicting rules, duplicate authority and dependencies across selected resources. | No |
| `function.ownership` | Review single authoritative owner of changing facts; do not assume cross-Playbook reads, writes, calls or ordering. | No |
| `function.agency` | Review player agency across companion, lore, prompts and Playbook mechanics. | No |
| `function.progression` | Review configured narrative and state mechanics across retries, branches and transitions. | Yes |
| `context.aggregate` | Review combined injection scenarios, eligible chapters, memory and state accounting; separate budget estimates from measurements. | No |
| `maintenance.dependencies` | Review actual resource/chapter references, shared lore, compatible variants and identity preservation. | No |

### post

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.claims` | Review accuracy of claims, linked resources, disclosures and intended reader action. | No |
| `presentation.copy` | Review complete public copy, formatting and audience fit; distinguish preview from actual rendering. | No |

### prompt

| Check ID | Review question | Optional |
|---|---|---|
| `compliance.format` | Review the target representation and observed field contract; distinguish local and native evidence. | No |
| `compliance.limits` | Review applicable limits and unknowns using dated evidence; avoid foreign limits. | No |
| `intent.canon` | Check established canon, author intent and intended audience against the artifact. | No |
| `intent.features` | Check the agreed feature inventory and distinguish omissions from optional choices. | No |
| `context.relevance` | Review information placement, relevance and avoidable duplication. | No |
| `context.budget` | Review actual or estimated context cost, distinguishing unknown quantities. | No |
| `maintenance.integrity` | Check stable identities, retained data and maintenance burden. | No |
| `maintenance.links` | Review external dependencies, optional services and references if used. | Yes |
| `presentation.clarity` | Review clarity, readability and intended tone, without penalizing stylistic preferences. | No |
| `function.instructions` | Review unambiguous actionable instructions, priority, conflicting constraints and representative expected outcomes. | No |
| `function.agency` | Review whether model-facing instructions preserve the player agency agreed for the scenario. | No |
| `context.instruction_budget` | Review repetition, conditional activation and model-facing context cost. | No |
| `presentation.usability` | Review copy-ready wording and task clarity. | No |


For content-type applicability and severity anchors, use `SCORING.md` (Content-type calibration). Required behavior review includes natural narrative progression and consequences even when optional configured mechanics are excluded. Review absence of state or paid-rule dependencies where relevant; absence alone is not a defect. Document why exclusions match the agreed inventory; unknown is not an exclusion. Do not compare older reviews until the actual clarified criteria have been checked on both revisions.
