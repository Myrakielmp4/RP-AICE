# Wave 7 — documented V2 candidate destinations

## RisuAI (`risuai`)

RisuAI supports V2/V3 cards and PNG/CHARX packaging in its source. RisuRealm distribution is distinct from local RisuAI import; its API documentation lists CHARX downloads as unsupported. Keep modules, trigger scripts, regex, HTML, and assets separate. Never execute embedded code. Use Bridge generic V3/PNG/CHARX commands for supported subsets; this authoring tool only builds text-only V2.

Sources: https://github.com/kwaroran/Risuai/blob/main/src/ts/characterCards.ts ; https://realm.risuai.net/help/api

## ChatterUI (`chatterui`)

The project README documents CCv2 and local/remote modes. Release notes document JSON card export and lorebook import. Treat model, sampler, instruct format, local device context budget, and TTS as environment configuration rather than character canon. No fixed context or device limits are assumed. Test local and remote behavior separately; native JSON import still requires version-specific acceptance.

Sources: https://github.com/Vali-98/ChatterUI ; https://github.com/Vali-98/ChatterUI/releases

## CharacterVault (`charactervault`)

Public indexed import/export documentation describes PNG and JSON Tavern card import and SillyTavern-oriented lorebook JSON export. Treat vault organization and visibility as separate from card content. Do not copy private notes into public creator notes or export library metadata as character definition. Verify exact supported fields in the current editor; no native vault backup or lorebook mapping is claimed.

Sources: https://vault.charactervault.app/docs/features/import-export ; https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Use `plan-portable-character` and `build-portable-character`. Retain source fingerprint and target-specific review. No native certification.
