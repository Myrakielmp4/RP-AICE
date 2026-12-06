# Local Tavern interchange route

Use `references/PLATFORM.md` and the existing bounded native helper. The platform documentation previously indexed PNG/JSON cards and SillyTavern-oriented lorebook JSON. Current homepage indexed description supports V2/V3 and World Info; direct retrieval failed 2026-11-29: https://vault.charactervault.app/ . Import, export, storage, vault metadata and provider access are distinct. Keep private notes separate; verify actual re-export preservation before trusting it. Do not assert V3/advanced controls native acceptance from the index.

Always use `skills/TAVERN_INTERCHANGE.md` before attempting a format migration. Format recognition is not native support, and import is not proof of export or runtime semantics. Free and policy gates remain independent.

Same-format Tavern revision: retain a populated name and primary greeting, and at least one populated Description/Personality field when the source has a character core. Redistribution between Description and Personality is allowed; incomplete sources may be repaired progressively but are not complete deliveries. Preserve all unchanged fields, embedded books, greetings, extensions and compatible legacy mirrors. Intentional removal of a populated core field set or primary opening requires a separate explicit editorial decision and destination review, not a routine text revision. This is a conservative kit authoring safeguard, not a universal native import requirement.


## Current bounded CharacterVault V2 route

Use build for a V2 card with optional physical_description and character_book, or build-lorebook for a nonempty bare V2 Character Book. Standalone library import accepts this bare format and ST World Info (the latter stays in the existing interchange/Bridge route). Do not wrap a standalone book in character_book or a full card. Preserve unknown source fields outside the bounded builder rather than silently deleting them. V3 import documentation is not a V3 builder guarantee. Review-link accepts a library_book and card in the same V2 profile and compares supplied embedded content; it neither links nor merges. See the current platform and context references for propagation, portable fields and confidentiality.
