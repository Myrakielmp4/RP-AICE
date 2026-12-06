# Wave 8 — documented V2 candidate destinations

## Talemate (`talemate`)

Talemate imports V0–V2 and basic V3 JSON or supported image cards into scenes. Alternate greetings can become episodes. Character Book entries become manual world-state context; activation metadata may be retained but is not used as activation rules. Explicitly choose cast, player character, shared world and writing style. Review AI-generated attributes and dialogue against canon. This tool builds only bounded text-only V2; its scene worksheet is not a native scene file.

Sources: https://vegu-ai.github.io/talemate/user-guide/character-card-import/ ; https://vegu-ai.github.io/talemate/user-guide/scene-browser/

## TavernAI (`tavernai`)

TavernAI v1 release 1.5.1 added V2 imports. TavernAI 2 is a separate architecture with its own pack format; do not infer full V2 field support or TAI pack schema from legacy versions. Review rooms, story mode, prompt presets, memory scroll and World Info in the installed edition. This tool only builds conservative V2 candidates; TAI pack authoring is out of scope.

Sources: https://github.com/TavernAI/TavernAI-v1/releases ; https://github.com/TavernAI/TavernAI

## ScyllaChat (`scyllachat`)

ScyllaChat documents Tavern V1/V2/V3 JSON and PNG import, CHARX packaging, lore activation and compatible scripted cards. Separate prompt presets, personas, chats, assets and triggers. Keep script permissions disabled for untrusted imports, and do not grant network or model access automatically. This tool builds bounded text-only V2. Bridge generic PNG/V3/CHARX routes can handle their documented subsets; no script equivalence is asserted.

Sources: https://github.com/Scylla-dev/ScyllaChat ; https://app.scylla.love/docs/characters.html

Use `plan-portable-character` and `build-portable-character`. Retain source fingerprint and target-specific review. No native certification.
