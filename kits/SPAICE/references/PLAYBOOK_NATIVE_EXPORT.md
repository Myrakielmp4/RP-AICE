# Saucepan Playbook — observed native export contract (2026-11-24)

Source: creator-supplied test export `Pasted text(2).txt` and accompanying Saucepan editor description, received 2026-11-24. Parsed complete JSON, not a screenshot or conjectured schema. Original source not distributed; `tools/tests/fixtures/playbook_observed.synthetic.json` uses synthetic identifiers, names, chapter titles and search phrases. It preserves observed shapes but replaces the editor-help expression with a simple example expression. This is a shape contract from one export, not an exhaustive API schema or a confirmed import. The supplied example is a test of available fields, not an operational narrative engine.

## Resource and definition
- Top level observed: `name`, `description`, `short_description`, `user_instructions`, `fallback_user_instructions`, `access_level`, `collaboration_type`, `definition`, `lorebooks`, `lorebook_ids`, `tags`, `fandom_tags`, `very_nsfw`, `hide_on_owner_profile`, `allow_use_as_template`, `definition_protection`, `image_id`, `image_crop_zoom`, `image_crop_x`, `image_crop_y`.
- Observed metadata values: private access/collaboration, open definition protection, empty tag arrays, false booleans, null crop fields, UUID image_id. Do not infer complete enums or requiredness from a single export. The export does NOT contain root `id` or `author_id`. New SPAICE candidates follow the user's separate UUID convention: local `id` plus matching `image_id` unless explicit overrides. Root `id` is a local extension, not an observed Playbook export field; importer acceptance requires testing. A backup revision preserves existing keys and IDs; never add an ID to an actual backup without an explicit need.
- `definition`: `variables`, `starting_context`, `rules`, `starting_scenarios`, `status_template`, `prompt_template`. Both templates explicitly null in the source. This supersedes the older guide-only suggestion that unused status_template must be omitted. Nonempty prompt_template semantics unknown. Empty starting_scenarios observed only.
- `rules`: `phase_1` (before response; 11 rules in sample), `phase_2` (after response; 1 rule). Order retained, runtime sequencing remains guide-based and needs Logic Tester verification.

## Variables
All observed variables have `id` (stable string, not UUID), `name`, `hide_from_status`, `type`, `default`. Boolean includes `true_description`, `false_description`; number includes `min`, `max`, `integer`, optional `status_tiers` of `{upper_bound,description}` and final `{description}`; text default string. Sample includes all three types. Distinguish descriptive display tiers from logic thresholds. Check bounds, finite numeric values, integer defaults, declared type, duplicate IDs, and 200-character text budget from guide. No inference that hide_from_status hides a value from the model. Dynamic text write enforcement/Unicode semantics unverified.

## Rules
Observed common shape: `{type:"logic",id:"item",label:"",condition:{...},actions:[...]}`. Stable rule IDs are strings; unique across both phases is a conservative local integrity rule. No LLM subtype present. Below are the exact discriminators and fields seen, not an exhaustive enum.

| Condition `type` | Observed fields / examples |
|---|---|
| `always` | no additional fields |
| `chat_length` | `comparison:"greater_than_or_equal",value:10` |
| `character_count`, `word_count` | `source:"current_user_message",comparison:"greater_than_or_equal",value:5` or 55 |
| `variable` | `condition:{type:"number",variable_id:"number_1",comparison:"equal",value:50}` |
| `current_user_message`, `previous_companion_message` | `comparison:"contains",value:"",values:["phrase"],case_sensitive:false,ignore_spaces:false,whole_word:false` (boolean flags vary) |
| `scan_messages` | same text-comparison fields plus `depth:2,speakers:"both"` |
| `chance` | `percent:50` |
| `all`, `any` | `conditions:[{type:...}]` nested |

Do not invent other operators, source/speaker values, typed variable variants or semantics of `value` vs `values`, whitespace, Unicode or message count. For literal checks preserve the native fields, verify actual behavior. `all`/`any` traversal in SPAICE is bounded to 64 levels as a local parser safeguard, not a Saucepan limit. Never interpret keyword detection as player consent or intent. Rule and action order preserved.

| Action `type` | Observed fields |
|---|---|
| `run_code` | `code` string: sample `return {}` preceded by comments describing `state.<id>` and table of updates |
| `set` | `variable_id`, `value:{type:"boolean",value:true}` or `value:{type:"number",value:50}` |
| `toggle` | `variable_id` for boolean |
| `set_from_expression` | `variable_id`, `expression` string; editor help mentions returning one value and reading `param.id` |

The supplied expression is **editor help text** beginning `Write a short Luau snippet`, not executable source. Inspect warns; builder blocks it. For a reviewed expression use a real Luau snippet (e.g. `return param.text_1` is a proposed expression based on the helper, not tested in Saucepan). Three `run_code` actions are present. The community guide budgets 3 Luau scripts; SPAICE conservatively counts `run_code` actions (not expressions) against that budget. The actual counting unit and expression limits are not established by the export. LLM rules are not in sample; their count/shape cannot be certified. A text literal set shape is inferred rather than observed and requires native evidence before the strict builder emits it.

## Lorebook references and initial state
Three separate representations coexist:
- `lorebook_ids`: ordered list of attached UUIDs;
- top-level `lorebooks`: metadata manifest `{id,name,access_level,chapters:[{id,title}]}`; no chapter text included;
- `definition.starting_context.lorebooks`: ordered list `{lorebook_id,default_enabled,chapters:[{chapter_id}]}`.

The supplied one book has 662 distinct chapter UUIDs in both lists in identical order; `default_enabled:false`. No per-chapter `enabled` field, dynamic chapter condition or chapter-toggle action is shown. Do not infer that listed chapters are initially enabled, disabled, always loaded or independently gated; preserve native representation and test initial availability and gating in editor. The sample shows that one book can refer to many chapters, not that 662 is a maximum. Content is stored in its own Lorebook, not bundled by this manifest. A manifest only checks internal membership, not ownership, remote existence or permission. Real attachments must use their supplied current UUIDs or IDs of a locally generated companion resource set subsequently rebound in the editor; never invent IDs for existing resources. Validate consistency across the three representations; on import/copy reattach and check IDs. No chapter switching schema yet observed.

## Evidence levels and release workflow
Use community guide V.2 for reported limits (15 variables, 15 rules, 3 LLM rules, 3 Luau scripts, 4 lorebooks, 20 contexts including default, 200 characters per text state), not as a verified server validator. `inspect` checks observed shapes and guide budgets, warns on unsupported variants; preserve unknown fields in maintenance. `build-saucepan` can compile a new private reviewed wrapper; it blocks known unobserved condition/action/operator forms, unknown rule types, nonempty starting scenarios, placeholder expressions and inconsistent/absent attached-book manifests. It never executes Luau or connects to Saucepan. A candidate uses native-shaped data plus root id per local UUID convention. Use editor-native templates for unknown rule forms, preserve sample fields, and verify `Logic Tester` then actual chat. Logic Tester is described as running before/after rules without client evaluation or LLM calls, so it does not certify LLM behavior or final retrieval. Still needed: an export with actual chapter Enable/Disable conditions, LLM rule, nonempty starting scenarios, non-null status/prompt template, and runnable tested Luau/expressions. Native import, remote references, retrieval, client behavior, regeneration and group chat remain unverified.

## Experimental completion (0.7.0-alpha)
See PLAYBOOK_EXPERIMENTS.md for separate speculative shapes. New checks flag additional book/chapter fields and nonempty templates as unobserved; ordinary builder blocks them pending evidence. Observed null templates remain valid.

## Stored source context inventory (2026-12-06)

For structurally reviewable native Playbooks, `inspect` includes context_inventory with known phase_1/phase_2 run_code and expression source UTF-8 bytes, explicit status visibility and text defaults, template source sizes and absent/null/declared distinctions. Unknown rule/action/phase forms remain separately identified; their cost is not included in known source totals. No inventory is emitted for a structurally blocked definition. Hidden status is not proof of hidden model context; empty template or zero phase code is not proof of zero injections. Text defaults are not live state. Compare actual assembled prompt and returned/observed data separately across before/after generation, preserving existing gate and ownership checks. Keep scopes independent; do not infer cross-Playbook sharing, order, native execution or token limits. No paid calls, new runtime or mandatory attachments.
