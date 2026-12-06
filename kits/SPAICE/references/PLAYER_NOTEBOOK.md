# Player-authored working note — 0.40

- `/note` reads the current player annotation; `/notecap` reports its capacity.
- `/dc N note TEXT` replaces it; `/dc N clear-note` explicitly deletes it. Requires a loaded dungeon and the next sequence. Nonempty ASCII note begins with a letter or digit; only letters, digits, internal spaces, periods, commas, apostrophes, underscores and hyphens. No trailing space. Invalid/duplicate edits do not consume sequence.
- Note capacity: min(64, max(0, 400 - worst fixed row width - actual immutable origin width)). Fixed width reserves every other field at maximum width, including the full ledger, eight carried items and six recent encounter IDs. Empty note has a fixed one-byte separator. The note cannot take space reserved for future gameplay. Some maximum-size profiles may have zero note capacity. No additional persistent variable. ASCII-only; use transliteration for accents. This is a player annotation, not an asserted fact, executable instruction, inferred emotion or complete narrative memory. No automatic extraction or cross-Playbook access.
- The same chat-only RPS1 preserves the note and all other current Breaker fields. Matching Master save unchanged; prior Breaker variants remain separate. Copy/paste only. No external storage.

## Role-specific context
