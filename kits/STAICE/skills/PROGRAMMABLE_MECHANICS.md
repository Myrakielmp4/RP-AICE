# Confirmed-snapshot programmable mechanics

Use alongside `GENERIC_SEMANTIC_LORE.md`, `MECHANICS_LIFECYCLE.md`, existing native review, free-only and context gates. These are bounded authoring templates, not an always-running URE or a universal state engine. Select relevant recipes, confirm input facts and units, then produce only the native resource. Never infer events, elapsed time, actions, purchases or relations from callback counts or model prose. A calculation is a proposed result, not a confirmed event or canonical update. Distinguish actor/branch/epoch; never include private state in a public template. Only use numeric relationship scores for explicitly chosen game mechanics, never infer feelings or consent from scores. Unit choices are fictional gameplay parameters, not physiological guidance.

| Recipe | Inputs | Result |
|---|---|---|
| clock | minute of day 0–1439, elapsed minutes | minute of day modulo 1440 |
| elapsed | total and additional elapsed minutes | cumulative minutes (separate day/calendar conventions) |
| travel | metres and metres/minute | whole minutes; reject nonintegral duration pending rounding rule |
| scale | centimetres and positive integer factor | scaled centimetres; no inferred mass or biology |
| needs | available points and used points | remaining points, floor zero |
| trade | balance, unit price, quantity in minor currency units | remaining balance; reject insufficient funds |
| inventory | count, removed items | remaining count; reject insufficient stock |
| progress | experience and earned XP | total XP; no automatic level thresholds |
| relation | current 0–100 score, signed delta | bounded directional score; no reciprocal update |

Use a current confirmed snapshot for each calculation. Derive days separately from total time if needed; no calendar rules assumed. Multiple recipes can describe the same event, but do not assume atomicity or shared storage. Choose a unique actor/scope for each resource; one result per recipe in this bounded composer. Inputs are exact integers with conservative local authoring bounds, not platform limits. Fractional geometric scaling, nonuniform or leap calendars, fresh RNG, stateful transactions, automatic event handlers and restores remain separate design tasks. The extensions below cover explicit fixed calendars and whole-unit rounding only. No external API or dependency. The optional helper `programmable_mechanics.py` exposes `catalog()`, `calculate(id, inputs)` and `compose(rows)`; manually implement the same workflow in chat when execution is unavailable. `templates/programmable-mechanics/` contains the worked nine-recipe request object (`recipes` array; pass this array to `compose`) and native candidate. Only the native payload is a deliverable candidate, not the request or QA report.

## Extended recipe catalog — 16 additional choices

| Recipe | Inputs and convention | Output |
|---|---|---|
| custom_clock | minute within day, elapsed minutes, positive minutes/day | rollover minute |
| calendar_year | zero-based elapsed day index, positive fixed days/month and months/year | one-based year |
| calendar_month | same calendar inputs as year | one-based month within year |
| calendar_day | same day index and fixed days/month | one-based day within month |
| deadline | current and due minutes from same epoch | remaining minutes, floor zero |
| travel_ceil | metres and metres/minute | duration rounded up to whole minute |
| grid_distance | confirmed absolute x/y/z differences in equal grid cells | Manhattan distance, no obstacle/pathfinding model |
| scale_area | original cm², positive integer uniform linear factor | area multiplied by factor² |
| scale_volume | original cm³, positive integer uniform linear factor | volume multiplied by factor³ |
| mass | volume in cm³, supplied density in mg/cm³ | mass in mg; only uniform supplied density |
| mana | available and cost in fictional points | remaining mana; reject overdraw |
| dice_total | same die sides (2–1000), two confirmed face values, signed modifier | sum with modifier; no new roll |
| probability | chance 0–10,000 basis points and confirmed sample 1–10,000 | 1 if sample <= chance, otherwise 0 |
| action_margin | confirmed signed total and difficulty | signed difference; zero is a tie, define success rule explicitly |
| level | confirmed XP and positive fixed XP interval | 1 + floor(XP/interval) |
| quest_remaining | total and confirmed completed objectives | remaining count; reject excess completion |

Use the same epoch for calendar and deadline inputs; the calendar is uniform with no leap days or varying months. Do not mix units, invent density, infer diagonal routes or treat calculated geometry as a physiological model. A probability outcome requires an independently supplied uniform integer sample for the stated distribution; the template neither generates nor verifies randomness. Keep one confirmed draw per event and reuse it across retries; no automatic draw or reroll. The two-die total similarly requires valid recorded faces; no advantage/disadvantage assumption. XP level uses a constant interval, not a game-specific progression table. Quest completion and spell use are player-/GM-confirmed inputs, not actions caused by computation.

For nonnegative a and positive b, floor/ceil division is expanded to multiplication, signed offset, division and nearest-integer rounding of `(2a ± (b-1))/(2b)` (minus for floor, plus for ceil). No half-integer tie is possible for bounded integer inputs. Python reference uses exact rational arithmetic; JS uses Math.round; STscript uses documented `/round` (https://docs.sillytavern.app/usage/st-script/, arithmetic section consulted 2026-11-30). No undocumented floor/ceil command or fresh random operation. All intermediate integers stay within JavaScript safe integer range; largest scaled volume is 10^15 cm³. These are authoring bounds, not native limits.

`templates/programmable-mechanics/extended.request.json.example` and `extended.native.json.example` demonstrate the 16 new recipes. The previous nine-recipe example is retained unchanged. Select only required recipes; the combined 25-recipe catalog is not a recommended always-on prompt. No automatic quest transitions, event scheduling, restore or canonical writes.

## SillyTavern native route

Official STscript language reference inspected 2026-11-30: https://docs.sillytavern.app/usage/st-script/ — numeric slash operations, pipe macro, local variables and manual Quick Replies. Existing `references/AUTOMATION_COMPATIBILITY.md` supplies the V2 envelope. The generated Quick Reply set contains manual calculations only, no automatic flags, automation IDs, generation or send commands. Results appear via echo, not automatically in the model prompt. Review exact installed parser and enable the set only in the intended disposable chat. Do not rely on invalid numeric commands returning zero; authoring validates before generation. The existing generic script-effect checker intentionally marks math commands outside its verified subset unknown; this is not a native syntax error or a reason to bypass review.

Optional `manual_snapshot(scope, id, inputs)` returns separate inspect and absolute-set commands for a uniquely named local chat variable. Verify key ownership and current value before explicit commit; inspect after commit. Rebuild stale commands after each event; repeated absolute writes of the same result are not relative increments, but an old command can overwrite a newer value. Do not claim automatic rollback, atomicity or replay safety. After swipe/edit/branch freeze state and reconcile against a confirmed snapshot; manually correct only with authorization. Never treat an echo or variable assignment as actual model injection. Use an approved persistent prompt field or explicitly communicate the confirmed result, and check assembled context. STscript arithmetic is checked locally against a restricted numeric model, not the native parser or runtime.


## Linked confirmed snapshots — 34 recipes total

Nine added arithmetic recipes (fictional game parameters, not real physiological or chemical guidance):

| Recipe | Inputs | Output |
|---|---|---|
| resource_drain | confirmed minutes, fictional points/minute | consumed points |
| resource_recovery | current points, gain, maximum | bounded reserve; invalid initial reserve rejected |
| mana_recovery | current mana, gain, maximum | bounded mana |
| body_capacity | authored geometric volume cm³, fraction in basis points 0–10,000 | floor of selected volume fraction in cm³; not actual anatomy |
| concentration | confirmed solute mg, positive final volume cm³ | whole mg/cm³ rounded down; no reaction or mixing prediction |
| weight | mass mg, supplied integer acceleration m/s² | microNewtons; no inferred gravity |
| temperature_delta | ambient and reference °C, signed integers | signed temperature difference |
| skill_modifier | signed base, skill and equipment modifiers | combined modifier |
| quest_gate | remaining counted objectives | 1 when zero, otherwise 0; not authority to unlock or complete a quest |

Use `compose_linked(request)` on an internal object with exactly `scope` (world, branch, actor, epoch, all explicit nonempty strings) and `recipes` (1–64 ordered rows). Each row has a unique lowercase identifier `key` (letter followed by up to 23 lowercase letters, digits or underscores), recipe `id`, and `inputs`. Each named input is an exact bounded integer or an explicit `{ "ref": "earlier_key" }`. Only supported semantic channels may link: duration is distinct from clock display; mana is distinct from generic needs or relation points; volume, mass, XP, modifiers, confirmed roll totals and remaining objective count have separate channels. Other connections require a reviewed literal. Use same epoch, units, resource identity and calendar convention. References assert identity; the helper cannot prove it from equal values. One actor per snapshot. No automatic unit conversion, arbitrary expressions, forward/self/cyclic reference, or duplicate key. Revalidate each resolved input against the existing recipe bounds; large upstream values may be valid outputs but invalid downstream inputs. Read-only projections can share an upstream result. A reserve result may feed only one successor reserve-changing calculation, preventing declared parallel spend/recovery forks. Separate alternative branches; chain successive proposed changes. Separate literal roots can still describe the same pool, so check actual ownership and state identity manually with `MECHANICS_LIFECYCLE.md`.

The linked result reports resolved inputs, values and explicit links, and uses the existing native generator with resolved constants and unique labels. Dependencies are resolved **during authoring**, not live on the platform: regenerate the entire candidate after any changed input. No automatic writes, transactions, event authorization, native state persistence, save/restore, arbitrary rule execution or model-derived event inference. The output is a proposed snapshot, not an action. Use confirmed actions, compare with current authoritative state, reconcile branch and epoch, keep a confirmed checkpoint, and apply any intended state update via the existing separately reviewed manual workflow. Never replay a spend from a calculated result, count regeneration as an event or expose private checkpoints. Quest gate only checks the count, not specific prerequisites. The linked request and generated native example are in `templates/programmable-mechanics/linked.*.json.example`. They are internal authoring witnesses; no mandatory annex in native delivery. Scope metadata stays internal. No new native commands, runtime dependency or entitlement claim.


## Confirmed action journal — stateful authoring simulation

Use `simulate_actions(request)` when several confirmed actions must share one state authority rather than independently calculating resource values. This is an optional assistant-side simulator, not a native game engine. A request has exactly `scope`, `initial`, `actions`, `events`. Scope is world/branch/actor/epoch; an initial snapshot has `minute`, `resources` (unique lowercase IDs, each with integer `value`, `capacity`, explicit `unit`), and `flags`. This bounded profile starts without active effects or cooldowns; do not silently initialize an ongoing session with missing state. Recover its original journal or retain the unresolved state. Every declared action has `duration`, `changes` (signed integer delta by resource ID), `requires` (all flags required), `grants` (flags added), `cooldown` and `effect` (null or `{ "id": "ward", "duration": 5 }`). All duration fields are fictional story minutes. Resource units and ownership are authored declarations. Validate actual identity and authority with the lifecycle and coherence skills.

Each event has a unique `id`, declared `action`, and expected `revision` (number of previously accepted transitions, initially zero). Supply only explicitly confirmed events; never derive player decisions from assistant prose. Evaluate prerequisites, cooldown and nonstacking effect conflict at action start, check all resulting balances and time bounds before any game-state update, then apply all deltas together and advance time. Effects and cooldowns expire at or before the end time; newly applied effects/cooldowns start at completion. Over-capacity gains are rejected rather than silently clamped; use a different explicit action when saturation is intended. Flags only accumulate. The simulator models simple all-of prerequisite chains, not a general quest engine, conditional code, effects on statistics, arbitrary stacking or pathfinding. All events are serial. A blocked event changes no game state; its ID remains recorded in this replayed journal. An exact repeated event is a no-op even if its original attempt was blocked; a changed payload with the same ID is an error. Retry with a new explicitly confirmed event ID and current revision. No automatic time advance, random draw, cost, recovery or quest completion outside authored rules.

The result includes an internal candidate snapshot, event statuses and prefix checkpoints. `verify_checkpoint(request, checkpoint)` reconstructs the exact prefix using the original baseline and rules and checks its baseline, rolling journal and state digests. It returns a reconstructed snapshot, not a native restore command. Hashes detect ordinary divergence but do not authenticate the source or authorize restoration. Retain the complete journal prefix to preserve replay protections; never use the final snapshot as a second independent initial authority. A different branch/epoch or changed rules needs separately reviewed migration. Do not copy the journal, hidden flags or effect records into model-visible context automatically. Limit the native projection to relevant confirmed values and use existing read-only calculation generators or separately reviewed manual absolute writes when supported. No additional native schema, required annex, installation or external dependency. All existing 34 recipes and native candidates remain unchanged. Internal limits: 128 resources/actions, 256 distinct flags, 512 events, minutes and resource bounds 0–1,000,000. These are authoring limits, not platform limits.

Worked example: `templates/programmable-mechanics/actions.request.json.example` and `actions.result.json.example` include a confirmed ward cast, duplicate event, blocked cooldown, rest with expiry, a blocked gate, key purchase and a subsequent gate unlock. Compare against `mechanics_lifecycle.py` for actual captured native observations; synthetic results cannot certify persistence, free access, policy or native behavior.
