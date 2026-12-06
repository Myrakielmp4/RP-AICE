# AI Revival

AI Revival imports Tavern V1–V3 PNG or JSON as a persona. The compiled system prompt is limited to 32000 characters and each greeting to 4000; lorebooks, group-only greetings, extra assets and CHARX are not imported. Macro substitution and model selection require review. Local checks conservatively limit individual greetings to 4000 UTF-16 units and combined source text to 30000 units; these do not simulate prompt compilation or guarantee no truncation. No automatic publication.

Public sources, consulted 2026-11-27:
- https://ai-revival.com/guides/import-character-cards
- https://ai-revival.com/guides/persona-hub

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review persona prompt compilation, macro expansion and import preview for truncation.
- Preserve all independent greetings; keep lorebook and assets in the original, not silently deleted.
- Verify rights, private workspace, model settings and public Persona Hub metadata separately.

## Authoring update (2026-11-28)
See skills/CONTENT_AUTHORING.md for the documented compilation order, macro substitutions, ten alternate greeting cap, 12 MB card limit, and Persona Hub visibility and metadata limits. These are editorial checks; legacy optional validator remains a conservative subset.
