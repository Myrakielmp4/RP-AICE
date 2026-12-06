# Native Playbook research — 0.7.0-alpha

This research track intentionally explores plausible shapes, as requested by the creator. It does **not** turn guesses into the normal native contract. Read PLAYBOOK_NATIVE_EXPORT.md and PLAYBOOK_GUIDE_V2.md first. Evidence tiers: `observed_shape` means the surrounding JSON shape is in the supplied export, not that the newly authored code has run; `inferred` means at least one field/value or its usage has not been established. All probes are private, disposable, and unverified.

## Evidence and hypotheses
Source A: complete creator-supplied export (2026-11-24). Source B: Muffinchops V.2 guide supplied by creator. Source C: https://www.reddit.com/r/SaucepanAI/comments/1xus3dx/playbook_and_time_tracking/ (community discussion, November 13–14, 2026; accessed November 24). C corroborates the existence of a generated companion message predicate and the use of `param` in expressions, but does not publish its exact discriminator or a full native YAML. It reports edits/continues do not rerun rules: verify in actual chats. Public search did not reveal complete schema for gating, LLM rules, scenarios or templates. No undocumented API calls were made.

| Probe | Basis | Question |
|---|---|---|
| control | A | Literal marker condition and boolean set |
| expression | A/B/C | Bounded `param.counter` arithmetic |
| luau | A/B | `user_message`, `state`, literal string.find, update table |
| text_set | A analogy | Does text use `{type:"text",value:"..."}`? |
| boolean_condition | A analogy | Does boolean variable condition use `equal` and boolean value? |
| text_condition | A analogy | Does text variable condition use `equal` and text value? |
| numeric_gte | A analogy | Does numeric variable condition accept the observed count operator? |
| generated_message | C + A naming analogy | Is `generated_companion_message` the actual discriminator? |
| gate_enable_if, gate_disable_if | B polarity; field names inferred | Can a chapter hold `enable_if`/`disable_if` with a condition object? Does inherited default work as expected? |
| llm_rule | B mechanism; schema inferred | Is `type:llm` with `prompt` and `actions` meaningful? This is a high-uncertainty hypothesis, not a known API. |
| starting_scenario | B mechanism; schema inferred | Does the preset contain id/name and a `starting_context.variables` map? |
| status_template | A null, B optional string | Does literal string persist and render? |
| prompt_template | A null | Is a literal string accepted and how is it used? |

No template placeholder language is assumed; establish literal behavior first. No additional operator/speaker enum is claimed. The condition syntax of gates and LLM actions is deliberately experimental. Use the Simple Mode UI first where possible. Never assume the editor actually evaluated a field just because a JSON import succeeded.

## Running
`python spaice.py playbook-probes templates/playbooks/probes.request.json` generates a report with one full JSON candidate and definition-only JSON per probe, instructions and local findings. `object_ids` may provide a distinct valid UUID per named probe. Otherwise each object receives a new mirrored UUID. Attachments must be supplied as one current test lorebook manifest `{id,name,access_level,chapters:[{id,title}]}` with exactly one selected real chapter; no fake references. The default request leaves gates blocked. Do not use real secrets or public production companions.

1. Import/create the control in a disposable private editor first. If root `id` causes rejection, paste only the definition into Advanced Mode or compare with an editor-generated export. `id` is the creator's local convention, absent in the observed backup. Definition-only JSON is valid YAML syntax in principle, but editor acceptance is not tested; if needed use the editor's own YAML export and copy fields.
2. Compare before/after state and repeat positive, negative and boundary cases from fresh state. Confirm expected field survives re-export with matching meaning, not merely syntax. Gate tests need current attachment IDs; verify book/chapter state in UI and then real semantic retrieval separately. 
3. LLM rules are not evaluated by Logic Tester; use editor-created rule and re-export. No paid calls unless explicitly authorized. For templates, observe rendered state/context and re-export. A missing field after re-export or unchanged behavior is a failed hypothesis even if import succeeded.
4. Save canonical re-export plus observed outcome and exact validation error if any. Update native evidence and tests only after confirmation; unknown forms remain ordinary builder blockers. Do not create an inferred operator enum or remote schema by extrapolation alone.

The local probe generator never executes Lua/Luau or invokes a model. `math.min` and `string.find(...,1,true)` are conventional Luau patterns, not independently tested on Saucepan. No official import test or real Logic Tester run. The full bundle is an authoring/development utility; deploy only individually reviewed native Playbooks after confirmation.
