# Local Tavern interchange route

Use `references/CARD_VERSIONS.md`, `LORE_PROFILES.md`, `CARD_CONTAINERS.md`, `PORTABLE_TARGETS.md`, `AGNAI_MEMORY.md`, `RISU_LORE.md`, and target-specific adapters. Prefer reviewed exact byte relay for already compatible artifacts; existing strict conversion routes remain unchanged. Do not treat ST hybrid JSON as a clean CCv2/CCv3 conversion source; preserve mirrors and obtain target-specific review. Use source and destination inventory and readback.

Always use `skills/TAVERN_INTERCHANGE.md` before attempting a format migration. Format recognition is not native support, and import is not proof of export or runtime semantics. Free and policy gates remain independent.

See `references/TAVERN_ROUTE_MATRIX.md` for first-lot evidence and route classification.

## Community correspondence — V 0.57.0.2026.12.06
The pinned community AICharacterCards and SillyTavern corpus (revision 85203a7c9a86d6fbc285a2db34e5be13d590637291dfebce1b7943b70ac2c384) previously yielded 15 files and 1,003 entries per platform. 971 text/key matches by UID were observed outside Combat. In Combat, 32 unique comment/content/primary/secondary-key tuples matched across reassigned UIDs, with 32 changed positions and five changed order values. These are source comparison observations, not proof of actual activation parity. The 224 hybrid entries in five AICharacterCards files had 896 consistent identity/key/activation aliases. Preserve both editions and independently review local metadata.
Bridge now reports exact unique content/ordered-key correspondence and separates structural row and book metadata differences. It shares the observed hybrid alias rules with ACCAICE and refuses conflicts in static source extraction; strict native converters remain unchanged. The output is development QA only, never a native book or an import certification. Use the existing mechanics migration and target-specific review for dynamic behavior.
