# RisuAI

RisuAI supports V2/V3 cards and PNG/CHARX packaging in its source. RisuRealm distribution is distinct from local RisuAI import; its API documentation lists CHARX downloads as unsupported. Keep modules, trigger scripts, regex, HTML, and assets separate. Never execute embedded code. Use Bridge generic V3/PNG/CHARX commands for supported subsets; this authoring tool builds text-only V2 and bounded literal native lore/module JSON.

Public sources, consulted 2026-11-27:
- https://github.com/kwaroran/Risuai/blob/main/src/ts/characterCards.ts
- https://realm.risuai.net/help/api

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review RisuAI module and script permissions without executing imported code.
- Check V2/V3 and asset requirements; preserve richer original cards.
- Verify prompt formatting, greetings and lore activation in a private test chat.
