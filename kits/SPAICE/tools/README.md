# Optional host-side helpers
Python 3.10+ standard library only. Run from toolkit root if host supports execution. `python spaice.py version`, `python spaice.py inspect file.json [--tags current_enum.json]`, `python spaice.py scorecard input.json`, `context-budget`, `overlap`, `trace-audit`, `compare-traces`, `dialogue-review` use JSON inputs. `scorecard` and `context-budget` take keyword arguments as a JSON object; `overlap` takes a name-to-backup mapping. `inspect` returns heuristic warnings separately from structural blockers. Optional current enum is a list of verified tag slugs. No supplied content is executed. `python -m unittest discover -s tools/tests -v` runs local regression tests. No API, live chat or native import calls. These files are part of the development toolkit, not deployed content.

`inspect` recognizes full Playbook JSON and definition-only JSON. It checks observed nested rules/conditions/actions, variable references and literal types, local chapter/manifest integrity, nullable templates and reported limits. It counts run_code actions conservatively; unknown forms warn, no Luau execution, YAML parsing, LLM counts or remote verification. See references/PLAYBOOK_NATIVE_EXPORT.md.

`lint-chapter` accepts a JSON string (chapter Markdown); `review-memory` accepts {"mode":"A","entries":[{"layer":"fact","state":"ACTIVE","action":"KEEP"}]}. Editorial review only, not a native schema.

`build-saucepan request.json [--payload-out new.json]` requires explicitly reviewed Saucepan drafts and target metadata, returns a private candidate and local audit. Exit 1 if blocked; no overwrite, no native verification. See `references/NATIVE_BUILDER.md` and `templates/builder/`. No foreign format adapters are included.

`playbook-probes request.json` generates 14 isolated experiments and expected outcomes (12 payloads without a supplied book, 14 with a real single-chapter manifest). It never executes code, publishes, or certifies runtime.

`publication-render request.json` formats Collection, Post and Prompt manual editor fields; no native payload. `ure-pack options.json` returns separate build requests and editor plan; optional `attached_lorebook` must be a matching native backup, locally checked only. No runtime execution.

`audit-archives` uses explicit archive/member manifests and reads only listed JSON members (16 MiB per-member audit guard, not a Saucepan limit). `plan-candidate` creates unreviewed hash-bound edits only from explicit lock policy and tag mapping. Never writes the candidate. Optional simulation in corpus audit has no import guarantee.

`mechanics-catalog` lists eight optional modules; `mechanics-compose templates/mechanics/compose.request.json` returns plan and unreviewed draft requests. `recipe-list` / `recipe-read reputation` expose three separate declarative designs. `simulate-plan templates/validation/simulation.request.json` gives state/phase snapshots; unknown operations skipped and marked incomplete. `luau-review templates/validation/luau.request.json`, `luau-review-playbook native.json` are lexical checks, never execute. `template-list` / `template-read companions/single.draft.json` are allowlisted packaged reads; `findings-delta` expects before/after lists with file/rule/location/severity/message.

Use `plan-dependencies` and `plan-test` for Playbook dependency review and repeatable local scenario assertions. `simulate-plan` accepts explicitly supplied script/LLM outcomes within declared bounds and write allowlists; never treat supplied fixtures as native execution or semantic truth. See `references/PLAYBOOK_TESTING.md`.

`memory-prepare`, `memory-apply`, `memory-project` process local reviewed memory requests; `clock-pack` generates an optional Playbook/lorebook pair and `clock-step` computes the Python reference updates. No supplied Lua or LLM execution.

`lore-inventory`, `lore-preview`, `lore-test`: local approximate chunks/lexical retrieval diagnostics with optional state-based gating, whole-chunk byte budgets and explicit assertions. See `references/SEMANTIC_RETRIEVAL_QA.md`. Not native semantic retrieval.

`game-domain-pack calendar|dice|inventory`, `game-domain-step file.json`, `game-save-portfolio` generate independent deterministic plans, local steps and a reviewed-candidate request portfolio. `python tools/verify_game_domains.py` compares original generated Lua against Python in texlua. No source code execution or native runtime.

`catalog-review`, `catalog-available`, `catalog-quote` are local planning and validation only. Generated scripts can be compared to a reference implementation using synthetic fixtures.

Optional `progression` threshold arrays for `roster-pack`, `roster-step`, `roster-status` are documented in `references/ROSTER_AND_MODULES.md`. `python tools/verify_roster_lua.py` exercises both legacy and progression profiles locally.

Optional `advancement` on progression profiles: see `templates/roster/workshop-advancement.request.json`; `roster-status` derives stages, skills and available direct-child evolutions. Parity verifier includes two advancement profiles.

Team-enabled rosters: `templates/roster/workshop-teams.request.json`, same `roster-pack`, `roster-step`, `roster-status` commands. The Lua parity suite includes standalone teams, advanced teams and maximum-width advanced teams.

For substantive reviews, apply `rules/EVIDENCE_REVIEW.md` (manual or optional `review-checklist KIND` / `evidence-review worksheet.json`). Derive coverage from actual evidence; retain unresolved issues and flag feature changes before comparing. Keep original scorecard weights and native boundaries.
