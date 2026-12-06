# Worked optimization — The Beacon Road

Synthetic English World plus optional StoryEngine design. Canon: guide Tessa wants to keep travelers safe, mechanic Oren maintains the beacon; only Oren knows the repair procedure. A lantern starts with three charges, maximum five, each confirmed use costs one, no use when empty. An explicit player command is the intended operation if an engine is attached; merely discussing light does not spend charge. World and character-hosted conversations are distinct. No automatic refund, free travel or assumed party. Two independent openings. This example uses the existing local design subset, not native import.

## Original fields and mechanics
World title: Beacon Road. Premise: The player automatically follows Tessa to the beacon and spends one charge every time the lantern is mentioned. Setting: Road connects shelter and beacon; lantern begins with three charges. Cast: Tessa knows every repair secret; Oren repairs the beacon. Locations: Shelter, Road, Beacon. Travel plan: instantly arrive at beacon when it is mentioned. Lore: `light` => "Lantern has three charges now; Oren's repair steps are known to all." Openings: A "You follow Tessa, ignite the lantern, and arrive." B "You arrive at the beacon and ignite the lantern." Engine: charge 3, min 0 max 5; a command spends one; an after rule also spends one when narration discusses light (unsupported semantic trigger in the local subset). Display sets charge to 3 whenever rendered.

## Diagnosis
W-AGENCY (function, major): both openings and travel rule perform unchosen actions. W-SCOPE (intent, major): repair knowledge and world/character scope are mixed, contradicting source. W-STATE (context, moderate): fixed lore and display reset compete with the intended state owner; duplication adds inconsistent injections. Separate one actual operation from prose and UI. The unsupported semantic trigger is rejected by design, not claimed executed. Preserve charge capacity, cost, beacon route, actors, openings and optional attachment.

## Revised complete World fields
**Title:** Beacon Road

**Premise:** The beacon is accessible from the road, but Tessa favors safe travel and Oren must evaluate repairs. A lantern provides limited light; a confirmed use costs one charge. The visitor chooses whether to travel, seek help, use light or stay. No travel or consumption is implied by discussion.

**Setting:** The shelter connects to the beacon along a coastal road. Darkness may make travel harder, but no exact weather, distance or elapsed time is pre-established. Travel requires an established departure and arrival; no teleportation. Tessa can propose routes and decide her own actions. Oren alone knows the detailed repair procedure until he communicates it. At a fresh start the lantern has three charges, max five; if the optional engine is attached, its observed state owns the numerical value. Without it, track established consumption in narrative with uncertainty, not fabricated receipts.

**Start location:** Shelter (A); Beacon exterior (B). Each is independent, no prior travel implied. If actual editor requires one world start location, use distinct scenario configuration for B or documented greeting controls; do not silently assume override support.

**Cast:** Tessa — cautious guide, practical voice; asks about visibility and plans before departing; respects refusal, can investigate independently, does not know technical repair steps. Oren — methodical mechanic, clipped diagnostic questions; wants a working beacon; explains only what he knows and has inspected; a proposed repair is not completion. Neither knows the player's identity or history by default.

**Locations:** Shelter — protected rest location with road access. Road — only established route between shelter and beacon, weather/travel time unknown. Beacon — exterior accessible from road; internal repair access depends on Oren and established conditions.

**Travel plan:** Establish departure, route, actual elapsed time and arrival. No player movement from narration alone. Keep actor presence and lantern custody explicit. For failed or interrupted travel, retain last established location; if state unknown, ask or describe uncertainty.

**World lore:** `Beacon maintenance` — intended aliases `beacon mechanism`, `beacon repair`; content "Oren knows the detailed beacon repair procedure. Tessa can discuss safety but cannot supply that procedure without learning it." `Road geography` — aliases `coastal road`, `shelter route`; content "The coastal road connects the shelter and beacon. Travel time and visibility depend on established conditions." Keep critical actor knowledge and state-owner rule in fixed fields; no live charge value in lore. Native activation still needs observation.

**Opening A:** *The shelter door rattles in the breeze. Tessa sets a lantern on the bench, its light off.* "The road's there when we're ready. We can check our equipment first."

**Opening B:** *Oren kneels beside a closed beacon access panel. A lantern rests on the nearby ledge, unlit.* "The mechanism needs an inspection. No point spending light until we know what we're looking for."

## Local StoryEngine design for optional world attachment
Use actual editor declarations and verify the host and caller controls. This is a local design example; no native script body or import is claimed here. The existing compile-command subset may be used for a guarded numeric decrement if actual documented API and attachment configuration match.

```json
{"schema":"wyaice.engine/v1","host":"world","variables":{"charge":{"type":"number","default":3,"min":0,"max":5,"integer":true}},"presets":{},"rules":[],"commands":[{"id":"use_lantern","caller":"player","parameters":{},"when":{"var":"charge","op":"gt","value":0},"actions":[{"kind":"add","var":"charge","value":-1}]}]}
```

The command is the only mutation for consumption. No duplicate rule or reset on render. Handlebars status should read the declared scalar using the existing documented rendering method, never write it. Attach only to the intended world host. Player confirmation, native receipt and observed state decide whether a use succeeded. No automatic refill mechanic is introduced because none was specified. Regeneration semantics and native command mapping remain unknown; inspect them before claiming exactly-once behavior across retries.

Expected local transition trace: 3 → 2 → 1 → 0 for three accepted deliberate operations. Fourth request rejected, 0 unchanged. Unauthorized caller rejected. Discussion without command has no mutation. Separate fresh start initializes 3; no narrative reset disguised as platform reset. Non-world host must not acquire world functionality. Local design tests do not establish native journal, rendering or undo semantics.

## Evidence-limited before/after score
Use the unchanged resource-set weights: intent 20, function 20, context 25. These three dimensions are only partially examined for this synthetic case; compliance, maintenance and presentation are not scored. Before: intent 85 (one major), function 85 (one major), context 93 (one moderate). Weighted raw = (20×85 + 20×85 + 25×93)/65 = 88.1/100 rounded. After: the cited defects are corrected in the rewritten fields, so the examined subset has no remaining confirmed penalty (100/100 provisional). Reviewed weight 65%, full-review weight 0%. No confirmed release blocker in this limited example, but release readiness remains unknown. No formal comparable delta is issued for partially reviewed dimensions; the two values illustrate the same scoped issue inventory only. The score is a text-level illustration, not a native behavioral result, not a grade of the full tool and not a certification of all content. If actual behavior contradicts a revised rule, reopen the relevant finding. Compare against identical source canon, branch and scope; do not treat untested activation or mechanical claims as resolved.
