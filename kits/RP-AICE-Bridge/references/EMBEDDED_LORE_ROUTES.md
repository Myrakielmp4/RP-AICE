# Explicit Character Card and embedded lore migration — V 0.41.0.2026.11.29

## Scope
Use the existing Bridge adapters, not a second universal runtime. The complete V2/V3 card is the immutable source; `data.character_book` is the selected resource. A character conversion and a lorebook conversion are separate operations. In particular ordinary `convert CARD` still selects the character, not the book. Direct V3 character drafts to Saucepan and vFlip use the same text-field mapping as V2, with V3-only fields marked for separate review. No automatic V3-to-V2 downgrade, group-only greeting merge, prompt authority transfer, asset retrieval or book flattening into the character definition.

Technical evidence: Character Card V3 specification https://github.com/kwaroran/character-card-spec-v3/blob/main/SPEC_V3.md and SillyTavern World Info https://docs.sillytavern.app/usage/core-concepts/worldinfo/ (cached pages consulted 2026-11-29). In ST only the primary linked World Info is embedded on character export. Additional character books, global books, persona lore and chat lore must be supplied and scoped separately. Absence of an embedded book is not proof of no lore. These references do not establish native import or behavioral equivalence for any destination.

## Explicit format selection

| Selector | Source | Full-source path |
|---|---|---|
| `ccv2-embedded` | Full V2 card with Character Book | `/data/character_book` |
| `ccv3-embedded` | Full V3 card with Character Book | `/data/character_book` |
| `ccv2-book` | Raw V2 Character Book object | root |
| `ccv3-book` | Raw V3 Character Book object | root |
| `lorebook-v3` | Standalone V3 envelope | `/data` |

Select the exact edition; do not infer raw-book version. Existing strict bounded CCv2/CCv3 validators apply; six exact V1 mirror fields (name, description, personality, scenario, first_mes, mes_example) may coexist at the card root when equal to their canonical fields. Other unknown envelope fields, incompatible field types or missing book, conflicting mirrors, malformed edition and duplicate entry IDs are rejected. Preserve original bytes and route unsupported vendor-specific variants to a manual review; no silent normalization. A matching mirror is not proof of equivalent native runtime. PNG/CHARX extraction stays with the existing container handlers; preserve the original container and all assets separately. This route binds the decoded full JSON, not the image/archive bytes.

## Direct lore adapters
- ST World Info: `plan-lore-profile`/`build-lore-profile` with explicit `target_profile: sillytavern`, `target_format: st-world-info` and selector above as `source_format`.
- Risu: `plan-risu-lore`/`build-risu-lore` and selector; native literal subset unchanged.
- Agnai: `plan-agnai-memory`/`build-agnai-memory` and selector; do not confuse `ccv2-embedded` with the existing `ccv2-card` unchanged-card relay.
- Saucepan: `convert CARD --source-format ccv3-embedded` (or another selector), `build-saucepan` with the original card and same `source_format`.
- vFlip: `plan-vflip-lorebook CARD --source-format ccv3-embedded`, `build-vflip-lorebook` with original card, selector and reviewed draft hash.
- Janitor: `plan-janitor-lorebook CARD --source-format ccv3-embedded`, `partition-lore` with original card and selector. Static disabled candidate only; no code conversion or claim of a native import.

All six adapters preserve source paths, bind to the entire source digest and require independent destination review. The binding is explicitly included as `@binding`, not an invented target field. Paths refer to original JSON (for example `/data/character_book/entries/0/extensions/sticky`). Existing strict routes may refuse unsupported active controls; existing static routes withhold dynamic keys/scripts and disabled chapters as appropriate. Maintain the previous per-control review. A verified hash checks a revision, not content safety or native behavior. Do not copy private notes or unrelated character information into the lore candidate. Use `--name` / request `name` for unnamed lore in static routes rather than inventing a title. Keep all original entries; a missing/empty candidate does not become an attached or playable resource.

## Paired character and lore plans
Use `plan-card-resources REQUEST` for `target: saucepan` or `target: vflip`, with full `source` and explicit embedded `source_format`. See `templates/embedded-resources.request.json.example`. The two independent plans share the same source hash. The parent records the original association and `attached: false`; it is an internal planning record, not a native bundle. Review and build each resource through its existing destination-specific build path. For Saucepan, provide `source`, its hash, exact review resolutions, classification review and the reviewed draft hash to `build-saucepan` for each candidate; only include `source_format` on the lore request. For vFlip use the existing character review request and the source-bound lore request with selector and draft hash. For Janitor and the other three direct lore adapters, handle the character separately through the existing character route/specialist workflow. Do not create remote attachment IDs or attach to a character by name; attach manually after actual IDs, free access, native readback and positive/negative trigger checks are verified. No atomic build of both resources or automatic linking. Replan both from the same source revision when any field changes, including card-only fields. When a book is shared among several characters, compare actual book identity and scope, and do not infer deduplication from equal titles/text or attach twice.

Manual conversational equivalent: inspect the full source, select the exact book, keep paths and original, apply the same destination mapping and loss review. Where execution unavailable, do not fabricate hashes or claim a validated build. Deliver only the requested native resources/editor fields, never require the internal paired worksheet, CLI, external dependency or paid tier. Final policy, free and native gates remain separate; the plan is provisional.
