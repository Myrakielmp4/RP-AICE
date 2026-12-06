# Role lots and equipment — 0.34.0-alpha

## Separate Master and Breaker authoring lots

| Lot | Core variables | Reference variables | Core persistent owner | Reference persistent owner |
|---|---:|---:|---|---|
| Master | 15 | 1 | Entire constructed dungeon and its economy | None |
| Breaker | 15 | 1 | Immutable Maker origin, expedition, gear | None |

Each Playbook has one always-before logic rule with one generated script, no paid LLM rules. Master reference `/catalog SECTOR [PAGE]` lists up to 12 enabled static option IDs and prices; never implies affordability or current availability. Core `/inspect ID` and `/status` still own live construction state. Breaker reference `/gearinfo ID` reports static protective rating and maximum durability only; never implies possession, placement or discovery. Core `/gear` reports actual carried items. Transient report variables have distinct names, are cleared on unrelated turns and never enter saves. The reference books cannot read or change any core variable. No assumption about execution order, variable visibility, direct cross-Playbook function calls or distributed transactions. More independent modules can be grouped by role later, but any persistent owner must have a complete save contract; do not split budget, equipment, health and their coupled operations across independent Playbooks merely to increase the count.

## Equipment policy and save identity

- `/dc N claim ID` claims only the matching pending configured reward; resolves its base danger without gear protection and awards the existing Worth on survival. Ordinary resolve/avoid does not acquire equipment. A full inventory rejects claim without consuming the sequence or encounter.
- `/dc N equip ID`, `/dc N unequip`, `/dc N drop ID` require no pending encounter and positive Integrity. One equipped item, eight carried items. Broken items cannot be equipped. An already visited reward cannot be acquired a second time. No automatic loot acquisition on behalf of the player.
- A damaging `resolve` while equipped reduces positive Danger damage by the configured protection and wears the item by one even if all damage is prevented. At zero durability it automatically unequips but remains carried until dropped. No repairs, trading, multi-slot armor, ammunition, or arbitrary equipment purchase by the Breaker in this version.
- `/gear` is a read-only current-turn report; `/gearinfo ID` in the independent reference book is static. Status and rejection behavior remains unchanged.

Single canonical `gear` field: `equipped_id;item_id:durability,item_id:durability`. Empty `0;`; sorted IDs, maximum 60 ASCII bytes with eight four-digit IDs. Load validation checks ownership against visited enabled rewards, canonical format, bounded durability, equipped-item consistency and capacity. This is structural integrity, not authentication or proof of historical acquisitions. RPS1 Breaker profile is new (`equipped_v1_...`) and binds equipment policy plus previous navigation/engine profiles. Legacy modes retain their profile identities and fields. The same matching Master RPS1 text still starts a fresh equipped Breaker. Original dungeon remains immutable; Breaker saves retain gear and its wear. Old Breaker checkpoints are not silently migrated.

## In-game workflow remains exclusively text

`/save` displays the actual current-turn RPS1 block in chat. Copy it into a matching Master or fresh Breaker chat. Save/load uses text alone, no file, host-side tool, attachment, download, remote storage or link. In Breaker, save_header + newline + save_row + save_tail (no separator between the last two chunks). On a missing chunk or unverified model visibility, report unavailable, never synthesize data. Authoring JSON is a development resource, not a save format or player-side requirement. No generated sample save files.

## Validation and remaining work

Read `CHAT_ONLY_RUNTIME.md` for final readiness. Local tests cover the two separate native-shaped lots, reference isolation, exact Maker text transfer, explicit item acquisition, wear, protection, gear save/load and restore of the original Maker state. Physical layout, personnel/equipment allocation in Master, full raids, narrative memory and complete optional content classification remain incomplete. Real Saucepan execution, variable visibility, import of this revision, exact LLM reproduction, performance and regeneration are unverified. Do not request the final creator test yet.
