# Native compatibility, batch review and Bridge handoff

## Scope boundary
All transfers between roleplay platforms are owned by the independent **RP-AICE Bridge** utility. STAICE is the SillyTavern-specific authoring, review and native validation tool. Do not write JanitorAI, Saucepan, vFlip or other platform adapters, foreign field mappings, script translations or cross-platform migration plans in STAICE. If asked for a platform transfer, route that operation to Bridge. If the route is unsupported, report the gap for Bridge development; do not invent an adapter here. Bridge does not need to be installed to use STAICE or its native outputs.

## Native compatibility
Within SillyTavern, retain V1/V2/V3 format validation, conservative version migration, PNG card packaging and standalone/embedded World Info mapping. Preserve original bytes and unknown fields. See references/CARD_COMPATIBILITY.md and WORLD_INFO_COMPATIBILITY.md. Never label a foreign platform's Tavern-shaped export a certified native import. Validate its explicit SillyTavern candidate as-is; do not remap foreign semantics. Verify actual import and target configuration. JSON and PNG V2/V3 metadata outputs are supported; a separate WEBP visual asset is not a portable metadata card by assumption.

## Handoff workflow
1. Bridge owns the original transfer request, source inventory, source-to-target mapping, unresolved tags/visibility, incompatibilities, loss register, game-save transport and proposed target artifacts. Review its output and explicitly identify the target SillyTavern candidate. Do not discard original or Bridge report.
2. STAICE reviews that candidate's native shape, semantic quality, canon, agency, activation, prompt budget, automation and declared dependencies. Apply its normal authoring workflow to approved SillyTavern content, not to the foreign source mapping. Send newly discovered migration gaps back to Bridge for correction. Do not silently flatten unsupported behavior.
3. Keep private source, review workbenches and deployment files distinct. Deliver only approved native artifacts, not the migration registry, audit report or tooling as a dependency.

## Batch review
Use `audit-batch` for explicitly supplied native JSON resources. See references/BATCH_COMPATIBILITY.md and templates/batch/request.json.example. No folder scanning, auto-import, rewriting, name binding, source conversion, deduplication by deletion or merge. Stable IDs are local to the review; declared dependencies refer to IDs in the request only. Reports are private and do not certify publication or runtime.

For V2/V3 migration, compare the effective interpretation of both primary and secondary keys, not only their text. A literal V3 slash-delimited key must not become an active V2 regex. Default to refusing the unsafe projection; only explicit loss acceptance permits the disabled, metadata-preserving candidate described in `../references/CARD_COMPATIBILITY.md`. It is not a complete replacement. Dual PNG cannot contain this unsafe projection.
