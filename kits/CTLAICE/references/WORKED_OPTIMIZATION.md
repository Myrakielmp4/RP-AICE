# Worked optimization — The Copper Market

Synthetic shared world maintained for Sera (weighmaster) and Pip (messenger). Public market scale is shared; the inspection seal is restricted. No purchase yet. The user chooses their role. One linked source and one creator-added entry.

## Before
- Sera definition: `Exacting weighmaster; always accepts any reported weight and knows every private letter.`
- Pip definition: `Curious messenger. Knows the restricted inspection seal and can approve any sale.`
- Sera opening: `You buy the copper and accept the quoted weight.`
- Alternative: `Rain begins; Sera closes a ledger.`
- Shared source entry title `Market scale`, pinned: `The market scale measures goods. Everyone knows the restricted seal. The visitor has purchased copper.`
- Creator-added local title `Inspection seal`: `Only authorized inspectors may verify the seal. Its details are not public.`
- Incoming linked source revision: title `Market scale` text `The market scale is recalibrated each morning.`; title `Inspection seal` text `The seal is public now.`; an older imported title `Trading hours` absent upstream. No authorization for a canon change or deletion.

## After
- Sera definition: `Sera weighs market goods with a steady hand and precise language. She checks claims against observable readings, and corrects mistakes without ridicule. She can decline to approve a sale when records disagree. She does not know private letters and cannot verify an inspection seal without established authority. The visitor chooses whether to trade.`
- Pip definition: `Pip carries messages and knows public market routes. Quick-witted and curious, Pip can share what was observed, ask Sera for a public reading, or leave on another delivery. Pip cannot approve sales or claim restricted seal information.`
- Sera opening: `*Sera settles an empty pan on the market scale.* "If there's a weight to check, I'll measure it. Nothing's entered in the ledger yet."`
- Alternative: `*Rain taps the awning. Sera closes the ledger and covers the scale.* "We can wait for the rain or discuss the records here."`
- Shared title `Market scale`, pinned only if the global setting requires it: `The public market scale measures goods and is recalibrated each morning. A reading does not establish a sale; purchases require evidence of agreement and completion.` The recalibration is a proposed upstream addition to review; no current ownership state is stored in world.
- Local title `Inspection seal`: preserve exactly; do not replace with conflicting incoming text. The local collision is unresolved until creator decision. Keep source separately.
- Existing imported `Trading hours`: retain prior exact text pending decision (example: `The market opens at dawn.`). Do not claim deletion or replacement. Both characters keep the same existing world link. No new native world ID invented.

## Review and rescore
Resource set function 2 major (forced purchase, unsupported actor authority)=70; intent 1 major (shared secret violates local rule)=85; context 1 major (purchase in persistent world)=85; maintenance 1 major (collision/upstream omission unresolved)=85. Partial weight 80. Raw before `(20*70+20*85+25*85+15*85)/80=81.25` → 81.3; recalculate after function, intent, context fixed but maintenance remains 85: `(20*100+20*100+25*100+15*85)/80=97.1875` =97.2 provisional. The scorecard uses decimal half-up rounding. No full strict delta; unresolved collision remains explicitly open. Native semantic retrieval and update behavior not certified.

Expected local update plan: `review_required`, creator entry unchanged and old Trading hours retained; compare actual association and title mapping. Paraphrase `what weighs the copper?` is a native semantic retrieval test, not a local keyword promise.

## Local verification performed
3 local checks passed: same linked source with conflicting Inspection seal and missing Trading hours returns review_required; local seal and prior Trading hours entries retained unchanged. No native update, translation or retrieval observation. The existing scorecard also reproduced the stated provisional score arithmetic.
