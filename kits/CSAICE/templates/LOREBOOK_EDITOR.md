# CharSnap lorebook — manual editor transfer

Book name: …

Entry name: …

Trigger(s): …

Description: …

Repeat entries as needed. Review at most three attached books per bot. Probe last user message and previous character message; compare observed activation rather than assume matching details. Not an import format.

Attachment plan (creator-side, at most three): [Book 1], [Book 2], [Book 3].
Optional player-side attachment: [Book or none; separate chat choice, never guaranteed or required].
If the requested set exceeds the creator cap, keep all complete source books and resolve placement explicitly before claiming full delivery. Do not delete the fourth book or assume the player slot is enabled.


## Entry and association review — V 0.22.0.2026.12.06

For each book use a distinct local identifier and complete name/entries. Each entry has name, triggers (list of nonblank terms), description, optional documented type (Character, Location, PlotEvent, Item, Other) and optional trigger_condition retained as source, not a working condition. Documented 200 entries per book and 1500 characters per entry description; roughly 500 recommended, not a mandatory target. Up to 25 entries may trigger per message; actual cross-book arbitration unknown. Keep all source text intact, compare original fields after saving and review actual activation. Do not infer native character counting from local UTF-16 checks.

For optional host preparation use plan-charsnap with draft, selected_opening, books (map of local IDs to {name, entries}), creator_books (ordered list of at most three distinct IDs), player_book (optional distinct ID or null), private_markers (optional list). This is an internal editor plan, never the delivered native file. Unassigned books remain source-only; assigned over-limit descriptions/counts or nonblank WIP conditions require correction or explicit reviewed adaptation. No automatic split, truncation, activation, merge or publication. Review actual free availability and permission to reuse public books. Do not rely on the optional player resource for required creator canon.
