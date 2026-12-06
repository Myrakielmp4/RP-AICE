# Optional host-side checks — not required from creator

# TSAICE 0.2.0-alpha — Tavern Studio

Tavern Studio supports original PNG and JSON character cards, independent world books, presets and local GGUF models. Import preview offers rename, overwrite or skip on duplicate names; encrypted cards may need a password. Review model backend and world bindings independently. This tool builds bounded text-only V2 cards and minimal World Info JSON candidates. No encryption bypass, native backup generation or automatic overwrite.

```sh
python tool.py build templates/card-fields.json --output card.json
python tool.py audit card.json
python tool.py compare card.json reexport.json
python tool.py scorecard templates/scorecard.json
python -m unittest discover -s tests -v
```
Replace placeholders. The scorecard applies reviewed evidence, not automatic semantic judgment. For conversions use Bridge 0.26.0-alpha target `tavernstudio`. No automated publishing or runtime execution.

## 0.2.0-alpha — platform workflows

Run `python tool.py COMMAND templates/COMMAND.json` for each example below; `--output FILE` creates a new file only (no overwrite). Reports are local; only `build-world` constructs an interchange JSON candidate.

| Command | Function |
|---|---|
| `build-world` | Minimal World Info construction |
| `audit-world` | Entry validation, duplicate triggers/content, unsupported control inventory |
| `probe-world` | Explicit literal matching hypothesis, enabled state and binding |
| `compare-observed` | Expected vs observed activation IDs |
| `audit-preset` | Chat/global preset selection, prompt order and context budget |
| `fingerprint-asset` | Comparable definition fingerprint independent of display name |
| `plan-migration` | Conflict-safe, dependency-aware import worksheet |
| `reconcile-import` | Compare complete observed definition inventory against reviewed plan |

See `references/STUDIO_PROFILE.md` for exact scope and assumptions. For migration, generate comparable definition fingerprints, keep raw sources and a verified backup, decide collisions explicitly, import manually, rebind resources, compare observed exports and test in chat. Never include API keys, passwords, private payloads in reports. `python tests/bridge_integration.py /path/to/RP-AICE-Bridge` runs the CLI integration against Bridge 0.26.0-alpha. Local input cap 8 MiB; compare historical command's second file is unchanged.


## Previous technical routing
# Routing
Create: templates/card-fields.json + build. Review: audit, semantic evidence and scorecard. Optimize: preserve originals, revise, compare, re-audit and compare same score scope. Native acceptance: import manually in test account, inspect greeting variants, re-export, compare and record actual version and differences. Foreign sources: Bridge only.



For creation QA, review, optimization and maintenance, apply `rules/EVIDENCE_REVIEW.md` and `references/EVIDENCE_CHECKLIST.json` for the relevant content kind. Manual conversation is the primary workflow. Record actual evidence and missing checks; no required extra deliverables. Optional host-only commands: `python tool.py review-checklist bot` and `python tool.py evidence-review templates/evidence-review.request.json`.

## Source-bound canon record
`python tool.py canon-review templates/canon-review.request.json` checks an explicitly supplied editorial record. It reports source/destination hashes, quoted evidence, coverage and unresolved placements. It does not evaluate meaning, verify source authenticity or native execution, or change content. The creator does not need to run it; use the manual equivalent.
