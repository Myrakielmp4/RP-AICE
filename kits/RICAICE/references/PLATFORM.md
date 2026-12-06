# RinChat

Import portable V2 JSON through Library. RinChat converts it into its internal AICC representation; do not treat V2 as AICC. Verify re-export and prompt layout. AICC-native cards, adventure mode, personas, lore and chat migration are separate contracts.

Public references, checked 2026-11-27:
https://rin.chat/guide/character-cards/
https://rin.chat/guide/import-from-sillytavern/
https://rin.chat/card-format/
https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Evidence: documented interchange; local V2 profile tests only. No account/native import test. Unknown native limits are not asserted.


2026-12-01: official character card guide indexed text (https://rin.chat/guide/character-cards/) describes V1/V2/V3 conversion into the internal card representation and mapping of greetings, lorebook, prompts and other fields. This is documentation evidence only; the local builder remains V2, no native AICC generation or import test.

## Current documented routes — 2026-12-06
Official indexed guides (direct retrieval of several pages failed): https://rin.chat/card-format/ ; https://rin.chat/guide/character-cards/ ; https://rin.chat/guide/memory-and-prompting/ ; https://rin.chat/guide/lorebooks/ ; https://rin.chat/guide/adventure-mode/ ; https://rin.chat/guide/build-a-game/ ; https://rin.chat/guide/macros/ ; https://rin.chat/developers/extensions/ .
- AICC/AICC-Chat is the native format. Review the actual editor/export, not an invented JSON mapping. Separate durable character fields, prompts, demonstration dialogue, chosen greeting and metadata. Prompt configs may change placement and prefer the card system prompt; persona stays separate. Notes can be opted into lore matching, which is not direct prompt injection. Preserve inactive alternatives, image settings, regex, embedded lore and unknown data.
- Generation configs start at 8192 context tokens, subject to provider ceiling; this is a default, not a platform maximum. Persistent blocks include character, persona, pinned facts, summary, current scene and recall. History trimming consumes available budget around those blocks and reply reserve. Memory tree and rolling summary are not automatically additive; the tree can replace the rolling summary while active. Inspect Session info.
- Embedded, global and per-chat shared lorebooks can coexist; a chat-specific book is another scoped resource when available. Matching uses configured depth, primary and secondary conditions, optional regex, recursion, chance, grouping and timing. Budget is shared among active books. Before/after Author's Note compatibility positions currently map to before/after character; use depth/role for actual history placement. Inspect activation and omission, not just matching. Replacing a shared book affects existing links; prefer a separate candidate without destructive changes.
- Adventure/Game Mode is opt-in via card type or applicable controls; the app adjudicates supported dice, costs and stat updates requested by the model. Separate ruleset, GM style, extra guidance, sheet template, initial player state and hidden GM state; use exact documented command grammar only. The GM's persona projection is not the regular persona. Interactive replies and macros are not equivalent to native extensions.
- Extensions use a JavaScript entry, manifest and signed .rinext package; QuickJS runs hooks with permission and time limits. No DOM, filesystem or direct network. Installation and per-chat enablement are separate. Network is blocked by default. See https://rin.chat/developers/extensions/manifest/ ; https://rin.chat/developers/extensions/permissions/ ; https://rin.chat/developers/extensions/hooks/ ; https://rin.chat/developers/extensions/limits-and-errors/ ; https://rin.chat/developers/extensions/testing/ . Current documented bounds include 2 MiB entry script, 100 ms CPU per hook, and hook-specific wall-clock limits. Use minimum permissions and official rinext tests; do not claim native package creation or execution from local V2 tests.
- Desktop app proprietary and free for personal non-commercial use; independent provider costs and hardware limits apply. See https://rin.chat/license/ and https://rin.chat/choosing-a-provider/ .
Documentation supports these routes; actual version-specific import, prompt, activation, extension execution and inference are not tested by this kit.
