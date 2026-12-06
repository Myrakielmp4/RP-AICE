# Optional host-side verification
The hosting LLM can use the Python standard-library analyzers in JAICE_CORE and the Node simulator if its environment supports them. These are not user installation requirements. `python jaice.py specs` lists active tool names and arguments. `python jaice.py --workspace CONTENT call TOOL '{"path":"file.js"}'` invokes a check on supplied content. The workspace is simply the location of files under review; no staging folders or registry of content is required. Prefer direct in-memory review when possible.

Use `inspect`, `scan`, `health`, `clones`, `js_scope`, `js_quality`, `js_architecture`, `context_coupling`, `resource_overlap`, `hybrid_audit`, `trace_audit`, `dialogue_guard`, `canon_matrix`, `opening_matrix`, `memory_trace`, `janitor_review`, `tag_report`, `policy_report`, `gate`, `avatar_status`, `templates` as appropriate. `simulate`, `stress`, `ure_matrix` are local hypothesis checks on trusted scripts only; Node vm is not a security boundary. Use `replace`, `fix`, `write`, `rollback` only when editing supplied working files is appropriate; preserve the original content and compare SHA before replacement. Local diagnostics are not the overall score; apply the active rubric.

Development checks: `python jaice.py doctor`, `python jaice.py benchmark`, `python jaice.py reference-parity`, `python jaice.py template-crash`, `python -m unittest discover -s tools/tests`. These do not certify native platform behavior.

## Review arithmetic
These tools accept structured evidence directly; no workspace files are required. See `rules/SCORING.md` and `rules/DEPLOYMENT.md` for full semantics.

- `scorecard`: `{"kind":"script","coverage":{"function":"full","context":"partial"},"issues":[{"id":"world:trigger","dimension":"function","severity":"major","status":"open","evidence":"Trigger matches unrelated words"}],"scope":"world-engine"}`. Include a prior result as `previous` when comparing the same scope.
- `context_budget`: `{"fixed":{"bot":1500,"persona":500,"overhead":200,"history":5000,"reserve":500},"resources":[{"id":"world","low":0,"typical":500,"worst":1000},{"id":"universal","low":0,"typical":300,"worst":800}],"basis":"estimate"}`. This illustrative case has 500 tokens of typical headroom and a 500-token worst-case overflow.

No native Janitor.AI testing is required for this development workflow; report the limitations of static and local evidence honestly.

## Resource overlap
`resource_overlap` accepts `{"bot":"bot.json","scripts":["world.js"],"lorebooks":["world.json"]}`. It compares explicit prompt fields, embedded/standalone lore entries and statically identifiable simple string assignments to scenario/personality. It reports repeated case-sensitive whitespace-normalized paragraphs of at least 80 characters and 12 words, and identical primary keys shared across separate lorebooks. `janitor_review` accepts the same optional `lorebooks` list. Locations refer to field text or script literal source lines. It cannot resolve general JavaScript expressions, all matching modes, semantic paraphrases or actual token savings. Groups and source locations may be truncated for display; counts are for the examined scope. Do not automatically delete a candidate.

## Complete local resource gate
`gate` accepts `{"bot":"bot.json","scripts":["world.js"],"lorebooks":["world.json"],"mode":"draft","simulate":false}`. Declared script paths are also included. Standalone lorebooks are checked for JSON syntax, recognized entry structure, reported diagnostics and the 400,000-byte working ceiling. Unsupported structures or inaccessible required files are unresolved local gate blockers, not proof of native incompatibility. Set `simulate:true` only when the scripts are trusted. `janitor_review` forwards the same resource scope into its local and prepublication gates. Complete semantic review and evidence-based scoring remain the LLM's responsibility.

## Beta simulation evidence
Each simulated turn reports `scenario`, `scenario_bytes`, `personality` and `personality_bytes`. With `persist:true`, both writable fields carry over; with `persist:false`, both reset to their initial values before the next turn. These are two local hypotheses, not native behavior claims. An execution exception is a blocking `SIM_RUNTIME_ERROR`. Successful execution is not proof of correct state transitions: assert expected values, preservation, absence of duplicated capsules, and cleanup independently.
