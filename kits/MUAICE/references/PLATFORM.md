# MuahAI

Official browser editor accepts character JSON and card images and offers v1, v2 and Muah X-Card. Runtime conversion is distinct from the card file: Core Data is imported/pasted, appearance is configured separately via Look Like. X-Card has name, Core Data and Look Like; appearance settings can override Core Data. Do not invent exact native X-Card keys or claim all V2 extensions work. Review scenario, personality, greeting and examples; do not silently flatten or remove punctuation. Legacy documentation warns about apostrophes in Core Data: test current behavior before changes. Keep public sharing opt-in and avoid including private information. No direct import or runtime test.

Public references, checked 2026-11-27:
https://muah.ai/card/
https://card.muah.ai/help/importing-exporting/

Local worksheet only. No native import or runtime tested.

MuahAI character drafts may use nonblank Core Data as their sole character definition; do not duplicate it in Description or Personality. Look Like alone is not a character definition. Keep original punctuation and the chosen greeting in the worksheet. X-Card remains a separate three-field route. See https://card.muah.ai/help/importing-exporting/ (consulted 2026-12-02).

## Current browser guide — reviewed 2026-12-06
Official [chatroom guide](https://muah.ai/guide/) (reviewed October 3, 2026, indexed text; direct opening unavailable), [card editor](https://muah.ai/card/) and [legacy import guide](https://card.muah.ai/help/importing-exporting/).
- The browser card editor advertises local processing and JSON/card-image input. Its editable source fields include summary, personality, scenario, primary/alternate greetings, examples, creator notes, system/post-history instructions, extensions, Core Data and Look Like. This does not establish that all are independently injected into the live model.
- The current chatroom uses AI Name, My name, Core Prompt (persistent personality/behavior), AI Core (model choice), and Look-Like (recurring visual prompt). Legacy Core Data import may overwrite only the personality field; community selection can update appearance/name too. Inspect actual saved fields and counters after each specific route. A blank Core Prompt falls back to a default, not an empty model instruction.
- Distinguish the V1/V2 card serialization versions from V1/V2 chat modes. In V1 two reset aliases act immediately on a matching message even in a quotation, and three compaction aliases summarize up to 60 recent history entries; in V2 these strings are ordinary chat text. V2 uses UI reset and optional beta memory compaction with editable System Summary. Do not send any reset or compaction code as an automatic probe; use the documented controls only with explicit user intent.
- The guide describes up to ten slots, with unlock requirements; each holds configuration/history/summary and related data while XP is shared. Choosing/importing another character in the same slot can leave earlier conversation in place. Do not imply ten free slots. Reset chat, Clear settings, Fresh Restart, Wipe Cloud Data and account deletion have different scopes. Back up authorized data and verify scope before destructive operations; do not infer native backup serialization.
- Visible history is not identical to active memory. Character/appearance counters and memory budgets vary by plan/model/settings. The current guide describes optional photo generation, variable entitlements and memory compaction; no universal free context limit or verified X-Card schema is established here.
Source card text, current slot settings, summary, visible history, active prompt and visual generation are separate review surfaces. Native execution and actual free entitlement remain unverified.
