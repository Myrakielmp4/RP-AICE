# ScyllaChat

ScyllaChat documents Tavern V1/V2/V3 JSON and PNG import, CHARX packaging, lore activation and compatible scripted cards. Separate prompt presets, personas, chats, assets and triggers. Keep script permissions disabled for untrusted imports, and do not grant network or model access automatically. This tool builds bounded text-only V2/V3 and standalone literal World Info candidates. Bridge generic PNG/V3/CHARX routes can handle their documented subsets; no script equivalence is asserted.

Public sources, consulted 2026-11-27:
- https://github.com/Scylla-dev/ScyllaChat
- https://app.scylla.love/docs/characters.html

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review Lua and JavaScript trigger permissions without running imported scripts.
- Review lore timing, recursion, context sources and preset order.
- Verify the target card version, asset references and greeting selection independently.

Technical refresh 2026-12-02: the official Characters & chats guide (https://app.scylla.love/docs/characters.html) states that only name is mandatory in the editor and describes the separate description, personality, scenario, greeting and dialogue fields. The official changelog (https://app.scylla.love/docs/changelog.html) and repository (https://github.com/Scylla-dev/ScyllaChat) document JSON import; the official lorebook guide (https://app.scylla.love/docs/lorebooks.html) documents embedded-book association and World Info import. These are indexed/documentary observations, not live native execution or complete policy/free-plan verification. Local bounded new-card creation retains its stronger editorial quality criteria.
