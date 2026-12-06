# Cycle forecast and context integrity

`/cycleinfo` is a read-only Master query. `cycles` is elapsed cycles, `income` and `upkeep` the projected amounts, `net` their difference, `cash_after` the hypothetical settlement balance, and `allowed` whether the same next numbered cycle transaction would actually be accepted. It never commits a transaction. A negative hypothetical balance is not a debt already incurred. Missing rates remain zero. Only configured operational assets generate revenue; all acquired assets incur configured upkeep. The same persistent fields and RPS1 profile are retained.
