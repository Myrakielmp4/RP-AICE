# ChatterUI

The project README documents CCv2 and local/remote modes. Release notes document JSON card export and lorebook import. Treat model, sampler, instruct format, local device context budget, and TTS as environment configuration rather than character canon. No fixed context or device limits are assumed. Test local and remote behavior separately; native JSON import still requires version-specific acceptance.

Public sources, consulted 2026-11-27:
- https://github.com/Vali-98/ChatterUI
- https://github.com/Vali-98/ChatterUI/releases

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review mobile context capacity against the selected local or remote model.
- Review instruct formatting and sampler configuration separately from the character.
- Verify JSON/PNG import, greeting selection and TTS independently on the installed version.

Technical source rechecked 2026-12-02: https://github.com/Vali-98/ChatterUI documents CCv2 support. Verify the installed version, carrier, and model separately. No native acceptance or policy/free-plan certification.


## 2026-12-06 — Upstream implementation and import contract

Official [README](https://github.com/Vali-98/ChatterUI) and [release notes](https://github.com/Vali-98/ChatterUI/releases) rechecked. v0.10.0 adds standalone JSON lorebooks, Author Notes at chat/character/global scope, and Character Links for configuration. Inspected exact upstream master tree 81b5202469998ee012e388909bc729e7f2ccb57f:
- [Character schema/export](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/state/characters/schema.ts): text CCv2 fields and alternate greetings; no embedded character_book or extensions in parsed/exported data.
- [Lorebook import schema](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/state/lorebooks/schema.ts), [import/export](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/state/lorebooks/index.ts), [database mutation/query](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/state/lorebooks/db.ts) and [DB schema](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/db/schema.ts): parsed enabled versus stored enable discrepancy; source-level risk of reactivation, not a confirmed native test. Imports set books active; export serializes database records. The query used by retrieval selects active books globally.
- [Retrieval](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/engine/DataSources/lorebookSource.ts) and [placement settings](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/state/lorebooks/state.ts): literal Unicode-boundary matching, selective AND, constants, recent messages or all available if depth <=0, one recursive pass, descending priority and insertion order in executable comparator, rendered name/body cost, per-book budget and shared placement preference. No native simulation or tokenizer claim.
- [Author Notes](https://github.com/Vali-98/ChatterUI/blob/81b5202469998ee012e388909bc729e7f2ccb57f/lib/state/AuthorNotes.ts): union of active chat, character and global notes; no assumed replacement precedence.

The new bounded standalone JSON candidate uses the inspected import schema. It does not repair upstream application code or guarantee installed-release equivalence. See skills/CONTEXT_OPTIMIZATION.md for source conservation, manual activation and readback. Test real installed version, context and model; no native execution, current device or account entitlement verified.
