# Creator policy — JanitorAI ↔ Saucepan, 2026-11-25

## Information conservation (mandatory)
Apply `skills/INFORMATION_CONSERVATION.md` before and after every optimization, conversion, rebuild or substantive revision. Compare the complete baseline and complete destination resources. No unique source information may disappear; a reformulation or relocation must preserve meaning and effective availability. An archive alone is not equivalent to active retention. Unmapped or lost source information blocks replacement; unknowns remain provisional. A lower-level build or score is never sufficient.


| JanitorAI | Saucepan | Migration |
|---|---|---|
| Bot | Companion | Reorganize identity, personality, scenario, openings, examples and public presentation in native fields. |
| Lorebooks and JavaScript scripts | Lorebooks and Playbooks | Separate knowledge, semantic cues, state, rules, Luau and LLM evaluations. Manual redesign required for mechanics; not transpilation. |
| Custom tags, max 10 including universe tag | Strict taxonomy, 20 ordinary tags + CW | Preserve warning meaning; explicitly map aliases and CW classification; unresolved/overflow tags are reported. CW allowance is creator guidance, category and server cap not independently verified. |
| Universe tag | Collection | Do not reserve a tag for the universe on Saucepan. Prepare Collection as editor text, not import JSON. Reverse direction reserves one of ten slots. |
| Weight-limited lorebooks | No known equivalent weight limit | Merge compatible reviewed chapters by scope and preserve access/retrieval semantics; context is not unlimited. Reverse split by actual target byte limit, not an invented threshold. |
| Announcement in a bot bio | Dedicated Post | Preserve title and body, explicitly select publication kind; never infer from name. |

Budget planning for Playbooks uses previously documented community guidance (15 variables, 15 rules including scripts and LLM rules, 3 scripts, 3 LLM rules, 4 attached lorebooks). `plan-migration` accepts additive estimates; packs that exceed a single budget are partitioned by first-fit as legacy unclassified budget groups (`alternative_groups` retained for API compatibility), not a deployment plan. A module exceeding the entire budget is unallocated. Review dependencies, merge compatible state/writers, reduce redundant rules, use semantic lore where appropriate, and test actual behavior. Creator observation 2026-11-25: multiple Playbooks isolate their data and functions. Explicit specialization in `mechanics-plan` is preferred; direct dependencies must remain within one domain. Native activation and scheduling remain unverified. Never treat group count as proof of equivalent runtime.

`merge-lore` accepts reviewed normalized chapter drafts only. No deduplication by title or body; record original book/index/id and target index. Resolve gates, visibility and book-level metadata separately; regenerate or explicitly assign local IDs at build time and rebind references. It does not migrate native backups directly. No source changes or live verification.

0.3 implements the reviewed reverse workflow and explicit-budget partitioning; see `REVERSE_JANITOR.md`. Reviewed editor fields and Tavern interchange are not native Janitor restore; no script conversion or trigger equivalence is assumed.

Creator clarification (2026-11-25): Saucepan permits unlimited Playbooks per chat according to the creator; local state/functions remain isolated. Persistent editor types are text, number and boolean; durable objects/arrays via Luau are unverified. Additional LLM rules require paid usage; prefer deterministic logic/Luau where equivalent, explicitly disclose recurring cost and obtain approval for paid tests. Main-model visibility, cross-Playbook context, scheduling and rollback remain unconfirmed. Do not treat these observations as independent server verification. Do not reduce independent domains merely to minimize Playbook count.
