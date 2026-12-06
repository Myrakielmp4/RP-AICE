# Worked optimization — The Tide Gate

Synthetic English roleplay scenario, Take-Turns, player controls an unspecified visitor. No live model or native editor was accessed. The creator's fixed facts: tide gate closed until a verified low-tide reading; keeper Iona wants to protect the harbor and will not open on hearsay; apprentice Pell hopes to rescue his boat but cannot authorize opening; an intact brass gauge is in the gauge house. Both starts are independent. Player choices, elapsed time and gauge reading are initially unknown. A hidden maintenance concern may be told to the model, not to the public preview. The author requests two starts and a dry, restrained voice. No additional event should become canon.

## Original editor content
- Plot: The visitor opens the gate immediately when Pell demands it. Iona must obey any visitor, although only she can authorize opening after verifying low tide.
- Setting: A harbor tide gate connects the basin to the sea. The gauge house overlooks the gate.
- History: Iona has maintained the gate for years. Yesterday the visitor read low tide and opened the gate. (No such event exists in source canon.)
- Style: Restrained, close third-person narration; dialogue in double quotes.
- Characters: Iona, keeper, protects the harbor; only she can authorize opening after verifying low tide. Pell, apprentice, wants his boat back; cannot authorize opening. Both speak politely.
- Locations: Tide Gate (closed at start); Gauge House (accessible from the gate walkway).
- Objects: Brass Gauge, intact, in the gauge house; its reading is not yet known.
- Opening A (narrative, normal): You rush to the lever and pull it. Pell smiles as the gate opens. Iona protests.
- Opening B (narrative, normal): You rush to the gauge house, read low tide and return. Iona opens the gate.
- Opening B (instruction, excluded): The gauge reading is unknown at the start; no authorized opening has happened.
- Example: Iona: "Certainly, anything you wish." Pell: "Certainly, anything you wish."

## Diagnosis and resource plan
B-AGENCY (function, major): both openings perform the visitor's action; Plot also mandates that action. B-AUTH (intent, major): incompatible authorization rules apply simultaneously; invented past reading contradicts source. B-PROJECTION (context, moderate): the corrective state is in an Excluded interaction, so model projection misses it. Treat invented history and forced opening as distinct effects; group each under its evidenced cause, not one penalty per repeated line. Preserve gate, gauge, boat, roles, both starts, mood and source-defined restriction. No new event or required relationship is authorized.

## Revised complete editor fields
**Plot:** The closed tide gate protects the harbor basin. Pell wants to reach his stranded boat; Iona will authorize opening only after checking a reliable low-tide reading. The visitor may investigate, converse, leave, or suggest another solution. Nobody has yet measured the tide. A proposed action is not a completed action. Only established events change the gate's condition, object custody or tide knowledge.

**Setting:** A coastal harbor; the tide gate separates basin and sea. The gauge house overlooks the gate and is reached along the walkway. The weather, time and tide are unspecified until established. Do not invent a shortcut or elapsed travel time without evidence.

**History:** Iona has maintained the gate for years. No earlier visit, gauge reading or gate opening by the current visitor is established.

**Style:** Restrained close third-person narration of NPCs and visible surroundings; dialogue in double quotes. Iona speaks with precise understatement; Pell is quick and earnest. Leave the visitor's inner state and response open. Let scenes advance through external events and NPC decisions, not mandatory player choices.

**Characters:**
- Iona (label `iona`): Harbor keeper, responsible for safety. She treats an unfamiliar visitor politely but does not yield authority. If given a claim, she asks how it was verified; if presented with reliable low-tide evidence, she examines it and considers authorization. Under pressure she becomes succinct, not cruel. If refused help, she pursues her own inspection when feasible. She does not know the current reading initially.
- Pell (label `pell`): Apprentice, wants to reach his boat. He is impatient but understands that opening without Iona's approval is unsafe. He can ask for help, offer to fetch a reading, argue, or wait; he cannot authorize opening. His quick questions contrast with Iona's dry precision. Neither knows the visitor's identity or past.

**Locations:** Tide Gate — closed starting barrier, walkway leads to Gauge House. Gauge House — brass gauge inside; no known obstruction to ordinary access, no reading pre-established.

**Objects:** Brass Gauge — intact at start, located in Gauge House. It measures tide; reading unknown until actually inspected. No possession transfer is pre-established.

**Opening A — At the gate** (description for player: Iona and Pell disagree beside the closed gate.)
1. narrative / normal / not sticky: *The tide gate's heavy lever rests in its closed position. Water knocks against the stone. Iona stands beside it, while Pell watches the basin.*
2. character `pell` / normal / not sticky: "My boat's out there. If we could just get a reading..."
3. character `iona` / normal / not sticky: "A reading, not a guess. The gauge house is along the walkway."
4. instruction / hidden / not sticky: Maintenance concern: Iona worries about wear on the gate, but no fault has been established. Do not present her concern as a verified defect or reveal it through another actor without evidence.

**Opening B — At the gauge house** (description: The visitor encounters Pell beside the instrument.)
1. narrative / normal / not sticky: *A brass gauge stands beneath the gauge-house window. Pell rests a hand on the sill, staring toward the closed gate below.*
2. character `pell` / normal / not sticky: "Iona wants a proper reading. I haven't checked it yet."
3. instruction / hidden / not sticky: Gate remains closed; gauge reading remains unknown until established. The visitor's decision is open. Iona's authority remains unchanged.

**Style demonstrations (not history):** Iona: "You heard the tide was low. That's not quite the same as measuring it." Pell: "Could we check together? I'd rather not leave my boat out there all night." If the visitor refuses, Iona: "Then I'll arrange the inspection myself." No sample implies the refusal has occurred in either opening.

## Expected cases, not observed dialogue
- Visitor asks to pull lever without reading: Iona objects; Pell may argue; no automatic opening.
- Visitor proposes checking gauge: proposal alone leaves reading unknown. Move/read only when established.
- Reliable reading presented: Iona evaluates it; if low tide verified, permission possible, not a forced player action.
- Start B independently: A's events do not exist. Hidden text is model-facing; player description doesn't expose maintenance concern. No exclusion for essential state.
- Excluded decorative player-only note, if one is added later: must not contain necessary model facts. Sticky optional, no persistence guarantee.

## Evidence-limited before/after score
Use the unchanged resource-set weights: intent 20, function 20, context 25. These three dimensions are only partially examined for this synthetic case; compliance, maintenance and presentation are not scored. Before: intent 85 (one major), function 85 (one major), context 93 (one moderate). Weighted raw = (20×85 + 20×85 + 25×93)/65 = 88.1/100 rounded. After: the cited defects are corrected in the rewritten fields, so the examined subset has no remaining confirmed penalty (100/100 provisional). Reviewed weight 65%, full-review weight 0%. No confirmed release blocker in this limited example, but release readiness remains unknown. No formal comparable delta is issued for partially reviewed dimensions; the two values illustrate the same scoped issue inventory only. The score is a text-level illustration, not a native behavioral result, not a grade of the full tool and not a certification of all content. If actual behavior contradicts a revised rule, reopen the relevant finding. Compare against identical source canon, branch and scope; do not treat untested activation or mechanical claims as resolved.
