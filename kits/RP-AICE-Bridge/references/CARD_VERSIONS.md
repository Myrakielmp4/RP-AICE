# Character Card version conversion — 0.15.0-alpha

**P0 override:** `accepted_losses` is a candidate-only diagnostic acknowledgement, not approval of data loss, equivalence, publication or replacement. Apply `skills/INFORMATION_CONSERVATION.md` to the complete original and actual delivered resource set. A retained-only source row cannot satisfy effective retention.


Public references checked 2026-11-27:
- https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md
- https://github.com/kwaroran/character-card-spec-v3/blob/main/SPEC_V3.md

The adapter validates a conservative known-field subset, not every implementation of either specification. Unknown non-extension fields are rejected. Opaque extension objects are copied unchanged (including lorebook and entry extensions); they are not interpreted, translated or executed. Retain original sources and all media. A structurally valid card does not prove a platform will import it or behave equivalently.

## Workflow

1. Copy the original card object into `templates/card-version.request.json`, choose `target` (`v2` or `v3`).
2. `python bridge.py plan-card-version request.json --output plan.json`.
3. Review the candidate, warnings, content classification, metadata and every loss; explicitly copy `source_sha256`, `candidate_sha256`, and the exact `path` values from `losses` into `accepted_losses`. Set both review flags true only after real review. Do not consent to an unreviewed loss.
4. `python bridge.py build-card-version reviewed-request.json --output candidate.json`. Output is the standalone card, not the planning envelope. Source and candidate hashes must match the recomputed plan. No overwrite.
5. For a destination-specific conversion, use the relevant existing Bridge route, which may have a narrower contract. For portrait packaging see CARD_CONTAINERS.md.

## Mapping and refusal rules

Shared card fields, alternate greetings, known embedded lorebook fields, and extensions are copied. V2→V3 adds empty `group_only_greetings` and `use_regex: false` to lore entries. V3→V2 removes empty group greetings and false regex flags; V3-specific metadata, assets, nonempty group greetings, nickname, multilingual notes, source and dates are explicitly listed as losses where present. No automatic macro, translation, asset, or group greeting remapping. The original source is required for restoration of omitted fields. Acknowledging a loss does not prove equivalent behavior. Regex-enabled V3 entries, string IDs on downgrade, decorator-like lines beginning with `@@` after whitespace in either direction, unknown fields and malformed shapes require manual migration. No arbitrary new metadata injected into JSON. No native acceptance asserted.

## PNG

V3-only can preserve supported V3 fields; asset support is limited to the implicit or exact default portrait, and all extensions must be empty. Dual requires a V3 source with no losses in the V2 projection and inserts a V3 compatibility notice in fallback creator notes. Both embedded cards are verified by exact re-extraction. This is not a CHARX builder or a universal asset packager.

## Cross-edition trigger safeguard (2026-12-02)
Primary and secondary keys shaped like slash-delimited regex with optional flags require manual migration in either direction, including V3 entries with `use_regex: false`. A V2 reader can interpret them differently from V3; see https://docs.sillytavern.app/usage/core-concepts/worldinfo/. Refuse dual PNG fallback for these entries as well. A same-edition relay is unchanged. Do not rewrite or discard the original keys or silently disable an entry.
