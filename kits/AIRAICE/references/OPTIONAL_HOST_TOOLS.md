# Optional host-side checks — not required from creator

# AIRAICE 0.1.0-alpha — AI Revival

AI Revival imports Tavern V1–V3 PNG or JSON as a persona. The compiled system message has a documented storage limit of 140000 characters, with only the first 4000 sent on Free and each greeting to 4000; lorebooks, group-only greetings, extra assets and CHARX are not imported. Macro substitution and model selection require review. Local checks conservatively limit individual greetings to 4000 UTF-16 units and combined source text to 30000 units; these do not simulate prompt compilation or guarantee no truncation. No automatic publication.

```sh
python tool.py build templates/card-fields.json --output card.json
python tool.py audit card.json
python tool.py compare card.json reexport.json
python tool.py scorecard templates/scorecard.json
python -m unittest discover -s tests -v
```
Replace placeholders. The scorecard applies reviewed evidence, not automatic semantic judgment. For conversions use Bridge 0.21.0-alpha target `airevival`. No automated publishing or runtime execution.


## Previous technical routing
# Routing
Create: templates/card-fields.json + build. Review: audit, semantic evidence and scorecard. Optimize: preserve originals, revise, compare, re-audit and compare same score scope. Native acceptance: import manually in test account, inspect greeting variants, re-export, compare and record actual version and differences. Foreign sources: Bridge only.



For creation QA, review, optimization and maintenance, apply `rules/EVIDENCE_REVIEW.md` and `references/EVIDENCE_CHECKLIST.json` for the relevant content kind. Manual conversation is the primary workflow. Record actual evidence and missing checks; no required extra deliverables. Optional host-only commands: `python tool.py review-checklist bot` and `python tool.py evidence-review templates/evidence-review.request.json`.

## Source-bound canon record
`python tool.py canon-review templates/canon-review.request.json` checks an explicitly supplied editorial record. It reports source/destination hashes, quoted evidence, coverage and unresolved placements. It does not evaluate meaning, verify source authenticity or native execution, or change content. The creator does not need to run it; use the manual equivalent.
