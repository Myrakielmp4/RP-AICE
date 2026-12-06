# URE — Confirmed economy

This optional Saucepan mechanism replaces absolute balance assignment with a bounded transaction sequence. It is an original adaptation of the economy/ledger idea in the AWSE family, not a port of its scenario capsule. The unit of account is fixed by the author in canon (integer minor units if necessary). One fictional wallet; initial balance is explicit, default 0; range 0–1,000,000. Sequence 0–1,000,000. No floating point prices, debt, currency conversion, multi-wallet transfers, or inferred actions. A balance alone does not imply total wealth.

- `[ure:tx=1:debit:35]`: agreed payment of 35 units from initial balance 100 → 65, sequence 1.
- `[ure:tx=1:debit:35]` replay: no change.
- `[ure:tx=3:credit:5]` before #2: no change.
- `[ure:tx=2:debit:66]`: insufficient balance, no change to either field. A corrected #2 may be accepted.
- `[ure:tx=2:credit:50]`: balance 115, sequence 2.

Both fields returned together; actual Saucepan application atomicity, persistence, regeneration and rollback remain unverified. Sequence protection assumes state is carried forward and updates applied together. A stale branch or restored state can permit the same sequence again; this is not a global transaction ID or an audit history. No automatic confirmation: use the standalone OOC command only after the fictional payment is established. No action or outcome inferred from an offer or rejected update.

`economy-pack` emits a standalone editor plan plus review-required Playbook and Lorebook requests. Create the book and attach actual IDs, set zero-balance chapter Enable if in the editor. No invented native gate shape. Configure currency and initial state before use. `economy-step` returns updates or an empty object (not a reason code). A rejected command is not an in-world event.

`mechanics-compose` option `transactions:true` requires module `economy`. Replace its original balance/currency/transaction-note fields with balance and sequence; currency belongs to fixed lore/canon, transaction history belongs to established narrative or editorial memory. Both original mode and optional new mode are available; no automatic migration of existing live state. Direct OOC balance/sequence commands are disabled in the new mode. Compatible with `clock:true` when `needs` is selected. One script and one attached book, subject to community-reported budgets. The transaction command is dispatched before clock controls, and other modules retain their existing explicit controls.

Local validation: Python model, candidate structure, and generated Lua using a compatible standalone interpreter. Native Luau execution, actual state application and editor wiring must be checked in Saucepan. Optional development harness `python tools/verify_economy_lua.py /usr/bin/texlua` only runs trusted bundled output, never imported code.
