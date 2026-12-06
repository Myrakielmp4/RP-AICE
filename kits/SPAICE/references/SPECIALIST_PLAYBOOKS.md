# Specialist Playbooks (0.19)

Creator-observed isolation is the architecture, not a claim of synchronized scheduling. Each pack owns its state and sequence. No direct reads or writes between packs; no dependence on another book's rule order. Explicitly established events can inform separate domains, but human/LLM narrative interpretation is not an atomic cross-book transaction.

`specialist-list` lists six original standalone templates. `specialist-pack DOMAIN` produces an editor plan, local portfolio row, unreviewed native-shaped Playbook and Lorebook requests, plus commands and setup. Review and build separately using `build-saucepan`; manually attach the real Lorebook and configure chapter gates in the editor. No fabricated IDs for existing resources. `specialist-replay templates/specialists/isolation.request.json` runs the deterministic host-side reference for packaged commands; it does not run a chat, input code or the LLM.

| Domain | Authoritative state | Limits of this initial template |
|---|---|---|
| stats | strength, agility, intellect | one subject, 0–100, confirmed training only |
| relations | trust, affinity | one pair; no consent or automatic behavior |
| combat | HP, stamina | one combatant, already-resolved damage/costs; no attack resolution |
| techniques | six learned slots | bind names and effects in authored lore; no costs or usage tracking |
| tournament | wins, eliminated | one entrant, three-win single-elimination example |
| evolution | stage | one creature, linear path 0–3, not canonical species data |

All have one sequence variable (0–1,000,000), one before-generation script, one associated lorebook and no LLM rule. Commands are exact standalone `[sp:DOMAIN=N:OP:AMOUNT]` messages, positive decimal integers only. N must be next accepted sequence in that domain. Invalid/replayed/no-op commands do not consume sequence or mutate state. Training and relationship changes reject bounds violations; combat damage and healing clamp, stamina expenditure rejects insufficient stamina. Techniques require an actual changed slot. Tournament terminal states reject new results. Evolution increments only one stage at a time. The operator must confirm underlying events before issuing commands. No guarantee native regeneration/branching preserves state. A numeric score never establishes player consent, choices or emotions. Actual names, stats, rules and limits require canonical customization. Do not instantiate several copies of a pack with the same command namespace; adapt namespace and semantic ownership first.

## Portfolios
`templates/specialists/` provides dating, tournament and creature RPG portfolio designs, plus an isolation replay. They are authoring examples, not full game systems. Stats here are independent training attributes; if a combat system needs these attributes to calculate attacks, merge relevant mechanics into its authoritative combat domain instead of assuming inter-book access. Techniques and tournament records use only already established outcomes. A creature RPG needs additional work for multiple entities, branching evolution, species data, encounter/capture, inventory and actual combat resolution. Do not duplicate persistent facts between domains.

## Validation needed in Saucepan
A real multi-Playbook chat test with separate same-named local variables, rule phases, replays/regeneration/branches, actual attached Lorebooks/gates and any native cap on number of active Playbooks. Confirm state visibility and whether a book's generated context is seen by the others; do not infer a data bus from narrative visibility.
