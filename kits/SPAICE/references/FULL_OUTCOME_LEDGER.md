# Full mechanical outcome ledger (0.39)

## State

The `visited` text field stores two 3-bit values per character, using `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_`, low three bits first, catalog IDs sorted numerically. 0 = unvisited; 1–6 = r/a/d/p/c/f. 7 and nonzero odd padding rejected. At most 80 ASCII bytes for 160 options. Full outcome list is in catalog order, not chronological order. The `gear` field uses two lowercase hex digits per one-based catalog position (zero only for unequipped), plus one decimal durability digit per carried item; `~` separates gear from up to six recent two-hex positions. At most 39 bytes. The old visited mask, gear row and six-entry chronological history are reconstructed internally for the existing engine; not a separate Playbook or wallet. A claimed gear item must have outcome c, including if subsequently dropped. Outcome f requires zero integrity, unique terminal record and the latest recent event. The ledger is checksum-bound but not authenticated or anti-cheat; structurally plausible fabricated history cannot be ruled out. Each accepted operation is validated before commit; malformed or incompatible saves do not mutate the state.

## In chat

- `/outcome ID`: recorded code, `none` for known but unresolved ID, or unknown ID report.
- `/outcomes` or `/outcomes PAGE`: up to 20 resolved IDs in catalog order, read-only.
- `/memory`: chronological last six; `/gear`: ordinary equipment display.
- `/save`: print exact current RPS1 chunks in one plain text block. Paste whole block to restore. Master save is also accepted by a fresh matching Breaker. No files or external storage. Older Breaker profiles remain separate; do not synthesize missing older outcomes when converting.
