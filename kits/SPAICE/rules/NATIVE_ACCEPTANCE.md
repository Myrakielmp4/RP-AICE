# Native acceptance evidence — private, optional

Adapted from the existing STAICE 0.13.0-beta evidence gate, with a platform-specific case catalog and snapshot binding. Do not confuse a source-documented contract or local check with actual native observation. This records evidence; it does not open, authenticate or independently verify evidence, contact the platform, execute a supplied script, authorize release, or infer current server behavior. A user need not perform native tests to continue ordinary creation and review.

Use a disposable test copy and nonprivate synthetic data. Identify deployment (actual known version/build, or dated deployment observation when no version is exposed), observation date, and configuration (model, context, attached resources, relevant feature settings; sanitized). One worksheet per environment. No credentials, account names, full private chats or secrets in evidence references. Use stable local resource IDs and SHA-256 of exact source file bytes; keep files privately. For each trial explicitly select an applicable case and relevant resource snapshots. Use separate trial IDs for multiple resources or multiple trials of the same case. All cases outside scope are untested; a complete declared scope is not a complete platform test.

| Case | Resources | Observation |
|---|---|---|
| `companion_roundtrip` | companion | Import a disposable Companion, reopen and export; compare all fields and opening variants. |
| `lorebook_roundtrip` | lorebook | Reopen/export the attached book; compare content, order, metadata and controls. |
| `playbook_roundtrip` | playbook | Reopen/export a Playbook; compare variables, phase rules, actions and original metadata. |
| `collection_roundtrip` | collection | Verify collection association and export fields if the actual editor supports them. |
| `opening_behavior` | companion | Use controlled ordinary, refusal and contrasting openings; review voice, agency and premise. |
| `semantic_retrieval` | companion, lorebook | Check relevant, irrelevant and ambiguous chapter retrieval using native Search/chat observations; distinguish the two. |
| `playbook_state` | companion, playbook | Observe actual eligible phase/rule execution, before/after variables, bounds and no-op behavior. |
| `playbook_replay` | companion, playbook | Observe regeneration, edits, repeated triggers and branch behavior; distinguish local simulation from native effects. |
| `playbook_isolation` | companion, playbook | Use harmless separate Playbooks to test owner-local state and scheduling; do not assume shared variables. |
| `attachment_integration` | companion, lorebook, playbook, collection | Inspect explicit attachments, duplicate injection, shared identity and private knowledge boundaries. |

## Recording
Use `rp-aice.native-evidence/v1`. `target` holds platform, deployment, configuration and observed_at (ISO date). `resources` maps local IDs to `{kind,sha256}`. `scope` contains trial `{id,case,resources}`. `results` records matching trial `id`, `status` PASS/FAIL/BLOCKED/PENDING; for PASS or FAIL, supply `method: "native"`, a concrete sanitized observation, private evidence_ref, and resource_hashes mapping exactly matching the declared resources. For BLOCKED explain the obstacle; PENDING can be empty apart from ID/status. The SHA values are caller-declared, not independently calculated by this command. Calculate them from the exact files before and after the real test; if content changes, create a new trial and snapshot rather than relabel old evidence. Missing trials are incomplete; failures or blocked trials prevent a reported complete status; malformed/stale evidence is invalid. No automatic native_verified or release authorization. No imported report or worksheet belongs in final native content.

`python spaice.py audit-acceptance REPORT.json`

Use the included pending example, replace placeholder values with actual observations when available. Exit code nonzero for invalid or blocked; incomplete is not a pass. Existing local regression, scope and release rules remain unchanged.

Use `references/PLAYBOOK_TESTING.md`, `references/NATIVE_BUILDER.md` and `references/SEMANTIC_RETRIEVAL_QA.md`. Earlier user-confirmed import probes remain historical observations; do not erase them or claim universal compatibility. No paid calls required.

Pending example: `templates/validation/native_acceptance.json.example`.
