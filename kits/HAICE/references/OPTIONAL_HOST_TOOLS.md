# Optional host-side checks — not required from creator

# HAICE 0.2.0-alpha
Native authoring, review, scoring and maintenance for HammerAI. Text-only V2 profile.

```sh
python tool.py build templates/card-fields.json --output card.json
python tool.py audit card.json
python tool.py compare card.json reexport.json
python tool.py scorecard templates/scorecard.json
python -m unittest discover -s tests -v
```
Replace placeholders before use. `build` validates shape, not semantics. No automatic import, publication, lorebook conversion or scripts. Keep originals. Bridge handles transfers.

## 0.2.0-alpha: HammerAI-specific review and model planning
The eleven commands below accept JSON requests, with example requests under `templates/`. `--output` writes exclusively; `test-lore` returns 2 if expectations fail. All outputs have `native_verified:false`.

| Command | Purpose |
|---|---|
| audit-lore | Trigger overlap, duplicate values and length diagnostics |
| simulate-lore | Last two messages per role, literal nonrecursive activation |
| compare-lore | Probe activation changes, complete added/removed/changed IDs and relative shared-entry order |
| test-lore | Positive/negative regression corpus |
| compare-observed | Compare with supplied native activation observations |
| audit-bundle | Card/lore duplication, opening and macro inventory |
| context-budget | Measured prompt/history budget projection |
| plan-model | Resource estimate including KV cache and unified memory |
| audit-settings | Explicit override and sampler validation |
| plan-editor | Manual editor worksheet, private data isolation |
| reconcile-import | Compare expected and observed import fields |

Example: `python tool.py simulate-lore templates/simulate-lore.request.json`. Run all tests with `python -m unittest discover -s tests -v`. Read `references/HAMMER_MODEL.md` for sources, exact supported scope and local assumptions. Native lore JSON schema is not asserted. Bridge 0.26.0-alpha text-only V2 `hammerai` route tested unchanged.


## Previous technical routing
# Routing
Create: templates/card-fields.json + build. Review: audit, semantic evidence and scorecard. Optimize: preserve originals, revise, compare, re-audit and compare same score scope. Native acceptance: import manually in test account, inspect greeting variants, re-export, compare and record actual version and differences. Foreign sources: Bridge only.
HammerAI-specific route: read references/HAMMER_MODEL.md; audit-bundle, simulate-lore, test-lore, compare-lore, context-budget, plan-model, audit-settings, plan-editor and reconcile-import as appropriate. Never treat a worksheet as a native export or a local test as native verification. Model resource estimates require actual parameters and measured costs. Bridge alone handles foreign conversion.


Optional host-only: `python tool.py review-checklist bot` or `python tool.py evidence-review templates/evidence-review.request.json`. No installation or execution required to use the conversational workflow.

## Source-bound canon record
`python tool.py canon-review templates/canon-review.request.json` checks an explicitly supplied editorial record. It reports source/destination hashes, quoted evidence, coverage and unresolved placements. It does not evaluate meaning, verify source authenticity or native execution, or change content. The creator does not need to run it; use the manual equivalent.
