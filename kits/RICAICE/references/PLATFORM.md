# RinChat

Import portable V2 JSON through Library. RinChat converts it into its internal AICC representation; do not treat V2 as AICC. Verify re-export and prompt layout. AICC-native cards, adventure mode, personas, lore and chat migration are separate contracts.

Public references, checked 2026-11-27:
https://rin.chat/guide/character-cards/
https://rin.chat/guide/import-from-sillytavern/
https://rin.chat/card-format/
https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Evidence: documented interchange; local V2 profile tests only. No account/native import test. Unknown native limits are not asserted.


2026-12-01: official character card guide indexed text (https://rin.chat/guide/character-cards/) describes V1/V2/V3 conversion into the internal card representation and mapping of greetings, lorebook, prompts and other fields. This is documentation evidence only; the local builder remains V2, no native AICC generation or import test.
