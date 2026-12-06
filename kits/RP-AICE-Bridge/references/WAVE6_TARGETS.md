# Caveduck, Xchar, MuahAI — reviewed manual transfer

`plan-editor-draft` and `build-editor-draft` accept a bounded text-only V2 card and target `caveduck`, `xchar`, or `muahai`. Preserve source, review every path, and pass the exact draft, source hash, classification review and resolutions. Output is `rp-aice.editor-draft/v1`; do not upload it as a native card. V2 with embedded books or nonempty extensions is rejected. Separate public material from review-only creator metadata, examples and system instructions. Select native mode and greetings explicitly.

## Caveduck
Character name 50, combined description/personality 10000, worldview title 60 and description 10000, episode 10000 (max 3), secret 10000, public description 15000, persona guide 300. Conservative UTF-16 counting, not a confirmed native counting algorithm. Expert mode supports roleplay/simulator, up to three variables, keyword books (150 Basic entries, up to 10 retrieved; registration order matters and keywords are not automatically translated). `target=caveduck`, `name` and minimal World Info `source` produce a manual lorebook worksheet. Literal keywords only; pipe is a separator, advanced controls blocked. Preserve source registration order, review actual intended order before manually entering. Updated dedicated Keyword Book guide (checked 2026-11-27) supersedes the older expert guide: book name ≤20, sub-keyword ≤50, Basic content ≤400, 150 Basic entries and 150 separate Shortcut entries. Bridge supports Basic only; shortcuts remain in CVAICE. Refuse rather than truncate.
https://docs.caveduck.io/en/articles/-Creating-a-Keyword-Book-7b053d78
 No native script or variable conversion. Separate world and character in CVAICE.

https://docs.caveduck.io/en/articles/-Basic-Character-Creation-Guide-183ad6c3
https://docs.caveduck.io/en/articles/-How-to-Use-Expert-Mode-6af29a01

## Xchar
Map description, advanced definition and OOC separately after review. One first message in documented editor; keep all variants in the worksheet until selected. Personas and memories are separate from base card. Test changes in new conversations. No verified import schema. XAICE provides separate persona worksheet.

https://docs.xchar.ai/editing-character
https://docs.xchar.ai/conversations

## MuahAI
Official editor accepts JSON and card images; Core Data export/paste differs from the original card. Look Like can override appearance; V2 extensions are not established as runtime features. MUAICE includes separate X-Card worksheet (name, Core Data, Look Like); no assertion about exact native X-Card serialization. Review apostrophe behavior from legacy documentation without silently deleting punctuation. Use official editor manually and test privately. No automatic import, publication, or runtime equivalence.

https://muah.ai/card/
https://card.muah.ai/help/importing-exporting/

Evidence checked 2026-11-27; local validation only.
