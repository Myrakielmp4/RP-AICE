# Configurable room topology — 0.35.0-alpha

## Player choices and state authority

| Mode | Meaning |
|---|---|
| 0 | Open: all operational unresolved encounters in the sector are accessible. |
| 1 | Linear: group 1, then 2, then 3; a preceding group must be cleared. |
| 2 | Fork: group 1, then either 2 or 3. Both branches must be cleared to descend. |

Master chooses `/dc N layout SECTOR MODE` (sector 1–9 within this catalog, mode 0–2, next sequence only). A change to the same mode is a no-op; invalid inputs do not consume a sequence. Default all-open, and select a nondefault starting budget before any layout change. No DP cost for changing topology in this prototype. The new `layout` field stores one ASCII digit per sector. `/layout` displays this string with the legend. `/inspect ID` includes room assignment. Independent `/roominfo ID` provides static room information only, not installed state, possession or current access. No additional persistent data in reference books.

Breaker retains the full immutable Master origin. `/routes` and `/dc N enter ID` honor reachable unresolved encounters, and `/dc N explore` draws only from this same sorted set with the existing deterministic RNG. A room is clear when its operational encounters are resolved or absent. Offline, reserved, damaged, excluded and unpurchased options never block traversal. The fixed sector sequence is unchanged; `/dc N next` requires all operational encounters of the sector to be resolved. A loaded state with a pending or completed encounter behind an uncleared predecessor is rejected, even with a valid checksum. This is structural integrity, not cryptographic authentication. Room-level reachability is not physical actor location, geometry, arbitrary door creation or freeform movement. It does not define new encounter content or mechanics.

## Local authoring tools
