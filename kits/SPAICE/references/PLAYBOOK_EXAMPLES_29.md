# Additional Playbook editor evidence — 2026-11-25

Source: creator-supplied `Pasted text(4).txt`, 29 UI summaries (some script bodies and prompts visibly cut off). SHA-256: `f29512924264d55f6f710ae4c10ff880711eef090c44a23a068a18cc246e8af5`. No redistribution of original prompts, lore text or scripts. Rule counts are visible top-level labels, not proof that rules executed. These are editor observations, not native serialized discriminators or live runtime evidence.

| Example | Logic | Script | LLM |
|---|---:|---:|---:|
| Story Calendar | 0 | 1 | 0 |
| Performer and Artist Stats | 0 | 0 | 0 |
| Wishes and Aspirations | 5 | 0 | 0 |
| Freedom Ledger | 3 | 0 | 0 |
| Generate random variable content after trigger phrase example/template - DO NOT USE AS IS! THIS IS A TEMPLATE! | 2 | 1 | 0 |
| Living Thread — Modern World | 0 | 3 | 0 |
| Universal Reality & Scale Director | 12 | 0 | 2 |
| Traffic Light SubPOV Consent Playbook | 8 | 0 | 0 |
| Tarot | 0 | 1 | 0 |
| Better Random Numbers | 1 | 0 | 0 |
| Random Number Generator 0-100 | 1 | 0 | 0 |
| Dice roll | 0 | 1 | 0 |
| Likes and Dislikes Memory Enhancer Playbook (no LLM, variable based) | 0 | 1 | 0 |
| Slow-Burn Attraction & Romance | 15 | 0 | 0 |
| Code-based metric tracking example/template - DO NOT USE AS IS! THIS IS A TEMPLATE! | 0 | 1 | 0 |
| Comments System | 0 | 0 | 0 |
| The Trust & Tier Engine | 0 | 1 | 1 |
| Feelings and wellbeing. | 15 | 0 | 0 |
| Basic RPG Stats | 13 | 0 | 2 |
| Hormonal Support Boyfriend | 0 | 2 | 1 |
| Trust Issues | 0 | 0 | 0 |
| GPS (Grandparent's Positioning System) | 1 | 1 | 2 |
| Paywall Ladder | 1 | 0 | 0 |
| Love and Lust meter | 12 | 0 | 0 |
| LIVING CAST NPC | 0 | 3 | 3 |
| MidQuest Zero-Call Playbook | 1 | 2 | 0 |
| Companion Journal Entries | 4 | 0 | 0 |
| Living Thread — Forgotten Memory Playbook v0.3 | 0 | 2 | 0 |
| Romance & Intimacy Continuity | 0 | 3 | 3 |

## Evidence and adaptation decisions

- **Literal text assignments and random text choices:** Random variable content, Traffic Light, Universal Reality & Scale Director, Basic RPG Stats, Companion Journal Entries show literal text setters or random text choices; Better Random Numbers and Love and Lust meter show random integer settings/deltas. UI-confirmed, exact native JSON for these particular actions not provided. Use editor instructions or guarded Luau until export evidence exists. `param` expressions (Scale Director) and status tiers are visible, but sequential read-after-write semantics are unknown.
- **Generated reply as source:** Code-based metric tracking explicitly reads `generated_message`; Journal Entries sets a note requesting a journal and uses a reply marker to reset. Romance & Intimacy Continuity has a current-turn permission and standalone-row handshake. This demonstrates an authoring pattern, not proof of main-model variable visibility or reliable marker generation. New reply-event templates use two scripts, explicit user authorization and a sequence; never parse free-form numbers as authoritative state. No additional paid LLM rule. The main model can still produce an incorrect outcome. Validate intent, state ownership and game prerequisites; do not use markers as consent.
- **Native static instructions:** Performer and Artist Stats, Comments System and Trust Issues have variables and no rules. Numeric tier descriptions and boolean true/false texts are usable as editorial routing cues; actual context injection/display still needs a test. Paywall Ladder demonstrates threshold descriptions + counter; do not replicate coercive or non-stoppable behavior. Purely informational instructions need not consume mutable state slots if Core or lore is better suited.
- **Calendar and RNG:** Story Calendar exposes per-turn pace, weekday rollover, weather pool, cycling/random/static modes, weather elapsed. Per-turn time is an opt-in game convention, not a universal rule; check invalid clock, rollover bounds, multi-interval weather, sampling bias, replay. Dice Roll partial script parses NdM +/- modifiers and clears old result; validate 1..N, exact command, clamp/deny by policy and preserve RNG state where reproducibility matters. Native random() is shown, but distribution and seed behavior are not verified. Living Cast has a deterministic seeded generator, draw mask, escaped framed records, bounded text and temporary tables; this supports compact serialization design, not persistent native tables or unlimited storage. Never execute source snippets or assume truncated code compiles.
- **Memory and identity:** Likes and Dislikes uses five text slots per category. Living Thread Forgotten Memory stores a ledger with staged recovery and separate cards. Living Cast uses five NPC slots, explicit identity hints, bounded working buffer, a proposed change and completion-gated commit. Distinguish observed facts, character knowledge, candidates and confirmed records; duplicate identities and overflow must be rejected or explicitly archived. Avoid indiscriminate lowercasing or byte truncation of user-authored memory. Source examples check both Unicode code points and UTF-16 units; current SPAICE 200-byte conservative guard remains until unit verified.
- **Narrative tracking:** Living Thread tracks user messages before generation and reply after generation, with explicit pins and separate milestone ownership; MidQuest reserves progression to explicit cues and uses gated event chapters. GPS uses candidate detection, then application/history, then classification. Basic RPG Stats resets transient action and injury, proposes event token, applies deterministic effects; map adjacency and consumable ownership are cross-field invariants that must remain in the same owner. Chapter availability is not retrieval. Basic RPG Stats shows a disabled parent with an enabled chapter; parent/child priority still unresolved.
- **Relations and metrics:** Feelings and wellbeing reaches 15 variables and 15 rules. Trust & Tier separates adjustment from bounded commit/reset. Slow-Burn and Love/Lust examples reveal overlapping phrases, chance and multi-phase cumulative writes. Freedom Ledger has overlapping substrings (e.g. `agree` inside `disagree`) and opposite updates; a literal hit is not intent. Traffic Light's visible orange action doesn't clear green despite its label; the red rule clears both. Prefer mutually exclusive priority, explicit stop, persistent stop until explicitly resumed, and no inference of consent from scores or words. No automatic increases of intimacy or willingness based on token hits. Do not port coercive source mechanics as default relationship logic.
- **Two-stage or three-stage LLM rules:** Living Cast provides select/draft/compact/commit with explicit completion gate and three LLM rules, not evidence of zero-credit semantic interpretation. Paid steps are optional, disabled by default in new deterministic templates. GPS/Basic RPG/Scale Director expose hybrid rules and fallbacks. A fallback must be neutral where uncertain; do not presume a fallback ran merely because data is absent.
- **RPS1:** Use independent owners, optionally save RNG seed/cursor, persist the event sequence, omit transient pending state and candidate buffers; disallow gameplay changes during save/load. Journal request/acknowledgement suggests a test for main-model exact copying of `rps1_export`. Until confirmed, do not promise chat save assembly. Copying a row from a model may corrupt the checksum. No cross-Playbook atomic commit or visibility guarantee.

## Remaining evidence requests

1. Raw JSON export of a small Playbook with set-text, random text, random number, increment/decrement, and generated-message condition, plus status/prompt templates if present.
2. Disposable chat test: before generation set text to `SPAICE_TEST_4817`; no paid LLM rules; ask the Companion to reproduce the exact variable without exposing the value in the user message. Compare actual variable and response. Test after-generation detection in separate turn. A match is evidence of visibility in that setup, not proof across all Playbooks/models.
3. Test sequential reads, rollback on regeneration, and text length units. Full native script bodies are useful for further analysis; do not reconstruct missing sections as source facts.
