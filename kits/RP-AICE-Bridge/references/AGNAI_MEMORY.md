# Agnai Chat: bounded memory authoring handoff (0.26.0-alpha)

**P0 override:** `accepted_losses` is a candidate-only diagnostic acknowledgement, not approval of data loss, equivalence, publication or replacement. Apply `skills/INFORMATION_CONSERVATION.md` to the complete original and actual delivered resource set. A retained-only source row cannot satisfy effective retention.


The contract shared verbatim with AGAICE covers `kind: memory`, `name`, `description`, `entries` with `name`, `entry`, `keywords`, `enabled`, `priority`, `weight` and optional comment. This is a source-shaped editor candidate without account identifiers, not a certified standalone backup/import. The V2 character-card relay is an exact bounded standard card including optional simple `character_book`. Use AGAICE to author and test, Bridge to transfer.

## Evidence
- https://agnai.guide/docs/memory/memory-books.html (depth, glob keys, priority, weight, browser history loading)
- https://github.com/agnaistic/agnai/blob/dev/common/memory.ts (public dev snapshot retrieved 2026-11-27; runtime reads enabled, keys, content, priority, weight; V2 mapping; other fields may be retained but not interpreted)
- https://agnai.guide/docs/creating-a-character/ (character-scoped vs chat memory and group macros)

## Procedure
1. `python bridge.py plan-agnai-memory templates/agnai-memory.request.json --output plan.json`.
2. Review every loss path, actual matching behavior, scope, classification and publication metadata. Keep source. Do not equate constant activation with a wildcard: `*` still requires a matching history line and sufficient budget.
3. Copy the original request, set `reviewed` and `classification_reviewed` to true only after review, add `source_sha256` and `candidate_sha256` from the plan, and set `accepted_losses` to the exact list of loss paths. Build with `python bridge.py build-agnai-memory approved.json --output memory.json`. This filename and the diagnostic acknowledgement do not imply release approval; known material loss blocks replacement and a complete conversion claim.
4. Use `python tool.py build-memory memory.json` in AGAICE and attach book to the proper context; test memory using measured token counts after macro expansion including newline. Import/re-export test on actual Agnai still required.

`source_format`: `ccv2-book`, `ccv3-book`, `agnai-memory` (exact relay), `ccv2-card` (exact limited relay). V3 is a standalone book source only. V2 card with simple embedded book is supported via separate route, not by broadening the existing text-only portable route. `priority` missing defaults to 100 per public conversion code; `insertion_order` maps to weight. Global settings, entry IDs and placement can be reported losses for standalone book migration. Active recursion, constant, selective, case-sensitive, regex or opaque extensions are refused; foreign keys containing `*`/`?` are blocked to prevent changed meaning. Local keyword subset and size limits are authoring safeguards, not native limits. Native memory sources with known glob syntax are accepted unchanged. No native execution, remote data, or asset migration.
