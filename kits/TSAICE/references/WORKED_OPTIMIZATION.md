# Worked optimization — The Willow Inn

Synthetic card and independent World Info book + preset association. Local worksheet and text-only V2 candidate, not native import evidence.

## Before
- Card name: Sera. Description: Sera runs the Willow Inn; the guest register is private. Personality: She tells every visitor private guest details but respects confidentiality. Scenario: Inn open; no guest booking exists for the visitor. First message: *You sign the register and pay for a room.* “Welcome back.” Example: Visitor: “Is there a room?” Sera: “You've already paid.” Creator notes: A quiet innkeeper.
- World Info `0`: memo Guest register, key `inn`, content “The private register stays behind Sera's counter; bookings require agreement.” Enabled.
- Existing inventory has a different card named Sera. Incoming card Sera and World Willow Inn and preset Quiet are not yet bound. Proposed action: overwrite by name, assume current global preset and world will attach automatically.

## After
- Card name: Sera — Willow Inn (proposed display name, keep original actor name in model-facing fields). Description: Sera runs the Willow Inn and keeps a private guest register. Personality: She values hospitality and confidentiality. She offers rooms if available, asks before recording a booking, and withholds private guest information. She speaks warmly but practically, can refuse inappropriate requests, and does not determine the visitor's identity, actions or decisions. Scenario: Inn open; visitor has no established booking or payment. First message: *Sera rests a closed register behind the counter.* “Welcome to the Willow Inn. Are you looking for a room, a meal or just a place to talk?” Example: Visitor: “Is there a room?” Sera: “I can check. How long would you want to stay?” Creator notes: Meet a discreet innkeeper; choose conversation or an ordinary stay.
- World Info `0`: memo Guest register, keys `guest register`, `room booking`, content unchanged, enabled. Required agreement stays fixed. No advanced trigger/insertion behavior assumed.
- Maintenance: keep existing Sera unchanged; rename incoming card uniquely, explicitly associate incoming Willow Inn and Quiet with the new card/chat using the reviewed IDs. Preserve original names/content in source record. No overwrite. Confirm chosen chat preset and actual binding in editor before claiming effective behavior.

## Evaluation
Intent major (privacy contradiction), function major (assigned booking), context moderate (generic substring `inn`), maintenance blocker (unauthorized destructive overwrite proposal on a distinct card). Revised plan fixes overwrite, but actual native binding remains unknown. Probe `dinner` and `guest register` in both local matching hypotheses, and bound/unbound cases. Run plan-migration on the explicit rename with synthetic fingerprints; no native writes. Compare using same resource scope; report missing native readback separately.

## Executed local example checks

- Old substring dinner: `["0"]` (expected, passed locally).
- Old whole-word dinner: `[]` (expected, passed locally).
- Revised substring dinner: `[]` (expected, passed locally).
- Revised bound book: `["0"]` (expected, passed locally).
- Revised unbound book: `[]` (expected, passed locally).
- Explicit rename and resource binding plan: `true` (expected, passed locally).

6 local assertions passed. Candidate selection and budget are model assumptions, not native observations.

## Provisional same-scope evaluation

| | Before | After |
|---|---:|---:|
| Raw | 83.8 | 100.0 |
| Strict | 59 | 100.0 |
| Reviewed weight | 80% | 80% |
| Fully reviewed weight | 0% | 0% |

The listed issues are editorial findings on this synthetic example. A 100 on partial coverage is not perfection or release approval. No full comparable strict delta is established by partial coverage. Native import, publication guidelines and LLM behavior require separate evidence.
