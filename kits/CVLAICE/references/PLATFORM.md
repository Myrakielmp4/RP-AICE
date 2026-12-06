# CharacterVault

Public indexed import/export documentation describes PNG and JSON Tavern card import and SillyTavern-oriented lorebook JSON export. Treat vault organization and visibility as separate from card content. Do not copy private notes into public creator notes or export library metadata as character definition. Verify exact supported fields in the current editor; no native vault backup or lorebook mapping is claimed.

Public sources, consulted 2026-11-27:
- https://vault.charactervault.app/docs/features/import-export
- https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review visibility and creator rights before sharing or exporting cards.
- Keep vault library metadata, private notes and reusable lorebooks separate.
- Verify imported fields and re-export comparison; do not assume vault backup compatibility.

Technical sources rechecked 2026-12-02: https://vault.charactervault.app/docs/features/import-export and https://vault.charactervault.app/docs/ describe V2/V3 cards and standalone lorebook import/export; full-data backup is distinct from individual card export. This does not certify the local bounded V2 helper for advanced formats. No native acceptance or policy/free-plan certification.


## 2026-12-06 — CharacterVault 1.11.0 documentation review

Official indexed guides (direct Import & Export fetch unavailable):
- [Import & Export](https://vault.charactervault.app/docs/features/import-export): card PNG/JSON exports include the embedded lore and creator notes, not the library link or custom AI context; physical_description is a CharacterVault-specific data field. PNG export uses V2 metadata. V3 import is documented, not implemented by this bounded builder.
- [Lorebook Vault](https://vault.charactervault.app/docs/features/lorebook-vault) and [Lorebook Editor](https://vault.charactervault.app/docs/features/lorebook-editor): standalone imports accept SillyTavern World Info or a bare V2 Character Book with entries array; full card/wrapper and empty books are not accepted. One library book per character, multiple characters per book. Synced changes propagate; a divergent character linked without copying can be overwritten by library edits. Open in vault can overwrite the library and other linked cards after an automatic snapshot; agent edits sync. Detach preserves the current embedded entries; deleting the library book removes its links but linked characters retain current entries. Export the actual card book, not a pointer.
- [Creating characters](https://vault.charactervault.app/docs/getting-started/creating-characters), [privacy](https://vault.charactervault.app/docs/privacy), [FAQ](https://vault.charactervault.app/docs/faq): local vault, distinct editor AI context, creator notes and portable data; AI provider is separate. Recursion map is an editorial aid, not complete downstream simulation. No public hosting, free model availability or downstream runtime inferred.

The bounded authoring route accepts optional physical_description and a bare V2 book. Other formats require existing interchange/Bridge review. Compare actual native readback before claiming conservation. Never export provider keys, full private backups or private notes as publishable content.
