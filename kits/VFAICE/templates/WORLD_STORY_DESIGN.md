# World design worksheet — internal only, not a native JSON schema

## Details
Name; premise; common setting; visitor role (or default newcomer); persona locked/unlocked; common group opening; rating; tags; cover, soundtrack, animation choice; linked lorebooks. Distinguish public presentation, model context and asset URLs.

## Cast and rooms
2–12 cast members (existing cards or authored separately). At most 6 rooms. List each room's name, significance, arrival, backdrop, order and initial state. For every character: source card reference, room assignments, knowledge at start, initial presence, chatter preference and personal motivations. Do not duplicate full cards into the world unnecessarily. Use shared group scenario if solo openings conflict. Free exploration or story unlock, with deliberate entry path. No fictional server ID.

## Story (optional)
At most 40 total chapters + endings. For each chapter record: working label; purpose; prerequisite conditions; priority; whether visitor confirmation is wanted; new facts; changed knowledge; open/closed rooms; cast present/absent; alternative if declined; intended behavior on repeat or regeneration (not guaranteed). For each ending record: label, conditions, terminal outcome, player choices still available, unresolved threads. Inspect competing eligible chapters and ties; do not invent tie-breaking. Initially absent characters need a plausible arrival path. Native editor can be configured manually when payload shape is unknown. A sandbox world may have no story items.

## Visuals (optional)
At most 100. For each: asset, moment, recognizable text cue, room relevance, spoiler check, availability. Text carries canonical facts; visuals do not enter model memory. Do not claim world album persistence from the character-album description.

## Review cases
Free exploration; story-unlock initial route; inaccessible room; shared group scenario vs solo scenario; competing chapter priorities; visitor declines optional confirmation; initially absent character appears; ending freezes story advancement; repeated trigger/regeneration; visual appears without new AI memory. Inspect live editor for actual behavior; keep findings and comparative score separate from static validator.

World chapter editor (0.6.0): consult `references/WORLD_CHAPTER_EDITOR.md` and `rules/CHAPTER_WORKFLOW.md` for the supplied condition/effect catalog, group modes, confirmation and recurrence. Optional `audit-chapter-plan` uses `templates/requests/chapter_plan.json.example` (internal only, never native import). The older unknown-condition statements concern serialization and runtime, not the now-reported UI options.
