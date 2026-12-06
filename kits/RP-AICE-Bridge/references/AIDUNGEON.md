# AI Dungeon Story Cards
Official reference: https://help.aidungeon.com/story-cards-import-and-export (2026-11-27).
Plan input: `{"source": [...]}` or `{"source":{"entries":{"0":{"key":["Archive"],"content":"The Archive closes at dusk.","comment":"Archive"}}}}`. Build input: same source, source_sha256, reviewed=true, classification_reviewed=true, resolutions for every review path, cards equal to draft, replacement_acknowledged=true. CLI output is a standalone array. Import replaces all cards: back up and review the complete collection. Unknown fields and activation controls rejected rather than removed. Type is optional; useForCharacterCreation follows official example. No script execution or native runtime equivalence.

## Trigger preservation (0.22.1-alpha)
https://help.aidungeon.com/faq/story-cards — trigger matching is case-insensitive, spaces are significant. The World Info mapping now joins with `,` only. Native arrays retain exact spacing. Replan older World Info conversions; do not strip intentional spaces from native exports. Native activation still needs playtesting.

## Capacity and trigger review (2026-12-02)
The official FAQ (https://help.aidungeon.com/faq/story-cards) specifies a hard maximum of 5,000 cards per Adventure/Scenario. Both native relay and World Info conversion enforce this maximum; no truncation or multiple replacement imports. Native relay retains exact text. World Info conversion accepts only the existing conservative literal-key subset, not regex delimiters or macros. Resolve those triggers explicitly before conversion.
