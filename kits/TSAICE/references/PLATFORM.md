# Tavern Studio

Tavern Studio supports original PNG and JSON character cards, independent world books, presets and local GGUF models. Import preview offers rename, overwrite or skip on duplicate names; encrypted cards may need a password. Review model backend and world bindings independently. This tool builds only bounded text-only V2 JSON candidates. No encryption bypass, native backup generation or automatic overwrite.

Public sources, consulted 2026-11-27:
- https://tavernstudio.com/docs/en/import-character-card/
- https://tavernstudio.com/docs/en/interface-overview/

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review duplicate-name resolution; default to rename or skip and never silently overwrite.
- Review local versus remote model, context budget, presets and world book bindings.
- Check import preview and original PNG metadata; do not bypass encryption.

## 0.2 update
Read STUDIO_PROFILE.md for verified workflows and exact limits. Minimal World Info JSON candidates are now supported; advanced controls require manual review. Native import remains unverified.
