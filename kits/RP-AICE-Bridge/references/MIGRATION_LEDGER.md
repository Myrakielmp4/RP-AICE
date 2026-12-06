# Cross-resource migration ledger — 0.27.0-alpha

## Conversational workflow (no installation)

Use for conversions across multiple resources, for example a companion plus its lore and Playbooks redistributed into Janitor editor fields, static lore and independent scripts. Bridge owns conversion; destination authoring kits own native design, scoring and optimization.

1. Inventory actual supplied source resources, identity, format, revision, dependencies and missing files. Keep originals untouched. Inventory destination candidates separately; labels are local working identifiers, never remote IDs. Include disabled entries, alternate openings, warnings, private data, scripts, metadata and references in scope; do not silently reduce the input.
2. Map each source field or coherent subtree to one or more target fields, grouping related fields in a row when splitting or consolidating. Distinguish exact relay, adapted content, retained only in original, and new target content. A target addition needs a source-independent rationale (e.g. required local metadata, never invented canonical facts). Check source and target coverage independently; flag missing resources, orphan links, lost conditions and unintended duplication. Split large prose fields conceptually into factual assertions for editorial review; a JSON pointer alone cannot prove every assertion survived.
3. For each non-exact row state what changed and why; explicitly review canon, secrecy/audience, player agency, warnings, variant openings, identity/reference resolution, triggers, persistence, lifecycle and resource budgets when applicable. Retained means not transferred, not equivalent. Material loss blocks replacement and a complete conversion claim. Unknown equivalence stays provisional. Obtain genuine creator authorization for intentional protected or canon changes as a separate baseline, not to waive the conservation gate. Do not copy private review data into public or runtime fields. Do not silently flatten a script into prose or invent a target feature.
4. Use the destination route's existing build and review requirements independently. Re-audit when source, target or mapping changes. Report structural coverage, exact-value checks, editorial findings, outstanding decisions and native verification separately. An attestation records declared review, not proof it occurred. Never manufacture it.
5. Return complete requested native-shaped candidates or editor fields and a concise loss report. The ledger is a private working aid, not a sidecar to import. Without host execution use the same process manually, label checks manual, and do not invent hashes or claim mechanical coverage.

## Optional host-side check

`python bridge.py audit-migration-ledger request.json --output report.json`

Request: `source` and `target` are JSON objects keyed by local resource names, with actual complete JSON values (plain text fields can be strings); `rows` contains zero-based ordered mappings. Paths are RFC 6901 JSON pointers relative to the respective resource map, including the resource name. A pointer can identify a subtree, but overlaps are rejected on each side, including duplicate or ancestor/descendant coverage; group split/merge mappings in a single row. The empty root pointer is not allowed. Empty arrays/objects count as leaves. Source map must not be empty; target map may be empty for wholly unsupported conversion.

| Mode | Source pointers | Target pointers | Review |
|---|---|---|---|
| exact | 1 | 1 | Canonical JSON digest equality (not semantic equivalence) |
| adapted | 1+ | 1+ | Nonblank rationale and editorial review |
| retained | 1+ | 0 | Rationale and acceptance of omission from target |
| added | 0 | 1+ | Rationale and review of additions |

Use `templates/migration-ledger.request.json` as a synthetic example. Reports contain unmapped leaf pointers on both sides, zero-based exact mismatch and review row indexes, canonical source/target digests and a ledger digest covering source, target and rows. Once genuine review has occurred, an optional `review` object supplies `ledger_sha256`, `accepted_rows` and a nonblank `reference` to actual review. Every non-exact row must be accepted for `review_complete`; stale digest or incomplete acceptance remains incomplete. Neither exact equality nor matching attestation establishes native validity, actual review authority, semantic fidelity, source completeness or runtime equivalence. Review exact transfers for audience and behavior even if `review_complete` is true. Reports do not copy source/target values, but paths and hashes can themselves be private. Keep reports private.

CLI returns 0 when structural coverage, exact checks and declared review are complete; 1 otherwise. A valid but incomplete request still writes the report if requested; malformed input is rejected. Output is exclusive-create like other Bridge commands. This audit does not produce native payloads, change source files, authenticate reviews, inspect external linked resources or replace route-specific builder gates.
