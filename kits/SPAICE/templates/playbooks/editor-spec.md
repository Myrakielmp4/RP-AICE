# Playbook editor specification — design template, not native import
- Purpose / 3–5 observed failure modes:
- Stable responsibilities: Companion / Lorebooks / Playbook:
- Budget: variables __/15, rules __/15, LLM rules __/3, scripts __/3, attached books __/4, contexts __/20 incl. default, active Playbooks 1.
- Variables: ID | type | default | bounds/vocabulary | owner | maximum runtime text length (<=200 chars) | context exposure.
- Rule inventory: ID | kind | phase | input | condition | updates | no-op | cost | ordering/ownership.
- Luau: known inputs, table of updates or {}, length checks, punctuation, no unsupported API. For runtime write tests record Unicode and worst-case lengths.
- Context presets: stable vocabulary, default + up to 19; no auto-switching.
- Lore: logical name | current owned book/chapter ID | default On/Off | Disable if / Enable if | semantic retrieval hooks. Attach in Simple Mode, repair stale IDs.
- Test matrix: case | explicit Before state | input | expected per-script After | observed | pass/fail/unverified. Cover boundaries, repeat, no-op, sequence, player refusal, retrieval, live prose, reset/branch/regeneration.
- Release: neutral defaults, permissions, import order, repair instructions, setup packet, short summary, unresolved contract.

Observed native schema: see references/PLAYBOOK_NATIVE_EXPORT.md. Keep `lorebooks` metadata manifest, `lorebook_ids` and `definition.starting_context.lorebooks` consistent. Explicit null status_template/prompt_template accepted by local shape checks. Do not infer chapter polarity from membership alone. Verify actual chapter conditions, LLM, nonempty starting scenarios and Luau in the editor. Logic Tester has no client evaluation/LLM calls.
