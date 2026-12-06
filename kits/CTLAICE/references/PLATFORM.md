# CharTale

See `WORLD_IMPORT_MODEL.md` for the detailed import/maintenance model, source links, evidence levels and limits (consulted 2026-11-28). The platform supports V1–V3 card imports, and imports lorebooks as reusable worlds. Permanent entries become pins and keywords become semantic/name hints, not deterministic triggers. Text-only V2 creation remains available; card planning covers a controlled V2/V3 subset. Standalone World Info authoring is supported through a bounded import candidate, not native world export.

- Review each greeting as an independent scenario; verify world/lorebook attachment separately.
- Preserve source canon and private notes during translation; confirm imported visibility, rights and classification.
- Verify entry counts, title mapping, disabled flags, pins and file sizes; compare actual retrieved context, not only import success.
- Reimport a file as a separate world when changed; use verified source provenance for Chub link updates. Preserve local entries and review replacements/omissions. No automatic account operations.


## 2026-12-06 — Import evidence refresh

Official guides rechecked: https://chartale.app/import/lorebook, https://chartale.app/import/sillytavern-card, https://chartale.app/import and https://chartale.app/import/chub (guides last checked against product October 4, 2026). Standalone lorebooks map to reusable worlds; pins are included while room remains, primary/secondary keys become name hints, and matching uses meaning and names. A same-link Chub update rewrites same-title entries and retains manually added entries, world name and description. Local edits to previously imported same-title entries are not guaranteed safe. Changed file or embedded book creates a new world. A SillyTavern card carries only the primary attached World Info; separately export/import additional worlds. The guides describe 8 MB, 500 entries, 20,000 characters per entry for standalone lorebooks, and shortening overlong entries with warning; CTLAICE deliberately refuses truncation. Card file limit 16 MB, card text 2 MB; supported containers include PNG, JSON, YAML and CHARX, not all implemented locally. Imports are documented as private by default and do not migrate chat history; free import and translation are documented, not verified account entitlements. No native mutation or retrieval test.
