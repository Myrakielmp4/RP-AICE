# Capability profiles — use the lowest sufficient level

| Profile | Native deliverables | Dependency boundary |
|---|---|---|
| P0 Portable (default) | V2 card JSON or PNG, optional embedded or standalone World Info | No executable logic; standard text, keywords, metadata and macros supported by target |
| P1 Configured native | P0 plus optional persona, prompts, Author’s Note, Regex or memory settings | Backend/configuration and enabled built-in features; editor instructions unless native format verified |
| P2 Automation | P0/P1 plus explicitly justified STscript/Quick Replies | Commands and configured QR sets separate from card; no arbitrary JS sandbox; test events and state |
| P3 UI integration | Separately installed UI extension | Explicit user request, browser privileges, installed API and version; not part of standard exports |
| P4 Server integration | Separately installed Node.js plugin | Explicit request, privileged unsandboxed server execution; out of standard scope |

## Decision rules
- Ordinary personality, scene, dialogue style, world facts and narrative mechanics belong in native textual fields or World Info. Do not convert a foreign script wholesale into STscript.
- If a deterministic counter, validated state change or explicit command is genuinely needed, consider P2. Distinguish read-only display macros from mutating macros and evaluate repeated injection effects. Never claim model-generated prose is a deterministic state transition.
- For an embedded lorebook, do not assume executable attachments or Quick Reply configuration accompany the card. Automation IDs are links only; verify installed bindings separately.
- Treat portable cards and shared world books as independent of local host tooling. No mandatory Python or JavaScript installation for P0. If a capability is unavailable, state the loss or choose a simpler semantic alternative with user approval for major mechanic changes.
- Keep scope, dependencies and verification status explicit. Do not generate any extension just because a platform supports it.
