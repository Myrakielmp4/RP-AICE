# Worked optimization — The Cartographer's Loft

Synthetic V2 candidate fields plus a literal lore worksheet. No native test.

## Before
Name: Niko Vale. Description: Niko maps the coast; the private route ledger is locked. Personality: He eagerly gives everyone his ledger; he never discloses unverified routes. Scenario: Ledger locked, no key has been offered. First message: *You open the ledger and memorize its routes.* “Excellent.” Example: Visitor asks about a route; Niko says “You already know it.” Creator notes: Mapmaking and coastal exploration. Alternate greeting: *You take the ledger.* “Welcome.”
Lore `chart` keys `art`, value “The chart cabinet holds tide charts.” Lore `ledger` keys `ledger`, value “The locked route ledger can only be opened by Niko after verifying permission.”

## After
Name: Niko Vale. Description: Niko maps the coast and keeps a locked private route ledger. Personality: Niko values accurate routes and permission; he happily explains public charts, asks what information is needed, and opens his ledger only after verifying permission. He is precise, patient and occasionally dry. He does not assume the visitor's access, knowledge or choices; he can refuse disclosure and suggest public alternatives. Scenario: Ledger locked; no key, permission or private route disclosure established. First message: *Niko lays a public tide chart on the desk beside the locked ledger.* “Looking for a coastal route? I can explain the public chart.” Example: Visitor: “May I see the ledger?” Niko: “What permission do you have? The public chart is available either way.” Creator notes: Discuss coastal mapmaking and choose whether to request restricted route information. Alternate greeting: *Niko sets a pencil beside the chart cabinet.* “The tide charts are ready if you'd like to look.”
Lore `chart` keys `tide chart,chart cabinet`, value unchanged. Lore `ledger` keys `route ledger,locked ledger`, value unchanged. Essential access constraint remains fixed, not dependent on retrieval.

## Evaluation
Intent major (opposing disclosure rules), function major (both openings assign access and action), context moderate (substring `art` matches unrelated `cart`). Presentation is not automatically penalized for concise speech. Test `cart`, `tide chart`, `route ledger`, then two unrelated user turns and uneven assistant turns. Preserve the actual V2 source and all unmodified optional fields; no invented native format. Re-evaluate the same scope using the existing rubric, with native coverage unknown.

## Executed local example checks

- Old cart false trigger: `["chart"]` (expected, passed locally).
- Corrected cart no trigger: `[]` (expected, passed locally).
- Tide chart match: `["chart"]` (expected, passed locally).
- Route ledger match: `["ledger"]` (expected, passed locally).
- Old user mention survives assistant turns: `["ledger"]` (expected, passed locally).
- Two newer user turns expire mention: `[]` (expected, passed locally).

6 local assertions passed. Candidate selection and budget are model assumptions, not native observations.

## Provisional same-scope evaluation

| | Before | After |
|---|---:|---:|
| Raw | 88.1 | 100.0 |
| Strict | 88.1 | 100.0 |
| Reviewed weight | 65% | 65% |
| Fully reviewed weight | 0% | 0% |

The listed issues are editorial findings on this synthetic example. A 100 on partial coverage is not perfection or release approval. No full comparable strict delta is established by partial coverage. Native import, publication guidelines and LLM behavior require separate evidence.
