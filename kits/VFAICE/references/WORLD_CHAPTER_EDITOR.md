# World chapter editor — creator transcription, 2026-11-26

Current 0.7.0 evidence supersedes older unknown-format statements: see `references/EXPORTS_2026-11-27.md` and `rules/SCRIPT_WORKFLOW.md`. Native exports confirm scriptSource/contentKind, Character Note object, and chapters/ends in one array. Historical runtime assumptions are not normative. No paid voice/music prerequisites.

Evidence: the user's current French UI transcription. It extends WORLD_EDITOR_CURRENT.md. All key names in the internal worksheet are VFAICE names only. No native payload or server execution inferred. No numeric bounds or text counters reported for these controls.

## Chapter configuration
Name; priority (highest eligible priority wins, tie handling unknown); description of what is true at chapter start and remains true while in that chapter. Begins when: « Tout est vrai », « au moins un n'est pas vrai », « rien n'est vrai ». Literal second wording means NOT ALL, not ANY. Verify UI behavior with mixed and all-true/all-false cases before treating this as a runtime truth table. Groups combine multiple conditions; nesting limits and empty-group behavior unknown.

| UI condition | Inputs reported | Internal worksheet kind |
|---|---|---|
| Le visiteur dit… | text | visitor_says |
| Le personnage dit… | text | character_says |
| Moment de l'histoire… | text | story_moment |
| Lieu actuel | is/is not; room selection | current_room |
| Le personnage est présent | boolean; character target | cast_present |
| Chapitre actif | is/is not; chapter number | active_chapter |
| La relation atteint | numeric comparator/value | relationship |
| Chapitre de la relation | is/is not | relationship_chapter |
| Cicatrice | boolean | scar |
| Drapeau | story flag; boolean | flag |
| Variable | comparator/value | variable |
| Évènement survenu | event; comparator/value | event_occurred |
| Tours depuis l'évènement | comparator/value | turns_since_event |
| Messages jusqu'ici | comparator/value | messages_so_far |
| Groupe | multiple conditions, same modes | group |

Numeric operators: <, ≤, =, ≥, >, ≠. Internal ASCII notation `<`, `<=`, `=`, `>=`, `>`, `!=`. The exact unit/meaning of the event occurrence value, event timer origin, relation target selection, matching algorithm for textual cues, and the counting of messages or turns are not established. Do not equate story moment with literal matching or assume regex. Internal target names resolve to declared local labels, not server identifiers or native chapter numbers. Character scope optional in plan only; verify in editor.

## Effects (« Ce qu'il se passe »)
Activate a flag (`activate_flag`); modify variable (`modify_variable`); set variable (`set_variable`); record event (`record_event`); unlock/lock room (`unlock_room`/`lock_room`); bring/remove character (`bring_character`/`remove_character`). No deactivation effect or arbitrary script invocation reported. Numeric value in internal plan expresses intended modification or assignment; actual operation choices and accepted value domains need confirmation. Do not assume order, atomicity, or repeat safety.

## Options
Ask before starting: book icon appears and visitor chooses; off = starts directly. Once: off allows recurrence when conditions are satisfied again. Exact decline, cooldown, regeneration, replay and confirmation timing unknown. Do not turn once into a promise of deduplication across branches.

## Limits and next evidence
40 chapters + endings combined (previous World transcription). Native endings now confirmed in shared chapters array with kind ending; internal worksheet remains distinct. All condition/effect names observed; live UI/engine tests still needed. No need to resend already supplied descriptions.
