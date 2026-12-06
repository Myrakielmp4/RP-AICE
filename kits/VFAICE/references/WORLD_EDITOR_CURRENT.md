# World editor — current creator transcription, 2026-11-26
Evidence: user-provided French transcription in current RP-AICE development exchange. UI capability and counts are reported from this transcription, not a live import test. It supersedes the earlier World tag cap. Text field counters not provided here: retain the earlier production memo as historical guidance, not current confirmation. Do not copy Character caps onto World.

## Détails
- Nom / Name; Prémisse / Premise; Univers / Setting (era, place and context carried into every character's chat); World cover: image or short MP4/WebM video, at most 8 seconds for loops. Loops animate cover, places and characters; no new file-size cap reported here.
- Scène d'ouverture des lieux de groupe / Group opening scene: a shared situation for the cast, avoids conflicting individual one-on-one scenarios when several characters' own scenarios are read. Optional. `groupScenario` in captured package.
- Qui est le visiteur ? / Visitor role: characters treat the visitor according to this role at each message; empty means default newcomer. Persona du visiteur: locked/unlocked. Captured `userRole` and `enforcePersonas` fields; verify actual locked role behavior in editor.
- Optional SoundCloud link. Tags maximum 80; catalogue/custom #tag; age verification for Dead Dove, Smut, Limitless. Rating limited/limitless: UI describes Limited fade-to-black and verified adult access for Limitless. Rating is not permission to override platform rules.
- Animated places and world preview: optional post-publication generation of ambience loops and cinematic world-map preview, described as 10–20 min by editor; off for still images. This is a platform workflow, not an action that VFAICE performs or a time guarantee. No confirmed serialization field in captured v1 exporter.
- Select existing lorebooks or create a lorebook. Native `lorebookIds` are external references; never invent IDs or assert attachments transfer automatically.

## Personnages
2–12 characters. Existing characters may be selected; bio, personality and greeting stay on their own pages. Place in rooms via Lieux. Character behavior and talkativeness in shared rooms. Exact range/enum for talkativeness not provided. Distinguish shared-world context and linked character's own definition. Captured older compact cast export may not preserve the link or full source card: verify round trip, deliver full character separately when needed.

## Lieux
Maximum 6 rooms. Drag to order; visitors travel between them. Exploration libre: all rooms initially open. Débloqué par l'histoire: rooms locked until a story moment opens them. Each room: backdrop image/video, name, significance/description, arrival moment, initially open toggle. Toggle/gates matter for story-unlock mode; review contradictions under free exploration. Captured native `navigationMode` values connected/freeform, `startsOpen` and `unlockWhen`; current mapping of localized UI choice to enum and nested unlock contract still to confirm. Historical memo's at least two named rooms with backdrops for publication was not reconfirmed here; treat as warning, not new proof.

## Histoire
A chapter changes world truth: character knowledge, open rooms and present cast. Conditions initiate chapters; optionally ask visitor first. Highest priority wins among eligible chapters. No chapters required for exploration. Endings stop story advancement once started; optional, not all worlds need a final state. Initially absent cast remains out of its room until a chapter brings it or its own condition is met. Combined max 40 chapters and endings. Do not assume tie-breaking, evaluation order relative to relationship rules, confirmation semantics, state lifecycle or replay behavior. Native captured exporter copies/remaps `chapters` recursively and `castGates[].access`; exact complete shape of endings and nested conditions needs a current export. An array with >40 top-level chapter records is flagged; nested structures are not counted as if verified. Internal design counts separate chapters+endings. No fabricated native `endings` key or animation toggle.

## Visuels du chat
Maximum 100 world visuals. Maps, clothing, places, clues, NPCs, objects, memories. Platform watches completed world replies, chooses best visual and does not add it to AI memory. The album statement refers explicitly to characters: unlocked images retained in character album; do not extend album persistence to worlds without confirmation. Visuals are not a state store, knowledge injection or guaranteed trigger. Keep textual facts in appropriate prompt/lore; never rely on images alone for critical information.

## Counts and open evidence
| Item | Current supplied UI |
|---|---|
| Tags | 80 max |
| Characters | 2–12 |
| Rooms | 6 max |
| Chapters + endings | 40 total max |
| World story visuals | 100 max |
| Cover/ambient loop | MP4/WebM, 8 s max |
Text limits (name 60, premise 600, setting 4000, userRole 300, room name 80/description 600, compact cast name 60/bio 300, SoundCloud URL 2048) are historical memo values; not reconfirmed by this transcription. Group scenario, arrival text, chapter name/conditions/effects, visitor lock details, cast chatter options and visual triggers have no new verified counters. Current native World export with linked cast, both movement modes, chapter, ending, confirmation and initial cast gate would help establish actual key names and types. No live vFlip test.

World chapter editor (0.6.0): consult `references/WORLD_CHAPTER_EDITOR.md` and `rules/CHAPTER_WORKFLOW.md` for the supplied condition/effect catalog, group modes, confirmation and recurrence. Optional `audit-chapter-plan` uses `templates/requests/chapter_plan.json.example` (internal only, never native import). The older unknown-condition statements concern serialization and runtime, not the now-reported UI options.
