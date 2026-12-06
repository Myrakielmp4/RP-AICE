# Specialized public presentation catalog

Apply `ADVANCED_PUBLIC_LAYOUT.md`, current guideline and free-only gates first. Use this skill for new or revised public display copy. Never require creator execution, worksheet delivery, paid tools, publishing automation or runtime extensions. Existing native fields and scorecards retain priority. The old renderer remains for simple legacy inputs; prefer this structured catalog for repeatable components and stricter evidence. 

## Native scope
Transfer explicit public-only structured copy through `transfer`, not arbitrary HTML parsing, not automatic native schema conversion. Current route matrix covers Janitor, Saucepan, vFlip and SillyTavern; other destinations still use existing manual/portable workflows and require destination review. Preserve original raw source separately, review links/media manually, and hand over destination styling to its own tool.

## Design and production
Choose a document kind: character, group, world, scenario, collection, post. The allowed roles and minimum information checklist are in `layout_catalog.py` (`KINDS`, `REQUIRED`); they are editorial vocabulary, NOT native fields. Use title and distinct short hook, then ordered blocks with stable unique IDs, role, localized heading and public text. Repeat cast, locations, openings or items as necessary, preserving distinct identities even when descriptions coincide. Do not invent player reactions, canon, links, media IDs, published content or mechanics. Warnings and credits remain explicit and visible; omit only genuinely inapplicable optional elements. Review title, hook and body for redundancy without automatic semantic deletion. Keep sensitive/internal prompt data out of the public copy.

Select a genre palette from the shared themes or an approved universe palette; preserve contrast, avoid external fonts and dependencies, choose appropriate geometry. For HTML use passive single-column card components (header, content card, section divider) or compact shared shell with border separators, without executable content. For Markdown use portable headings and paragraphs. Use text headings if format support is unknown. All modes preserve block order and text; plain literal-copy still requires editor review where auto-linking/markup interpretation occurs. Do not claim renderer security or visual equivalence merely from escaping. No assets embedded by default: add supported and authorized links/media only with current exact evidence, separate metadata and manual readback.

The optional standard-library `layout_catalog.compose(data, platform=..., field=..., as_of='YYYY-MM-DD', requested=..., evidence=[...], theme=..., density=..., limit=..., unit=...)` returns full copy and diagnostics. The route keys below are internal identifiers. Pass the actual current date and a verified field-specific witness with `platform`, `field`, `mode`, `date`, `free=True`, `source`, `subset` (`passive-inline-v1` or `headings-v1`) only after checking the exact generated subset and free editor access. The helper does not fetch/validate the source or actual current date. Without such evidence, use text. Never use synthetic fixture evidence in production. Supply verified limits and counting unit only; no default hard cap. Try cards, then compact HTML, then supported Markdown, then text as needed. If all exceed the cap, return blocked full copy, shorten only with editorial review. The return is never native approval. Missing roles are provisional editorial findings, not native hard schema errors.

## Presentation review — separate 100-point rubric
Assess actual target copy/render, using grade 0 (fails), 1 (partial), 2 (passes), with specific observed reason; leave unknown dimensions unset. Hierarchy 15, readability/contrast 15, universe/genre fit 10, information completeness 15, mobile 15, desktop 10, native save/readback 10, warnings/rights 10. For mobile test narrow and long content, zoom and no horizontal overflow; desktop test hierarchy and visual density. Readback compares saved text, layout, links and warnings, distinguishing serialization changes from loss. Rights and warnings require semantic human/assistant review and current policy; a score does not override blockers. `assess(candidate, observations)` returns null total while anything is uninspected, plus known points and unknown weight; compare before/after only on the same evidence and scope. No invented measurements or native certification. Use the existing platform scorecard for overall quality.

## Conversion
Bridge `transfer(data, source_mode=..., source_theme=..., source_density=..., assets=[...], **destination)` retains a structured source copy and reports mode/palette/card geometry/typography changes, plus unresolved links/images/custom markup. Preserve original raw HTML separately; unresolved assets may carry semantic information, so equivalence is never certified. Do not auto-execute, parse, strip or rewrite arbitrary source markup. No destination platform feature is inferred from source availability. Destination tool owns final review and approval. Return native fields only, not the helper input or report as mandatory export annex.

## Routes in this kit
- `janitor / character.bio` — character, group, world, scenario; permitted candidate modes: html, markdown, text (conditional, not certified).
- `saucepan / companion.long_description` — character, group, world, scenario; permitted candidate modes: markdown, text (conditional, not certified).
- `saucepan / collection.copy` — collection; permitted candidate modes: markdown, text (conditional, not certified).
- `saucepan / post.copy` — post; permitted candidate modes: markdown, text (conditional, not certified).
- `vflip / character.bio` — character, group, scenario; permitted candidate modes: markdown, text (conditional, not certified).
- `vflip / world.public_copy` — world; permitted candidate modes: text (conditional, not certified).
- `vflip / post.public_copy` — post; permitted candidate modes: text (conditional, not certified).
- `sillytavern / card.creator_notes` — character, group, world, scenario; permitted candidate modes: html, markdown, text (conditional, not certified).

## Examples
`templates/public-layout/catalog/` contains complete original synthetic demonstrations, plain-copy candidates and synthetic local rich-format render fixtures. They are not native imports, real editor evidence or mandatory files. Re-author from actual canon and current native contract.


## Secondary destination routes
See `references/PUBLIC_LAYOUT_ROUTES.md` and `route_catalog_profile.py` for the 40 secondary routes. Use `layout_catalog.transfer` with the exact field and current reviewed witness; native conversion contracts and manual transfer boundaries remain unchanged.
