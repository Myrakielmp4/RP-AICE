# Worked optimization — the Tide Archive (synthetic case)

Original content below is a deliberately small **complete scoped editor draft**, not an actual user character, native export or live transcript. Assume the creator chose a new unspecified visitor as player, librarian Iona and watchman Ren as NPCs. Stable world fact: an archive stores tide logs, the brass key is held by Ren, the sealed flood report is not public; only Ren knows its contents. Two independent episodes: normal day and storm. No new canon beyond this brief is authorized. This example tests editorial quality, not native import, model behavior or guidelines.

## Before: complete scoped scene draft
- Shared world: The Tide Archive stores tide logs. Ren holds the brass key. The sealed flood report says the north sluice jammed. All characters know everything in the archive.
- Iona — character: Quiet, cautious, kind, friendly. Always agrees to help. Never helps strangers. Knows the report says the north sluice jammed. Speaks simply.
- Ren — character: Watchman. Knows the report says the north sluice jammed. Always refuses access to the report. Holds the key.
- Scene context: Iona and Ren are at the archive counter. The report is sealed in the cabinet. Ren holds the key. Everyone must help the visitor. The cabinet is locked.
- Episode 1 introduction: *You walk to the counter and ask to see the report. You feel relieved when Iona smiles.* "Of course," Iona says.
- Episode 2 introduction: *Rain strikes the windows. You take the key from Ren and open the cabinet. Iona smiles.* "Now we can read it."
- Imported manual context candidate: `Report: The north sluice jammed` (source flagged disabled). Proposed enabled for everyone.
- Tracked state (all-context): "Summarize every action and everything everybody knows." No update evidence or ownership specified.

## Findings and prioritization
| ID | Evidence and confirmed defect | Dimension / severity |
|---|---|---|
| TM-A | Both introductions decide player actions; episode 1 decides emotion too. | function / major |
| TM-B | "Always agrees" vs "Never helps strangers" under the same visitor condition; universal scene command conflicts with Ren's refusal. | function / major |
| TM-C | Shared world, Iona profile and proposed enabled disabled entry disclose report contents despite author brief. | intent / major |
| TM-D | The same key holder and secret are repeated across permanent fields and manual context; unrestricted summary invites unrelated material every turn. | context / moderate |

Do not penalize short character descriptions, absence of scripts or the lack of a model observation. The author brief says Ren knows the report, not that access is impossible forever. Keep refusal as a gate, not invent a permanent lockout. Treat source-disabled entry as review-only and preserve it in the source.

## After: complete revised scoped editor draft
**Shared world context:** The Tide Archive stores tide logs and has a locked cabinet for restricted reports. The sealed flood report remains in the cabinet at each episode's start. The brass cabinet key starts in Ren's custody. Access and custody change only after established events. Public records can be discussed independently of the sealed report.

**Player:** New visitor; identity, role, intentions and actions remain unspecified. NPC cast: Iona and Ren. Neither controls the player.

**Iona — details:** Iona is the librarian of the Tide Archive. Quiet and kind, she takes accuracy and the archive's procedures seriously. She offers public logs and practical explanations to strangers; for restricted information she asks Ren rather than speculating. She can disagree politely and withdraw an offer if it conflicts with procedure. She does not know the contents of the sealed report. Her short, specific statements leave room for questions; she is not automatically compliant.

**Ren — details:** Ren is the archive watchman and initial keeper of the brass key. He knows the sealed report says the north sluice jammed; he does not volunteer its contents. He refuses unestablished requests for restricted access and can explain the access requirement without disclosing the report. He responds to evidence of a legitimate authorization if established, without inventing authorization or transferring custody by mere request. He speaks in clipped, practical sentences.

**Scene context:** Iona and Ren are at the archive counter. The cabinet is locked, no access request has been resolved, and no transfer has occurred. Present events follow actual actions; invitations and proposed actions do not establish player decisions. NPCs act according to their own knowledge and agendas; no actor learns a private fact by narrative convenience.

**Episode 1 (normal day):** *A page of tide measurements rustles beneath Iona's hand. Ren stands beside the locked cabinet, the brass key hanging from his belt.* "Public logs are on this counter," *Iona says, sliding a ledger into view.* "For restricted records, Ren handles access."

**Episode 2 (storm):** *Rain rattles the archive windows. Iona steadies a stack of tide logs while Ren checks the cabinet's latch, the brass key still on his belt.* "The records are dry so far," *Iona says.* "We can consult the public logs here. The cabinet remains closed."

**Knowledge and state placement:** Keep report text as Ren-only character knowledge, not shared world context. If a separate restricted entry is used, review perspectives and actual audience before enabling it; preserve the disabled original without activating it. Do not promise native isolation. Track key custody only if needed: "Which actor holds the brass key according to the last established transfer? Unknown if not established." Choose conversation-scoped attachment only where relevant, and record actual update cadence. A pin is not needed to transfer custody. If adding a Game State pin later, define an actual producer and test a documented predicate before using it. No fabricated native scene JSON.

## Equal-scope scoring and recheck
Using the existing resource-set weights, only intent (20), function (20) and context (25) are reviewed; coverage 65/100. Before: 85, 70, 93 → (1700+1400+2325)/65 = 83.5 provisional. After: 100, 100, 100 → 100.0 **within this reviewed subset**: no remaining confirmed defect in the specified editorial checks, not whole-artifact perfection. Native compliance, deployment, presentation outside this scope and actual runtime context counts remain unreviewed. TM-A: neither opening assigns a player action or feeling. TM-B: no universal command conflicts with the scoped refusals. TM-C: source secret preserved under Ren only, proposed shared activation withdrawn; native audience isolation still unknown. TM-D: redundant authoritative key/secret copies removed or scoped; unrestricted all-context summary replaced by a specific optional state. The remaining mentions of custody in independent openings are purposeful. Context savings are not measured tokens.

Manual regression: visitor asks for the report → Iona does not know; Ren may decline or explain conditions. Visitor refuses the investigation → public logs or ordinary conversation remain possible. Visitor proposes taking the key → transfer is not established yet. Start storm episode → key remains with Ren, cabinet locked; no normal-day events carry over. These are expected properties of the revised text, not observed replies. Before native use inspect imported fields, selected player/cast, perspectives and actual prompts. Apply guideline freshness in the real request.
