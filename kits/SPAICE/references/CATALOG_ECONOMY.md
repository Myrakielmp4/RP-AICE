# Operating economy (0.30)

## Contract

- `/dc N cycle` settles exactly one operating cycle after commissioning at least one option. No elapsed time or semantic trigger is inferred. The author determines what one cycle means.
- Gross income is the sum of configured rates for operational installed options. An unavailable prerequisite suspends dependent income. Upkeep sums the rates of all purchased options, including reserve and offline. A different reserve/wage policy needs a reviewed future specialization.
- Cash = initial budget − purchase cost − repair expense − cumulative upkeep + cumulative income. Net settlement is atomic: reject overdraft or counter overflow, including sequence replay. No automatic debt, eviction or unpaid-work rule.
- DBP1 retains the initial capital cap: the combined acquisition price cannot exceed the selected starting budget even if cash is higher. This preserves existing plan validation and transfer. A future DBP revision is needed to lift the cap. Cash may be lower or higher than remaining capital.
- RPS1 adds three persistent integers (`cycles`, `income`, `upkeep_spent`), each capped at 999999. Maker save profile binds the exact economic policy and catalog; old Maker saves and different policies are rejected. The same catalog's DBP1 still transfers operational layout to the existing Breaker. It does not carry operating finances. Load validation checks bounds, divisibility of maintenance cost, ownership and coarse possible cumulative-rate bounds, not authentic historical execution. RPS1 is not anti-cheat or encryption.
- 10 persistent variables, 3 temporary export strings, 2 derived status variables = 15. Keep `dp_remaining` and `active_count`; no separate `danger_total`, `worth_total`, `reserve_count` in this variant. The host computes those in `catalog-operations-status`. Do not hallucinate them in chat. One before script; zero paid LLM rules. No shared wallet across separate Playbooks.

## Usage

```
python spaice.py catalog-pack templates/catalogs/economy-workshop.request.json
python spaice.py catalog-step templates/catalogs/economy-workshop.request.json
python spaice.py catalog-operations-status templates/catalogs/economy-workshop.request.json
```
