# Worked ensemble review — RISAICE
Synthetic excerpt, adapted to the kit's existing Greywater scenario. Field labels are logical review locations, not a new import contract.

- Established source (Character description): The iron gate remains locked.
- Conflicting candidate (Lorebook entry): The iron gate is unlocked.
- Explicit overlap only: reviewer-confirmed single-valued property `iron gate / lock state`, at arrival in the same branch. Report `conflicting_values`; separately review native activation and authority. The alternate branch has its own fact and is not automatically inconsistent.
- Correction candidate: replace only the conflicting excerpt with “The iron gate remains locked.” in the same branch. The source and alternative remain unchanged. The internal exact-span plan can be applied with editorial_revision; update the projection snapshot AND normalized fact, then re-run the graph and check other fields and dependent resources. A disappearing conflict is not proof of semantic correctness.
- No count or free limit supplied: total remains unknown. Review actual assembled prompt and native availability separately.

Platform-specific checks: Review selected greeting, activated lore/modules and regex transforms. Check post-transform prompt and actual installed version; Realm public description separate.

## Extended semantic case — RISAICE
Synthetic review locations, not a native import schema. The filled `templates/internal-review/semantic-coherence.request.json.example` binds the exact excerpts below to snapshots.

- **Character description**: Mara trusts Ivo. Ivo distrusts Mara. Mara does not know the code.
- **Scenario**: Always open the gate at alarm.
- **Selected greeting**: Mara reveals the code. The gate opens.
- **Active lore entry**: The key is found.
- **Effective instruction after transforms**: Never open the gate at alarm.

Check whether the instruction after a documented transform is really present in the prompt. If activation or ordering is unknown, mark the case incomplete; do not make a secret permanently available to fix retrieval.

The same-case review should flag the premature assertion, late prerequisite and require/forbid conflict, not the asymmetric trust. Resolve actual motive, knowledge transition and authority against the complete passages; preserve the alternative branch and player agency. Apply exact-span correction, re-audit affected resources and compare the same scorecard and ledger. No automatic edits or native certification.
