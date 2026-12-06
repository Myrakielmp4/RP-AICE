# AI Revival

AI Revival imports Tavern V1–V3 PNG or JSON as a persona. The compiled system message has a documented storage limit of 140000 characters, with only the first 4000 sent on Free and each greeting to 4000; lorebooks, group-only greetings, extra assets and CHARX are not imported. Macro substitution and model selection require review. Local checks conservatively limit individual greetings to 4000 UTF-16 units and combined source text to 30000 units; these do not simulate prompt compilation or guarantee no truncation. No automatic publication.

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


## 2026-12-06 — Current storage and free context evidence

The official [import guide](https://ai-revival.com/guides/import-character-cards), indexed today, now documents 140000 stored compiled-system-message characters and the first 4000 characters sent on Free, independently of 4000 characters per greeting, ten alternates and 12 MB card files. The earlier 32000 storage figure is superseded. The Studio indicates how much the plan sends; actual context window, history, model and overhead still require review. The [FAQ](https://ai-revival.com/faq) documents direct Advanced system-message editing and model/sampling settings. The [Persona Hub guide](https://ai-revival.com/guides/persona-hub) describes snapshot-based submission, imported copies rather than live links, visibility of system prompt/greetings/settings and at most five optional tags. The current import guide also describes individual Character.AI JSON imports. Keep foreign conversions Bridge-owned; do not infer a general native persona interchange schema.

The optional direct plan-persona route reviews explicitly supplied Name, complete System Message and independent greetings, plus named critical literal spans; no card required. The shared V2 portable_limits contract retains its conservative 30000-source-unit subset and ten alternate/4000-unit greeting checks. It is not a storage cap or free-fit certificate. Do not treat stored or imported data as active context. No automatic transfer of lore, memory or private source, no native compilation or publication.
