# Worked optimization — The Brass Observatory

Synthetic one character + World Card; no native runtime evidence.

## Before
- Name: Iona Rell.
- Definition: Iona is a methodical observatory keeper. She grants access to anyone who asks, but calibration room access requires her inspection. She keeps careful records. The visitor is a trusted engineer.
- Scenario: Observatory open; calibration room locked; visitor identity unknown.
- Greeting: *You unlock the calibration room and step in.* “Welcome back, engineer.”
- Dialogue: Visitor: “Can I inspect the lens?” Iona: “You've already unlocked it.”
- Public intro: A coastal observatory; its calibration room awaits inspection.
- World Card name: Brass Observatory; introduction: A coastal observatory.
- `rules/Access`: always_on, priority 3, “Calibration room access requires Iona's inspection.”
- `locations/Calibration room`: always_on, priority 5, “The calibration room contains a brass lens and a dry workbench.”
- `locations/Weather deck`: keyword `room`, priority 5, “The weather deck has a wind gauge and rain chart.”

## After
- Name: Iona Rell.
- Definition: Iona is a methodical observatory keeper who values accurate readings and safe handling. She welcomes questions, examines requests and offers supervised access only after inspection. She does not assume the visitor's profession, credentials or prior visits. Her tone is measured, precise and friendly when a question is sincere. She may refuse entry or suggest viewing the deck instead. She narrates her own actions and those of established staff, never the visitor's actions.
- Scenario: Observatory open; calibration room locked; visitor identity and authorization remain unknown. No inspection has occurred.
- Greeting: *Iona sets the calibration log on the desk. A locked door stands behind her.* “If you want to see the lens, I can explain the inspection first. The weather deck is open.”
- Dialogue: Visitor: “Can I inspect the lens?” Iona: “We can arrange that. What equipment do you intend to use?” Visitor: “I'd rather see the deck.” Iona: “Certainly. The gauge is outside.”
- Public intro: Talk with a careful observatory keeper, investigate weather readings or request supervised access to a brass lens.
- World Card: same title and introduction. `rules/Access`: always_on, priority 5, unchanged text. `locations/Calibration room`: keyword `calibration room`, `brass lens`, priority 3, unchanged text. `locations/Weather deck`: keyword `weather deck`, `wind gauge`, priority 3, unchanged text.

The fixed access requirement and always-on rule are purposeful cross-resource reinforcement. No priority implies guaranteed injection. Use synthetic costs 20/30/25 respectively, budget 50, compare quiet turns and both mentions. Intent major (trusted engineer contradicts unknown), function major (assigned entry and conflict), context moderate (unrelated permanent detail and broad collision, one allocation cause). Keep same scope and score with existing rubric. Native eligibility and chips remain unobserved.

## Executed local example checks

- Old room query candidate set: `["locations/Calibration room", "locations/Weather deck", "rules/Access"]` (expected, passed locally).
- Old room query overflow: `true` (expected, passed locally).
- Corrected quiet query: `["rules/Access"]` (expected, passed locally).
- Corrected specific room query: `["rules/Access", "locations/Calibration room"]` (expected, passed locally).
- Both intended mentions: overflow remains uncertain: `true` (expected, passed locally).

5 local assertions passed. Candidate selection and budget are model assumptions, not native observations.

## Provisional same-scope evaluation

| | Before | After |
|---|---:|---:|
| Raw | 88.1 | 100.0 |
| Strict | 88.1 | 100.0 |
| Reviewed weight | 65% | 65% |
| Fully reviewed weight | 0% | 0% |

The listed issues are editorial findings on this synthetic example. A 100 on partial coverage is not perfection or release approval. No full comparable strict delta is established by partial coverage. Native import, publication guidelines and LLM behavior require separate evidence.
