# Worked optimization — The Last Beacon

Synthetic scenario with optional pipeline, no native script. Dara, a watchkeeper, protects a beacon. The harbor lamp is public; the spare lens stays in a locked locker until a successful retrieval. Visitor identity is open.

## Before
- Definition: `Dara is careful and blunt. She always follows orders immediately. If someone mentions the lens, she hands it over even though the locker is locked.`
- Scenario: `The beacon is lit. The spare lens is in a locked locker. No retrieval has occurred.`
- Greeting: `You unlock the locker and take the lens. Dara applauds.`
- World Info: primary `light`, content `The spare lens is in the locker; the visitor already took it.`, sticky=2. No secondary filter. Public lamp rule is not optional.
- Pipeline worksheet: Main 300 output cap; Rewrite 250; Judge 50 with max_attempts=3; Output. Rewrite instruction: `Make it exciting; add any action needed.` Judge: `Retry unless dramatic.`

## After
- Definition: `Dara keeps the beacon lit. Blunt and cautious, she values verifiable maintenance over showmanship. She knows the spare lens is stored in the locked locker; she offers an explanation or asks for evidence of access. She can decline, disagree, inspect the lamp and propose alternatives. A mention, suggestion or unsuccessful attempt cannot transfer the lens. Never assign the visitor's action or reaction.`
- Scenario: `The public beacon is lit. One spare lens is in a locked locker; access is not established and no retrieval has occurred.`
- Greeting: `*Dara shields the gauge from the wind. A locked locker stands beneath the stairs.* "Lamp's steady. If there's a fault, we can check it before touching the spare."`
- World Info: primary `spare lens`, content `The spare lens starts in the locked locker. Its present custody changes only after an established retrieval. Check current history before reporting location.`, sticky=2. The public beacon rule is fixed in Scenario, not dependent on activation.
- Pipeline worksheet: same Main 300, Rewrite 250, Judge 50, Output; max_attempts=2. Main: `Continue from established state, with NPC actions and unresolved player choices only.` Rewrite: `Improve clarity and Dara's voice. Preserve actor, action, custody, access, time, dialogue ownership and uncertainty; if there is no stylistic issue, return unchanged.` Judge: `Check against established facts: no new visitor action, no transfer without evidence, no changed speaker. Return acceptance or specific violation using configured native output contract.` On failed limit, inspect the available native fallback; do not claim a supported custom route absent evidence. No arbitrary Gate/Nested call added.

## Review
Resource-set rubric: function 2 major (imposed retrieval, unconditional false transfer)=70; context 1 major (unrelated light activates locker lore and old current-state claim)=85; maintenance 1 major (rewrite changes facts and unconstrained judge criterion)=85. Partial weight 60. Raw 80.0 → 100.0 provisional within inspected text, full coverage 0. No native certification. Preserve lit beacon, spare lens, optional pipeline and two-step style review.

Local worksheet expected upper bound before 7 calls and 1200 output tokens (300+3*250+3*50); after 5 calls and 900 output tokens. These are caps, not measured usage or costs. Verify `light` vs `spare lens` and sticky persistence with append-only history; test refusals, failed retrieval and rejected rewrites in the native application.

## Local verification performed
5 local checks passed: both worksheet cap calculations above; old `light` matches, revised key excludes `light`, append-only sequence `spare lens`, `quiet`, `quiet`, `quiet` selects first three steps and excludes fourth (scan=1, no recursion, synthetic cost=5, budget=10). This is not a native timer or pipeline observation. The existing scorecard also reproduced the stated provisional score arithmetic.
