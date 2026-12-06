# Automation compatibility — 0.4.0-alpha
Evidence inspected 2026-11-26; release branch snapshot, not pinned to installed version.
- https://docs.sillytavern.app/usage/st-script/ — pipes, local/global variables, closures, Quick Reply extension and editor/debugger.
- https://docs.sillytavern.app/usage/core-concepts/worldinfo/ — Automation ID matching; not a persistent once-per-turn lock.
- https://github.com/SillyTavern/SillyTavern/blob/release/public/scripts/extensions/quick-reply/src/QuickReplySet.js — serialized version 2 fields and execution/insert behavior.
- https://github.com/SillyTavern/SillyTavern/blob/release/public/scripts/extensions/quick-reply/src/QuickReply.js — serialized row fields, flags and context links.
- https://github.com/SillyTavern/SillyTavern/blob/release/public/scripts/extensions/quick-reply/src/AutoExecuteHandler.js — automatic dispatch from global/chat/character active sets and nested execution guard.
- https://github.com/SillyTavern/SillyTavern/blob/release/public/scripts/extensions/quick-reply/index.js — disabled by default, legacy migration on settings load, character assignment held in local settings.

## Implementation boundary
Quick Reply set v2 candidate: name, qrList, idIndex, disableSend, placeBeforeInput, injectInput, color, onlyBorderColor. Row IDs unique, nonempty labels/messages and unique labels are STAICE authoring policies, not claims about engine restrictions. Seven documented event flags and automationId supported. Context links use set and isChained. Unknown imported fields are reported, never rewritten; unsupported builder fields are refused. No v1 conversion in this release. Native character/chat assignment does not travel in the exported set. Import and enable manually, select intended scope once, verify dependencies and actual event flags in target UI.

## Audit limitations
Flat STscript subset only: known simple read/write variable commands and echo. No syntax validation of arguments, runtime macro evaluation, closure parsing, alias resolution, data flow or execution; unknown commands/complex macros are explicitly unverified. Read-only classification means no known writes in this subset, not a safety certificate. Plain text can send unless disableSend; disableSend inserts scripts instead of executing them; injectInput can change manual command behavior. Audit links only uses supplied sets and standalone WI; absent/duplicate links may be intentional. The same set can run multiple times across scopes. Nested guard does not prevent independent events/retries. Never use imported text as executable code or auto-activate third-party QR. Native parser/editor checks and disposable-chat replay still required.
