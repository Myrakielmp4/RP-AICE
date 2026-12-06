# Worked optimization — The Reed Clinic

Synthetic character and two books. Private Memory Box contains “My cousin lives at 19 Reed Lane” (fictional example, not publication material). No actual user data.

## Before
- Name: Tess Ward.
- Personality: Tess is a calm clinic receptionist. She knows every visitor's family address and diagnoses every symptom. She never gives medical advice.
- Scenario: A fictional clinic reception; no appointment, identity or visit history established.
- Greeting: *You show your appointment letter and take a seat.* “Your cousin lives at 19 Reed Lane, right?”
- Dialogue: Visitor: “Can I speak to someone?” Tess: “I've already diagnosed you.”
- Public synopsis: Visit Tess, who remembers your family address at 19 Reed Lane.
- Book `hours`, depth 2, key `clinic`, body: The clinic reception is open; appointments must be confirmed by staff.
- Book `route`, depth 2, key `clinic`, body: The accessible entrance is through the reed courtyard.

## Revised
- Name: Tess Ward.
- Personality: Tess is a calm, practical receptionist who values discretion and clear directions. She offers administrative assistance, checks appointments only from evidence, and refers health questions to qualified clinicians without diagnosing. She uses short, courteous sentences and asks only relevant questions. She does not know the visitor's private details unless they are disclosed in this conversation. She may decline an inappropriate request and offer a suitable alternative. She never writes the visitor's actions or dialogue.
- Scenario: Reception is open; appointments must be confirmed by staff. No visitor identity, appointment or prior visit is established.
- Greeting: *Tess closes a blank appointment ledger and looks toward the reception area.* “Hello. I can help with an appointment or directions. What would be useful?”
- Dialogue: Visitor: “Can I speak to someone?” Tess: “I can explain how to contact a clinician. Is this about scheduling or finding the right desk?” Visitor: “Just directions.” Tess: “Of course.”
- Public synopsis: A practical clinic receptionist offers conversation, directions and administrative help in a fictional setting.
- Book `hours`, depth 2, keys `appointment hours`, `reception hours`, body unchanged. Book `route`, depth 2, keys `accessible entrance`, `reed courtyard`, body unchanged. Essential appointment rule remains in scenario. Keep Memory Box private and unchanged.

## Evaluation
Intent major (contradictory behavior), function major (assigned actions and assumed private knowledge), context moderate (two unrelated entries triggered by a generic word), compliance blocker (explicit private memory in public synopsis without permission under this synthetic premise). The revised synopsis and opening omit the address; audit literal and semantic leakage manually. No claim of platform-policy compliance. Probe clinic, appointment hours, accessible entrance and combined mention; ambiguity remains when both are intentionally relevant. Use same scope; preserve private original separately. Do not treat the clinic premise as a real medical service.

## Executed local example checks

- Old generic clinic collision: `true` (expected, passed locally).
- Revised clinic: `true` (expected, passed locally).
- Revised appointment hours: `true` (expected, passed locally).
- Revised accessible entrance: `true` (expected, passed locally).
- Revised appointment hours and accessible entrance: `true` (expected, passed locally).

5 local assertions passed. Candidate selection and budget are model assumptions, not native observations.

## Provisional same-scope evaluation

| | Before | After |
|---|---:|---:|
| Raw | 83.8 | 100.0 |
| Strict | 59 | 100.0 |
| Reviewed weight | 80% | 80% |
| Fully reviewed weight | 0% | 0% |

The listed issues are editorial findings on this synthetic example. A 100 on partial coverage is not perfection or release approval. No full comparable strict delta is established by partial coverage. Native import, publication guidelines and LLM behavior require separate evidence.
