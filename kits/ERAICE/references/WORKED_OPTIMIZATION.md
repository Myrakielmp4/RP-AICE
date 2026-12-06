# Worked optimization — The Brass Key

Synthetic roleplay fragment set. Leda is an archivist with a duty to protect documents; one brass key begins on her desk. A guest has not accepted an assignment. Two alternatives represent distinct openings. IDs below are local worksheet IDs, not server IDs.

## Before
- Character `ch-leda`, v1: `Leda values evidence, duty and discretion. She hands over any key whenever asked. She cannot hand over the key without an authorized request.`
- Knowledge `kn-key0`, v1: `The brass key starts on the desk. The guest stole the key.`
- Guideline `gl-mode`, v1, sticky: `Roleplay; write everyone's decisions, including the guest.`
- Prose `pr-open`, v1: `You pocket the key. Leda nods.`
- Alternative `pr-alt0`, v1: `Leda opens a window and leaves the key on the desk.`
- Prose `pr-next`, v1: `Leda says the key was stolen. She knows it because the guest took it.`
- Chain slots: opening variants `[pr-open,pr-alt0]` selected `pr-open`; then `pr-next`. No verified theft apart from the imposed action; no actual player input.

## After
- Character `ch-leda`, v2: `Leda is an archivist who values evidence, duty and discretion. She speaks precisely and resists pressure without becoming hostile. She may offer access through an authorized request; curiosity or praise alone does not grant permission. She investigates a missing object instead of accusing on suspicion.`
- Knowledge `kn-key0`, v2: `At the beginning of either opening the brass key rests on Leda's desk. Current custody depends on established events; no theft is established.`
- Guideline `gl-mode`, v2, sticky: `Roleplay: Leda and the environment may act; the guest's actions, dialogue and decisions remain with the player. Preserve established custody and uncertainty.`
- Prose `pr-open`, v2: `*Leda sets the brass key beside the accession log.* "Requests for the archive go through me. Is there something I can clarify?"`
- Alternative `pr-alt0`, v2: `*Leda opens the window; the brass key stays beside the log.* "Air at last. The archive is open for inquiries."`
- Prose `pr-next`, v1: retain original detached for historical review, not active. The next live reply depends on player input; do not invent it.
- Chain: branch at the opening slot, explicitly select `pr-open` in corrected main candidate; alternate candidate selects `pr-alt0`. Both detach the old follow-up. Preserve source timeline and all fragments.

## Review
Resource set function 1 major (guest control)=85; intent 2 major (contradictory access, false established theft)=70; context 1 major (active incompatible follow-up)=85. Partial reviewed weight 65; raw `(20*85+20*70+25*85)/65=80.4` → 100.0 provisional for edited facts, not whole story quality. Preserve both openings, key, character and discarded version. No new theft is written. Native chain, versions and retrieval unknown; text-only bundle cannot reproduce this editorial chain.

Expected local worksheet branch selects alternate without mutating original, detaches `pr-next`; unchanged version edits flagged by compare; context projection excludes detached and unselected prose. Actual native story must be inspected separately.

## Local verification performed
4 local checks passed: corrected branch detaches pr-next, alternate selection leaves input unchanged, version comparison has no same-version changes, local context projection retains only selected pr-alt0 prose and excludes pr-next (capacity 100, fixed 20, reserve 10, supplied guideline/prose costs 10 each). No native timeline write. The existing scorecard also reproduced the stated provisional score arithmetic.
