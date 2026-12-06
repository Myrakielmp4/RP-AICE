# Specialized public presentation catalog

Apply the existing current guidelines, free-only gates and `ADVANCED_PUBLIC_LAYOUT.md`. Native formats and overall scorecards are unchanged. No mandatory external dependencies.

## Local route and boundaries
Public card / story edition / lorebook description. Separate published chapter set, card preview and in-chat status. No required Memory Scan, paid assistant or dynamic dashboard.

The names below are internal editorial routes, not new import schema fields or proof a public editor exists. For short synopsis/tagline/visible opening fields, produce a reviewed concise extract from the complete copy, not a full long biography; preserve warnings and attribution in verified associated public fields or block release if impossible. For manual-only fields deliver copy candidates only. See `templates/PUBLIC_PRESENTATION.md` and `references/PLATFORM_GUIDELINES.md`.

## Design and production
Choose a document kind: character, group, world, scenario, collection, post. The allowed roles and minimum information checklist are in `layout_catalog.py` (`KINDS`, `REQUIRED`); they are editorial vocabulary, NOT native fields. Use title and distinct short hook, then ordered blocks with stable unique IDs, role, localized heading and public text. Repeat cast, locations, openings or items as necessary, preserving distinct identities even when descriptions coincide. Do not invent player reactions, canon, links, media IDs, published content or mechanics. Warnings and credits remain explicit and visible; omit only genuinely inapplicable optional elements. Review title, hook and body for redundancy without automatic semantic deletion. Keep sensitive/internal prompt data out of the public copy.

Select a genre palette from the shared themes or an approved universe palette; preserve contrast, avoid external fonts and dependencies, choose appropriate geometry. For HTML use passive single-column card components (header, content card, section divider) or compact shared shell with border separators, without executable content. For Markdown use portable headings and paragraphs. Use text headings if format support is unknown. All modes preserve block order and text; plain literal-copy still requires editor review where auto-linking/markup interpretation occurs. Do not claim renderer security or visual equivalence merely from escaping. No assets embedded by default: add supported and authorized links/media only with current exact evidence, separate metadata and manual readback.

The optional standard-library `layout_catalog.compose(data, platform=..., field=..., as_of='YYYY-MM-DD', requested=..., evidence=[...], theme=..., density=..., limit=..., unit=...)` returns full copy and diagnostics. The route keys below are internal identifiers. Pass the actual current date and a verified field-specific witness with `platform`, `field`, `mode`, `date`, `free=True`, `source`, `subset` (`passive-inline-v1` or `headings-v1`) only after checking the exact generated subset and free editor access. The helper does not fetch/validate the source or actual current date. Without such evidence, use text. Never use synthetic fixture evidence in production. Supply verified limits and counting unit only; no default hard cap. Try cards, then compact HTML, then supported Markdown, then text as needed. If all exceed the cap, return blocked full copy, shorten only with editorial review. The return is never native approval. Missing roles are provisional editorial findings, not native hard schema errors.

## Presentation review — separate 100-point rubric
Assess actual target copy/render, using grade 0 (fails), 1 (partial), 2 (passes), with specific observed reason; leave unknown dimensions unset. Hierarchy 15, readability/contrast 15, universe/genre fit 10, information completeness 15, mobile 15, desktop 10, native save/readback 10, warnings/rights 10. For mobile test narrow and long content, zoom and no horizontal overflow; desktop test hierarchy and visual density. Readback compares saved text, layout, links and warnings, distinguishing serialization changes from loss. Rights and warnings require semantic human/assistant review and current policy; a score does not override blockers. `assess(candidate, observations)` returns null total while anything is uninspected, plus known points and unknown weight; compare before/after only on the same evidence and scope. No invented measurements or native certification. Use the existing platform scorecard for overall quality.

## Conversion
Bridge `transfer(data, source_mode=..., source_theme=..., source_density=..., assets=[...], **destination)` retains a structured source copy and reports mode/palette/card geometry/typography changes, plus unresolved links/images/custom markup. Preserve original raw HTML separately; unresolved assets may carry semantic information, so equivalence is never certified. Do not auto-execute, parse, strip or rewrite arbitrary source markup. No destination platform feature is inferred from source availability. Destination tool owns final review and approval. Return native fields only, not the helper input or report as mandatory export annex.

## Routes in this kit
- `wyvern / card.public_copy` — character, group, scenario; candidate modes: text.
- `wyvern / story.edition_copy` — scenario; candidate modes: text.
- `wyvern / lorebook.description` — world; candidate modes: text.

## Examples
`templates/public-layout/catalog/` contains complete original synthetic demonstrations, plain-copy candidates and synthetic local rich-format render fixtures. Not native imports or evidence. Re-author from canon.
