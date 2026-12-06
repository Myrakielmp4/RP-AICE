# TavernAI

## Current edition-specific evidence — 2026-12-06

TavernAI v1 release 1.5.1 documents CCv2 import; legacy 1.4.0 introduced World Info and chat-specific Memory Scroll, and later releases added rooms. Keep the existing bounded CCv2 route; no automatic full CCv2 field or World Info parity claim. TavernAI 2 is a separate architecture. Release 2.5.2 published the TAI Pack format specification; the new bounded TVAICE authoring route uses that specification rather than guessing from CCv2. Official sources:

- [Legacy releases](https://github.com/TavernAI/TavernAI-v1/releases)
- [TavernAI 2 releases](https://github.com/TavernAI/TavernAI/releases)
- [TAI Pack Format 1.0](https://github.com/TavernAI/TavernAI/blob/af3008ef75190ac6f190abca06cebe74d5029088/TAI-PACK-FORMAT.md): UTF-8 .tai.json, or PNG with tavernai text chunk; format identifier tavernai, major 1, package-local assetId links, optional persistent uid. Card, Prompt Manager set/manager, chat preset, message and participant fields defined. Import warns and skips dangling links; producers must avoid them. The legacy chara carrier is distinct.
- [Prompt Manager](https://github.com/TavernAI/TavernAI/blob/af3008ef75190ac6f190abca06cebe74d5029088/docs-site/docs/docs/prompt-manager.md): enabled tree, role mapping, relative order, depth, conditional Insert/Replace, CHAT and CARD PROMPTS structural nodes, Ctx gate, preview. Lore is represented by conditional prompt items rather than a separate World Info activation engine.
- [Quick Start](https://github.com/TavernAI/TavernAI/blob/af3008ef75190ac6f190abca06cebe74d5029088/docs-site/docs/docs/quick-start.md): independent AI generation, U input, Ctx and role selection.
- [Placeholders](https://github.com/TavernAI/TavernAI/blob/af3008ef75190ac6f190abca06cebe74d5029088/docs-site/docs/docs/placeholders.md): this_card, ai_card, user_card, ctx_card; char and user legacy aliases depend on context.
- [Mass Import](https://github.com/TavernAI/TavernAI/blob/af3008ef75190ac6f190abca06cebe74d5029088/docs-site/docs/docs/migrating-from-tavernaiv1-sillytavern.md): migration can import legacy cards, chats/groups, lore and presets, with native detection and warnings. Foreign conversion stays Bridge-owned.
- [Global Cards](https://github.com/TavernAI/TavernAI/blob/af3008ef75190ac6f190abca06cebe74d5029088/docs-site/docs/docs/global-cards-and-card-presets.md): separate global/chat card collections enter the same CARD PROMPTS pipeline subject to switches and order.

## Native authoring scope

The optional build-tai-card route creates a single text-only card pack with a card Prompt Manager set and active manager, ordered relative ordinary prompts, explicit enabled states and optional literal keyword Insert rules with any/all, last_n and positive scanDepth, and separate single-root Chat Presets with their own AI-side participant/message and active endpoints. The source profile requires name, description, prompts and openings; optional metadata (author/version/note/caption). Prompts accept name, content, optional isEnabled, chatRolePlaceholder (System/AI/User) and activationConfig with explicit conditions (type keyword, pattern, caseSensitive), matchLogic, scanScope and scanDepth. Opening objects hold name and text. Library description and metadata are not assumed to be model instructions. New pack-local UUIDs are generated; no persistent uid invented. No unsupported field stripped. Return actual .tai.json, not the source worksheet or report. See the production example and context skill.

This is not a full native pack reader, merger or migration tool. Existing complex packs, folder trees, scripts, regex/Replace, files, avatars, PNG/dual payload, structural nodes and multi-message/multiplayer chat exports are not authored by this subset; preserve those originals and use documented editor routes or reviewed Bridge conversion. Do not silently downgrade them. A card pack does not certify the selected chat Prompt Manager: use its existing CHAT and CARD PROMPTS nodes, check Ctx, AI/U and actual role mapping. Select independent presets, not consecutive greetings. Test actual import, prompt preview, activation and the chosen local or remote model before declaring complete native use. No new required provider, script, application or dependency.

## Platform-specific review
- Record legacy v1 or TavernAI 2 edition and exact version.
- Review room roles, story mode, prompt placement and model context independently.
- Compare retained fields after import; do not claim compatibility beyond the documented, bounded profile. No native test or verified current free/provider entitlement.
