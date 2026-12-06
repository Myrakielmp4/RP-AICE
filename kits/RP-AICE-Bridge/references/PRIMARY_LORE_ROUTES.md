# Direct primary-platform lore migration — V 0.40.0.2026.11.29

## Scope and evidence
One immutable source can drive several reviewed drafts without an intermediate ST export. Bridge owns the conversion; JAICE, VFAICE and SPAICE own final native review, authoring, validation and activation. No new runtime or native schema. The same source inventory inside `bridge_core/lore_profiles.py` handles bounded World Info, standalone `lorebook_v3`, observed vFlip Lorebook and Saucepan chapters, as applicable to the destination. Do not treat unwrapped Character Books as standalone V3 by guessing. See `references/EMBEDDED_LORE_ROUTES.md` for direct explicit raw or embedded V2/V3 selection in the primary adapters; no manual detachment is required for the bounded subset. Retain the complete card/container and source links. The standalone envelope is defined in CCv3 (`https://github.com/kwaroran/character-card-spec-v3/blob/main/SPEC_V3.md`). ST matching, placement, scope, recursion and timed effects are documented at `https://docs.sillytavern.app/usage/core-concepts/worldinfo/` (cached technical snapshots consulted 2026-11-29). These sources do not prove destination equivalence.

Local evidence: VFAICE V 0.27.0 `references/LOREBOOK_EVIDENCE.md`, `references/NATIVE_FORMATS.md`; SPAICE V 0.60.0 `README.md`, `references/TAVERN_INTERCHANGE_ROUTE.md`; JAICE V 1.10.0 `templates/lorebooks/static-reference.json`. The VFAICE evidence describes observed field shape and incomplete behavioral evidence; SPAICE distinguishes semantic chapter retrieval from keyword activation and Playbook execution; JAICE static template is a disabled authoring reference, not a certified import or script. No new native import/export, paid/free eligibility, runtime behavior, policy verification or editor readback. Community Janitor references located in this pass are not authority for script APIs.

## Destination matrix

| Source | vFlip Write | Saucepan Lorebook | Janitor static reference |
|---|---|---|---|
| World Info (`entries` object) | Disabled Write draft | Semantic chapters | Disabled partition draft |
| Standalone `lorebook_v3` | Direct disabled Write draft | Direct semantic chapters | Direct disabled partition draft |
| vFlip native lorebook | VFAICE maintenance, not Bridge | Semantic chapters | Disabled partition draft |
| Saucepan native chapter array | Disabled Write draft | SPAICE maintenance, not Bridge | Disabled partition draft |

These are local candidate routes, not native import claims. All destinations preserve the original source separately. Keep source entry order and stable source pointers. Do not deduplicate by title or content. Disabled entries remain disabled in vFlip and Janitor; in Saucepan no disabled-state equivalent is established, so withhold them and record the omission. Source entries with known script, decorator, automation or unknown entry-kind fields are withheld with a path, not executed or translated into prose. Empty entries are withheld. Unknown extension data stays in the source; an unknown extension is not proof of safe literal behavior. Ordinary static content can still require access restrictions and knowledge gating. No automatic JS/Luau/Playbook generation.

| Control | Required review |
|---|---|
| Primary keys | Unambiguous literal suggestions only. Dynamic macros, explicit regex and ambiguous literal forms are not reused as keys/cues; review replacements. |
| Secondary keys and selection modes | Check positive and negative activation cases, including empty sets; do not assume numeric logic enum mappings. |
| Enabled/constant | Preserve disabled state or withhold; do not equate constant with semantic retrieval. |
| Case, word matching, scan scope | Test actual tokenizer/boundaries, selected history, character filters and default inheritance. |
| Probability, groups, priority | Reconcile selection versus insertion, deterministic versus probabilistic activation, missing free limits. |
| Sticky, cooldown, delay | ST counts messages and has chat/branch/reset rules; destination timing and persistence need independent evidence. |
| Position, depth, role, outlets | No numeric position transfer without a verified mapping; preserve private/public and prompt authority boundaries. |
| Recursion, token budgets, vector retrieval | Test actual trigger dependencies, global budget and selected model; no implicit recursive scanning or paid retrieval. |
| Native scripting | Route separately through `mechanics-plan` and the target's native mechanics skill; never run untrusted source or claim automatic semantic translation. |

The report distinguishes field-level control review (including individual explicit extension keys) from text transfer. Standard V3 paths refer to the full input, e.g. `/data/entries/0/extensions/sticky`. Existing Saucepan legacy routes retain dotted labels; do not infer a runtime from either label style. Canonical JSON hashes are not raw-byte hashes or proof of human approval. Every material loss requires genuine equivalent delivery or remains unresolved; material loss blocks replacement and a complete conversion claim. Creator authorization for an intentional redesign establishes a separate baseline only. The optional helper only verifies structure, exact source revision and attestation, not that the human resolution is semantically correct.

## One source, three independent target plans
Use `templates/primary-lorebook.source.json.example` as a synthetic example. Conversational workflow: read the actual source, then generate only the requested target drafts using this matrix. Do not force the user to run Python or keep extra worksheets in native exports.

Optional host commands (from the kit root):

```
python bridge.py inspect-source source.json
python bridge.py plan-vflip-lorebook source.json --output vf-plan.json
python bridge.py convert source.json --output sp-plan.json
python bridge.py plan-janitor-lorebook source.json --output ja-plan.json
```

All plans expose a source hash, draft hash, mapping and review paths. The original source includes one ordinary entry with secondary keys and timing, one disabled entry, and one regex entry. vFlip and Janitor retain all three text entries for disabled review, but withhold the third entry's dynamic keys. Saucepan omits the disabled entry, retains two text chapters as editorial drafts and uses no semantic cue for the regex entry. These chapters are not safe to attach merely because the build succeeds: review restrictions, secrecy and conditional effects first. Use a separate target mechanics resource only if verified supported, free and needed. No invented native control or script is written by the adapter. If a necessary condition cannot be preserved, keep that part unresolved; do not enable/attach it as an equivalent behavior.

## Build and verification
- vFlip: existing `build-vflip-lorebook` contract (source, source_sha256, reviewed, classification_reviewed, resolutions, lorebook; name when used in planning). The optional `reviewed_draft_sha256` checks the final reviewed Write draft. All entries remain disabled; all noneditable controls protected. Final literal keys and no decorator text required. Do not put unsupported code in content. Use VFAICE before enable.
- Saucepan: `build-saucepan` now accepts a source-bound lore request with `source`, `source_sha256`, the reviewed `draft`, `reviewed_draft_sha256`, `reviewed`, `classification_reviewed`, complete `resolutions` and the existing explicit `metadata`; include `name` if used when planning. Recompute plan, verify source and reviewed draft hashes and exact review paths, preserve planned chapter count. Edited text is an editorial attestation, not a proof of semantic equivalence. If chapter regrouping is intended, replan explicitly; do not claim the bounded mapping. The old manual native-authoring builder remains backward compatible and cannot check source losses without a source; when converting, use this source-bound route rather than the manual builder. The result is a private structural candidate, not deployment approval.
- Janitor: `plan-janitor-lorebook` returns `draft.name`, `draft.entries` with `source_id` set to the source pointer, `title`, `text`, `keys`. Pass these as **top-level** `name`, `entries` to existing `partition-lore` with the explicit `max_bytes`, exact `source`/`source_sha256`, `reviewed_draft_sha256` of `{"name":name,"entries":entries}`, `reviewed`, `classification_reviewed`, and exact `resolutions`. Preserve identity/order, resolve empty/unsafe keys or stop, reject decorators. Each part uses JAICE's disabled static reference shape and local IDs. The source pointer mapping remains in the internal partition report; do not add it to native data. Byte budget is a caller-supplied local serialization bound, not a verified native/free limit or JS limit. The older manual partition route without source remains available only for already reviewed normalized inputs. Use JAICE for final review or standalone ES6+ mechanics if warranted by verified evidence. No code generated by this adapter.

When the reviewed draft is unchanged, its plan's `draft_sha256` is the appropriate `reviewed_draft_sha256`. Recompute it after any intentional edit using the existing canonical JSON `bridge_core.reverse.digest` helper or do the manual conversational comparison; never fabricate a hash. Review all source controls independently for each destination. Preserve the original and the plan internally; deliver only requested native fields/resources, with concise unresolved findings. Confirm native editor readback, positive/negative activation cases, dependency and free/context gates before any deployment claim.
