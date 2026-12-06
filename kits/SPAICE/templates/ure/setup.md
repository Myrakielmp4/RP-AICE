# URE Core setup

1. Review the two requests and build each independently. Import or create the lorebook first; obtain its actual exported IDs before binding. Do not treat locally generated IDs as remote references.
2. Attach the lorebook in the editor (or provide its matching backup to ure-pack). Verify actual IDs, ownership, and chapter selection.
3. Set Events initially disabled, Enabled when Event Mode equals event. Set Ambient Detail initially enabled, Disabled when Event Mode equals quiet. These gates are editor-only; the native candidate does not serialize them.
4. Add the essential Core addendum to the Companion Core and attach the Playbook. Run Logic Tester for exact controls, ordinary prose, unknown command, oversized input and mode transitions. Verify that status is actually exposed and that retrieval respects gates.

The `candidates/` directory contains independently generated private candidate JSONs, with local mirrored UUIDs. These original example texts were editorially checked for this release, not approved by the user or certified by Saucepan. The Playbook has no attached book yet; create/import the lorebook and bind its real identifiers in the editor. Do not import the internal `editor_plan.json` or `*_request.json` files. Only the two candidate JSONs are potential native imports, subject to actual editor acceptance. Copy the Core addendum into the Companion, never replace the entire Core with it.
