# HTML, CSS and Markdown review
Check balanced tags, hierarchy, unique IDs, meaningful alt text, valid links, safe URL schemes and absence of active scripts or inline event handlers. Review CSS braces, duplicated rules, cascade, overly broad selectors, unnecessary important flags, external assets, media queries, contrast and readability. Default to advanced passive inline styling for a bot bio; actual display requires platform verification. See `../references/BIO_PUBLISHING.md` for the recommended Dezea workflow. For Markdown check headings, fences, links, images, emphasis and narrative formatting; do not treat an opener without H1 as invalid. Evaluate narrative density, contradictions and tone separately from syntax. `inspect` and `scan` are optional mechanical checks; render or inspect actual visual output if available.

## Mechanical evidence and false-positive control
- Use the HTML parser on actual markup, not prose or Markdown code examples. Check duplicate attributes as well as IDs; inspect CSS in style attributes and style blocks. An absent image description is a different issue from a deliberately decorative empty alt. Do not mark every intentional CSS fallback as a defect.
- CSS: distinguish lexical or delimiter errors from cascade and compatibility concerns. Preserve case in custom property names. Parse declarations without splitting semicolons inside functions (e.g. data URLs), quoted strings or comments. Inspect actual quoted URL destinations; do not treat an ordinary filename containing `javascript` as an executable URL. Count one repeated declaration once, not once per detector. Review both parent and nested rules. These are conservative lexical checks, not a complete CSS standards parser.
- Markdown: distinguish fenced examples and inline code from authored live text. Check nonempty link destinations and real local targets if supplied. Review numbered and nested first-message sections through the next equal-or-higher-level heading. Exclude examples enclosed in fences from automatic opener findings; if the creator supplies a fenced opener as the actual content, unwrap it explicitly and review that content as an opener.
- Reproduce a defect using a minimal example, then check the actual bio or field after editing. Record the precise location, expected behavior, severity and evidence. A local parser does not establish Janitor.AI's sanitizer rules or display behavior.

## Janitor.AI public HTML — expanded working reference (2026-10-16)
Source: DelightfulTempe, *JanitorAI Unrestricted Bot Bio Guide*, user-provided copy, last updated October 16, 2026. These are community-reported observations, not an official or exhaustive allowlist. JAICE has not reproduced the server filtering or native rendering. The guide distinguishes the rich-text editor, stored markup/server filtering and browser rendering. Markup accepted by a local parser or reported to survive storage may still be altered by the normal editing workflow. Treat the third-party JAI Bio Publisher described in `../references/BIO_PUBLISHING.md` as historical evidence, not a recommendation; do not reproduce the guide's credential extraction, console/API publication or challenge-handling code. For script/lorebook public presentation, keep HTML separate from runtime ES6+/JSON data. The reported editor autosave issue is a reason to keep a local master and compare saved presentation through the normal authorized interface; do not intercept requests.

### Authoring profile
- Use passive inline CSS on semantic HTML within a single bounded normal-flow container. Community-reported removal: style/script blocks, external font links, position declarations and the literal `z-index` (possibly in prose as well). Avoid dependence on those constructs; preserve prose in the source and warn about potential alteration. Do not rely on animation names, platform-generated classes, hashed keyframes or custom fonts. Static layouts must remain usable if unsupported styling disappears.
- Layout: reported flex/inline-flex, block/inline-block and grid; use `div` for grid rather than `p`. Grid columns, flex direction/wrap, alignment, gaps, column count/gap, dimensions, aspect ratio, margins/padding, overflow, whitespace, writing mode, float/clear are reported. Prefer width percentages and bounded max-width, `min-width:0` in flexible children, natural height, wrapping and static document flow. Avoid viewport-sized elements, negative offsets that obscure other content, scroll traps and horizontal overflow. Keep warnings visible and readable. Verify narrow and wide widths separately if preview is available.
- Typography: inline family, size, weight, style, color, alignment, decoration/transform, text shadow, truncation, balanced wrap, letter/word spacing and line height are reported. Pair a restrained title family with legible body text. Use a normal fallback family. Do not hide essential content with ellipsis or rely on typography alone to communicate warnings.
- Backgrounds: reported solid colors, layered gradients, background sizing/placement/repeat/blending and SVG data images. Prefer CSS gradients or an ordinary border for dividers; optional local SVG acceptance is restricted to small static geometry-only data images, not arbitrary SVG or executable content. External HTTPS media remains a dependency to review for permissions, availability and layout. Never embed scripts, frames, external stylesheets or active SVG.
- Effects: reported borders, gradient border-image, radius, outlines, shadows, filters, backdrop-filter, clip-path, blend modes, opacity and transforms. Use sparingly; provide an opaque readable fallback, keep text and interactive areas visible, and avoid blur/clip/transform that compromises legibility or surrounding UI. The source's list is observational, not a prohibition on every other CSS property. Unlisted passive properties receive advisory review, not invented native compatibility.

### Reported font inventory
| Family | Reported weights | Reported style | Suggested use |
|---|---|---|---|
| Berkshire Swash | 400 | regular | fantasy headings |
| Crimson Text | 400/600/700 | regular, italic | literary text |
| Dancing Script | 400–700 | regular | short romantic accents |
| Fraunces | 400/500/600/700 | regular, italic | editorial titles |
| Inter | 400/500/600/700 | regular | readable body |
| JetBrains Mono | 400/500/600/700 | regular | technical labels |
| Jura | 300–700 | regular | geometric headings |
| Lexend | 300–700 | regular | dense readable text |
| Monoton | 400 | regular | retro accents |
| Noto Sans JP/KR/SC | 400/500/700 | regular | CJK text |
| Poppins | 300/400/600/700 | regular, italic | rounded body text |
| Press Start 2P | 400 | regular | pixel-game headings |
| Rock Salt | 400 | regular | handwritten accent |
| VT323 | 400 | regular | terminal aesthetic |
The guide groups the CJK variants and reports Fraunces, Inter, Jura and Noto CJK as preloaded. Other fonts may load only on demand. This is not a guarantee that every visitor receives the same fonts. Pair fonts with `serif`, `sans-serif`, `monospace` or a suitable local fallback.

### Practical construction examples (original, optional, not templates)
- Small label: `<span style="display:inline-block;padding:.25rem .7rem;border-radius:999px;background-color:#243247;color:#fff;font-family:Jura,sans-serif;">Mystery</span>`.
- Responsive cards: `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem;"><div style="min-width:0;">Premise</div><div style="min-width:0;">Your role</div></div>` (exact responsive functions require review; ordinary wrapping flex is an alternative).
- Static divider: `<div style="height:2px;background-image:linear-gradient(90deg,#5c799a,#bc9f66);margin:1rem 0;"></div>`.
- Readable panel: `<div style="padding:1rem;border:1px solid #8796a3;border-radius:12px;background-color:#243247;color:#fff;line-height:1.6;"><p>Public premise.</p></div>`.
Do not enforce a single visual template. Prefer these techniques only when the content benefits from them.

### Mechanical review and evidence
The public HTML audit and optional folder creation/read now share one local compatibility check. It reports stripped-property/tag candidates as local delivery blockers, viewport-relative sizes and paragraph grids as advisories, and font/class/animation uncertainty separately from syntax errors. The literal `z-index` diagnostic covers the raw payload without modifying it; do not automatically change text. Inline CSS uses the existing lexical parser (not semicolon splitting). Review safe URL schemes and external assets; local checks are not a full security sanitizer or browser emulator. Explicit `bio_html` fields in JSON are checked with field-relative evidence. Private `description` fields are not silently treated as public bios. The standalone `.html` audit is a public-presentation audit in JAICE; generic `.css` retains its existing lexical behavior. Unverified passive formatting is not an automatic semantic penalty. Actual visual quality, accessible contrast, content warnings, copyright and publication compatibility still require separate review. No native test is required to use JAICE, and no native compatibility certification is implied.

## Publisher field evidence (2026-11-26)
The creator supplied two native-editor round trips that flattened layout containers and most inline CSS, while a test retained text size/color/weight. This does not establish server filtering. Publisher also reported JetBrains Mono and Arial Narrow as not shipped; the older community font list is historical, not a current guarantee. Use a generic fallback and prefer Inter, Jura or Fraunces where suitable. Resolve live validator warnings without automatically discarding the design. Compare imported saved HTML and visitor rendering before claiming native compatibility.
