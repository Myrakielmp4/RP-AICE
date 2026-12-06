# Native acceptance evidence — private, optional

Adapted from the existing STAICE 0.13.0-beta evidence gate, with a platform-specific case catalog and snapshot binding. Do not confuse a source-documented contract or local check with actual native observation. This records evidence; it does not open, authenticate or independently verify evidence, contact the platform, execute a supplied script, authorize release, or infer current server behavior. A user need not perform native tests to continue ordinary creation and review.

Use a disposable test copy and nonprivate synthetic data. Identify deployment (actual known version/build, or dated deployment observation when no version is exposed), observation date, and configuration (model, context, attached resources, relevant feature settings; sanitized). One worksheet per environment. No credentials, account names, full private chats or secrets in evidence references. Use stable local resource IDs and SHA-256 of exact source file bytes; keep files privately. For each trial explicitly select an applicable case and relevant resource snapshots. Use separate trial IDs for multiple resources or multiple trials of the same case. All cases outside scope are untested; a complete declared scope is not a complete platform test.

| Case | Resources | Observation |
|---|---|---|
| `character_roundtrip` | character | Import a disposable Character JSON, reopen and export; compare fields, setup and all opening variants. |
| `persona_roundtrip` | persona | Import a disposable Persona; check exact known fields and separately record associations. |
| `world_roundtrip` | world | Import/export a World, inspect rooms, cast, chapter/ending and references; distinguish remapped IDs. |
| `lorebook_roundtrip` | lorebook | Reopen/export the attached book; compare content, order, metadata and controls. |
| `opening_behavior` | character, world | Use controlled ordinary, refusal and contrasting openings; review voice, agency and premise. |
| `write_retrieval` | lorebook, character, world | Exercise positive, near-match, negative and concurrent Write entries; record actual injection separately from prose. |
| `script_state` | lorebook, character, world | Use harmless native `run(context)` probes; observe initial/returned state and text, not simulated turn counts. |
| `script_replay` | lorebook, character, world | Repeat, skip, regenerate, edit and branch as available; observe state/invocation continuity, no assumed rollback. |
| `director_progression` | character, world | Observe eligible and actual transitions, condition/effect results and behavior changes; test negative cases. |
| `world_links` | character, world, lorebook | Check explicit room/cast/lorebook associations and unresolved identifiers with actual resources. |

## Recording
Use `rp-aice.native-evidence/v1`. `target` holds platform, deployment, configuration and observed_at (ISO date). `resources` maps local IDs to `{kind,sha256}`. `scope` contains trial `{id,case,resources}`. `results` records matching trial `id`, `status` PASS/FAIL/BLOCKED/PENDING; for PASS or FAIL, supply `method: "native"`, a concrete sanitized observation, private evidence_ref, and resource_hashes mapping exactly matching the declared resources. For BLOCKED explain the obstacle; PENDING can be empty apart from ID/status. The SHA values are caller-declared, not independently calculated by this command. Calculate them from the exact files before and after the real test; if content changes, create a new trial and snapshot rather than relabel old evidence. Missing trials are incomplete; failures or blocked trials prevent a reported complete status; malformed/stale evidence is invalid. No automatic native_verified or release authorization. No imported report or worksheet belongs in final native content.

`python vfaice.py audit-acceptance REPORT.json`

Use the included pending example, replace placeholder values with actual observations when available. Exit code nonzero for invalid or blocked; incomplete is not a pass. Existing local regression, scope and release rules remain unchanged.

Use `rules/EVIDENCE_REVIEW.md`, `rules/SCRIPT_WORKFLOW.md` and `references/EXPORTS_2026-11-27.md` for source-based checks; actual sandbox limits, isolation, replay and server import remain unverified.

Pending example: `templates/requests/native_acceptance.json.example`.
