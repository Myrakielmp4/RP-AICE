# Controlled native lorebook fusion

## Information conservation (mandatory)
Apply `skills/INFORMATION_CONSERVATION.md` before and after every optimization, conversion, rebuild or substantive revision. Compare the complete baseline and complete destination resources. No unique source information may disappear; a reformulation or relocation must preserve meaning and effective availability. An archive alone is not equivalent to active retention. Unmapped or lost source information blocks replacement; unknowns remain provisional. A lower-level build or score is never sufficient.


Use this workflow for **same-platform consolidation** of two or more existing `vflip_lorebook_v1` packages. It is not a foreign-format converter (Bridge), semantic deduplicator, server importer, or dependency migration service. Review intended retrieval and state ownership first. Do not consolidate unrelated lore merely because it has similar names. Preserve independent source files and approved live content.

## Explicit plan and local conservative policy

Use internal `vfaice.lorebook-merge/v1`: `sources` is an ordered list of `{file, sha256}` references to exact canonical JSON snapshots, `name` and `description` are deliberately authored for the new book, `reindex` explicitly lists all present entry kinds (`write`, `script`). Use `native-fingerprint` to compute each source digest. Relative files must stay below the plan directory, including after resolving symlinks. Duplicate files or identical packages are refused. Do not confuse canonical SHA-256 with raw file SHA-256.

- Concatenate the complete entry arrays in declared source order. Within each source, require strictly increasing nonnegative integer positions separately per entry kind. Reindex each present kind from zero; preserve every other entry field, including unknown metadata, code, secondary keys and disabled status. No selection, deletion, rewriting or automatic deduplication. Use the single-book structure workflow separately if intentional pruning is needed.
- Root settings and unknown root properties must be identical across sources (except `name`, `description`, `entries`). Even missing vs null is a difference. Root identity and attachment metadata recognized by the tool block merging, rather than inheriting or discarding ownership or links. Conflicts require an explicit upstream review and separate revised inputs; never silently normalize global budgets, scan depth, recursion limits, or metadata.
- Cross-source inclusion-group collisions (NFC/casefold conservative comparison) block; same-source membership remains intact. Duplicate explicit entry IDs also block. Group renaming, ID regeneration and attachment migration are not implemented. Retained IDs and new array positions do not prove that vFlip preserves a live entry's identity or script state.
- Shared normalized primary keys and exact matching text/code across sources raise warnings; no actual regex evaluation, semantic retrieval, secondary-key reasoning or recursion simulation. The matcher intentionally overflags some case-sensitive differences. Distinct group names or keys do not prove isolation. A merged book can alter global retrieval budget, recursion, priority, tie order, and script activation even with identical root settings. Always review those consequences. Reports expose indices, hashes, counts and diagnostic codes, not source content.

## CLI

```sh
python vfaice.py native-fingerprint SOURCE_A.json
python vfaice.py native-fingerprint SOURCE_B.json
python vfaice.py merge-lorebooks PLAN.json CANDIDATE.json
python vfaice.py verify-lorebook-merge PLAN.json CANDIDATE.json
```

Generate only into a new destination. A blocked plan writes nothing. Verification compares the whole candidate with the expected JSON, not its raw formatting. An interrupted write may leave an incomplete new file; inspect/discard it, never the originals. The synthetic example uses `templates/requests/lorebook_merge.json.example` with the two source examples in its `merge_sources/` subfolder. Copy only the candidate native JSON to an import workflow; all plans/reports/test files remain optional workbench resources.

## Reference migration and acceptance

1. Inventory source books, attached Characters/Worlds and external references using `audit-collection`. Do not infer platform IDs from names, file names or hashes. The native lorebook export does not contain all live identity/attachment data.
2. Review warnings, validate the candidate, compare all preserved entries and verify the intended context/activation under private native testing. The candidate may need additional, explicitly approved editorial changes.
3. Import privately as a new lorebook, record its actual assigned ID if available, then revise attachments explicitly in the platform. Re-audit the resulting collection with actual observed IDs, not guessed ones. Do not remove any live originals until dependencies and behavior have been verified. This module never touches Worlds, Characters, references, or published resources automatically.
4. Check script state initialization and runtime behavior; do not assume old entry state transfers. State transitions, inclusion group scoping, ordering, recursion and server acceptance remain unverified.

Only keep the latest verified toolkit release in its active Drive folder; source lorebooks and unrelated suite tools are not obsolete toolkit releases.
