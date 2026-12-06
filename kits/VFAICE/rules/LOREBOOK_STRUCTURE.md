# Native lorebook structural maintenance

Use this workflow for explicit additions, removals and reordering in a **single existing vflip_lorebook_v1 export**. This is maintenance, not foreign conversion (Bridge), semantic deduplication, or an import service. Keep the original independently. Preserve activation, retrieval, code, canon and unknown metadata unless separately authorized. Review changes in context with `rules/LOREBOOK_WORKFLOW.md`, `rules/SCRIPT_WORKFLOW.md` and the collection audit.

## Layout contract

- Internal plan schema `vfaice.lorebook-structure/v1`, with `source_sha256` from `native-fingerprint`, a complete `layout`, explicit `remove` array, and explicit `reindex` array.
- `layout` contains either `{ "keep": ORIGINAL_INDEX }` or `{ "add": ENTRY_OBJECT }`. Original indices are zero-based, bound to the exact canonical source fingerprint. Every original must occur exactly once in `keep` or in `remove`; omission, duplicate index, negative index and ambiguous operations block the entire candidate. `remove` does not delete the original file.
- New entries provide the observed common fields (title, content, activation, keys, probability, minMessages, priority, revealMinCloseness, enabled); new Write entries may include observed advanced settings. New Script entries use `contentKind: "script"`, `scriptSource` and empty `content`. Supply no `position` on additions. The local authoring policy uses observed `auto` and `constant` values; historical enum variants may be retained, not newly invented. No unknown new properties or IDs. Existing unknown properties remain untouched; an unrecognized entry kind blocks this particular workflow.
- The supplied mixed export uses `position` 0–4 separately for Write and Script. The local policy reindexes only the kinds whose internal sequence changes, with explicit `reindex: ["write"]`, `["script"]` or both as appropriate. Reindexing assigns consecutive zero-based positions to that kind, leaving all other fields and the other kind's positions intact. Missing or unsupported positions on retained entries of an affected kind block the plan rather than silently normalizing. Global mixed-array order follows the plan; reordering across kinds alone does not renumber. This is an observed representation plus a conservative authoring choice, not proof of editor or engine ordering semantics.
- Retained entries are copied as full JSON objects. Root metadata is copied as full JSON. A report lists source/candidate indices, before/after fingerprints and positions, explicit removals and counts. All native audit findings are returned by code/path/severity, not raw content. Script presence triggers a warning: runtime identity/state preservation is not established by JSON equality. The source fingerprint is canonical parsed JSON, not original file bytes.

## Workflow

1. Audit source and collection; decide the actual retained entries based on canon and retrieval, not just title/text similarity. Check chapter labels, trigger keys, groups, recursion, position, priority, activation and script state ownership before approving removals or additions. A repeated entry may have intentional distinct activation.
2. Build the complete layout. Explicitly approve any removal and affected kind reindex. Explicit removal approval is not proof of conservation. For optimization or reconstruction, reconcile every removed entry and its controls against the actual delivered, equivalent and available resources using `skills/INFORMATION_CONSERVATION.md`; a material loss blocks replacement. An intentionally authorized canon change is a separate baseline. If a separate lorebook is a source of new entries, compare and manually approve them as new native entries; do not silently merge root budgets, groups, attachment IDs, foreign formats or unknown entry metadata. Cross-book fusion uses the separate `rules/LOREBOOK_MERGE.md` workflow; reference migration is outside both commands.
3. Generate to a new file, then independently verify:

```sh
python vfaice.py restructure-lorebook SOURCE.json PLAN.json CANDIDATE.json
python vfaice.py verify-lorebook-structure SOURCE.json PLAN.json CANDIDATE.json
```

4. Review the report and candidate, re-audit collection and retrieval; verify import in a private test before replacing live content. The writer refuses existing destinations and validates the whole plan before writing. It is not crash-atomic or a batch transaction. An interrupted write may leave an incomplete new file; discard it after inspection, not the original. No script is executed. Do not claim preservation of native entry IDs, script state, ordering on the server, or publication success.

The synthetic request `templates/requests/lorebook_structure.json.example` is bound to `templates/native/lorebook.json.example`. It is not itself a native export. Do not publish examples. Keep only the latest verified toolkit release in the active release folder; preserve content sources and unrelated tools. No paid services required.
