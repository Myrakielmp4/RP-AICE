# Caveduck

Character, shared Worldview and keyword lorebooks; expert mode supports roleplay/simulator, per-episode secrets and persona guidance, and up to three variables. Separate public user-specific description from private AI settings. Name ≤50, combined character description ≤10000, worldview title ≤60 and content ≤10000, each episode ≤10000, at most three episodes, secret ≤10000, public description ≤15000, persona guide ≤300. Limits conservatively measured in UTF-16 code units; the platform counting rule is unverified. Keyword book: 150 Basic entries and ten retrieved (new dedicated guide supersedes old 100-entry limit); preserve registration order, keywords are not automatically translated; pipe separates keywords. Book title ≤20, Basic alias ≤50 and content ≤400; separate 150 Shortcut entries. Verify native retrieval in Prompt Watch. Use prose openings or manually map split blocks; never write the player’s choices by default. Variable plan is descriptive only, not executable. No native file schema verified.

Public references, checked 2026-11-27:
https://docs.caveduck.io/en/articles/-Basic-Character-Creation-Guide-183ad6c3
https://docs.caveduck.io/en/articles/-How-to-Use-Expert-Mode-6af29a01

Local worksheet only. No native import or runtime tested.

See ADVANCED_WORKFLOW.md for updated Keyword Book, widgets and dice sources.

## Delivery clarification — 2026-12-02
**Character delivery:** Use the nonblank Character Name or, if absent/blank, the source title; check the resulting name against the documented 50-character bound and screen it for declared private text before public delivery. Keep at most ten proposed tags; preserve the full source if selection is needed. Example dialogues must retain their text and order. Explicitly select Always Applied (persistent context) or Contextually Applied (retrieved when relevant) for each dialogue. Do not silently drop them or place all examples in permanent context. The optional bundle plan accepts `example_modes` (`always` or `contextual` per source example); unresolved modes block readiness. No native file schema inferred. Source: https://docs.caveduck.io/en/articles/-Basic-Character-Creation-Guide-183ad6c3.
The cited public editor guide was rechecked; no native import, paid feature entitlement, or live LLM verification was performed.


## 2026-12-06 — Keyword Book scope recheck

The official [Keyword Book guide](https://docs.caveduck.io/en/articles/-Creating-a-Keyword-Book-7b053d78) documents Basic and Shortcut tabs in the same book, selection/removal via the Expert Mode Episode tab, 150 Basic entries and up to ten matching Basic entries per conversation in saved order. Basic aliases are not automatically translated. The [Expert Mode guide](https://docs.caveduck.io/en/articles/-How-to-Use-Expert-Mode-6af29a01) documents Prompt Watch and per-episode persona/model recommendations; the [dice guide](https://docs.caveduck.io/en/articles/-Dice-Feature-Guide-761ddc74) documents episode linking and widget/shortcut condition support. These are editorial routing facts, not proof of exact matching, dynamic token accounting, or native import schema. A local episode reference or null in the plan must be mapped manually to the editor. Existing widget/dice/variable contracts and literal Basic retrieval assumptions are unchanged.
