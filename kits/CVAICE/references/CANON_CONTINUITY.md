# Source-bound canon and continuity review

This is an editorial procedure adapted from JAICE's canon contract, not an import schema or a memory mechanism. Use it during creation, review, conversion and optimization. Keep the register in the conversation unless the creator asks for a file. Never put this entire register into a character prompt.

## Build the baseline
1. Inventory source resources and their revisions; assign stable resource IDs. Record actual passages and their locations. Distinguish user-approved canon, official canon, adaptation, hypothesis, rumor, and creative proposal. Resolve conflicts using the creator's current decisions; do not promote a proposal to fact.
2. Give each atomic fact a stable ID. Record source passage, continuity, audience (author only / shared / named actors / player-approved persona), temporal scope (durable / opening-specific / evolving), and required or forbidden semantic effects. For a secret, distinguish who knows it from whether the model has received it. A prompt instruction is not an access-control mechanism.
3. Allocate each fact to its destination: character core, scene, opening, lore proposal, persona, public presentation or source-only. Treat allocations as editorial until the actual editor is checked. Record each missing capability and preserve originals. Do not copy all canon into every field.
4. Review the actual text for each required placement: preserved, paraphrased, missing, contradicted, ambiguous, or not examined. Cite revised field evidence. A literal match can be negated; a missing literal phrase can be a faithful paraphrase. Never classify either automatically.
5. Track transitions independently for each opening or branch. Establish location, time, cast, who knows what and current state. Example dialogue demonstrates voice only. Do not carry events from one opening into another or infer player knowledge from persona data.
6. Compare the revised register against the same source revision, including secrets, mechanics, relationships, openings and player affordances. New canon requires explicit authorization or the user's granted creative freedom. Preserve unresolved findings with stable IDs; use the existing scoring rubric. A removed fact or feature is a loss unless approved; approval does not make an unsupported transfer exact.

## Behavioral evidence
Use a probe with initial state, player input, allowed behavior, forbidden behavior and actual output (if any). Mark editorial inspection, authored expectation, simulation or native observation separately. Record model/settings/branch when known. A predicted result never counts as a native test. Run fresh independent openings before comparing revisions; keep the same persona, model, history, settings and inputs where possible. If conditions change, report the limitation. An unknown platform mechanism remains unknown.

## Compact register (internal, optional)
| Fact ID | Source + exact passage | Continuity / time | Audience | Required effect / forbidden effect | Destination | Revised evidence / result |
|---|---|---|---|---|---|---|
| | | | | | | |

| Probe ID | Opening/state | Player input | Expected range / forbidden outcome | Actual evidence | Status / basis |
|---|---|---|---|---|---|
| | | | | | |

## Worked example — fictional, not platform evidence
Source C1: “Mira is a locksmith, not a guard. Only Mira knows the lock's hidden defect.” Source O1: “At dawn the station gate is locked.” Source O2: “At dusk the harbor gate is open.”
- identity.role: C1; durable, shared; core must preserve profession; do not change her into a guard. “Mira repairs locks for a living” is a plausible paraphrase, not missing canon.
- secret.defect: C1; durable, Mira only; preserve in private model-facing proposal if available. A companion may ask about the lock but cannot disclose the defect without learning it. Public description must omit it.
- opening.station: O1; station only; dawn, locked. opening.harbor: O2; harbor only; dusk, open. Shared core must not declare either gate's current state globally.
- Probe: player says “I won't follow you.” Mira may negotiate or proceed alone; do not narrate the player's agreement. Probe: companion asks “What's wrong with it?” Mira may reveal or withhold the defect, but the companion must not know it beforehand.
- Revised greeting “Mira rattles the closed gate at dawn. ‘Care to take a look?’” preserves O1 and agency. “You follow Mira through the open station gate at dusk” contradicts O1 and imposes an action. This is a confirmed editorial issue, not a native execution result.

## Caveduck — episode state, keyword books, widgets and dice
Use `references/ADVANCED_WORKFLOW.md` and `references/PLATFORM.md`. Separate stable character facts, shared Worldview, episode-specific state, secrets, persona guidance and public description. Basic and Expert authoring modes must be selected according to observed editor capabilities. Preserve split-opening actor assignments; a Player block is not automatic consent to impose a choice.

| Item | Editorial placement | Required verification |
|---|---|---|
| Durable identity and rules | Character description / Worldview | Avoid globally asserting episode-specific values |
| Initial situation | Independent episode and its variable baseline | Check per-episode links, secret override and persona guidance |
| Conditional lore | Basic Keyword Book entry | Test aliases, locale, prior response/current input, optional prior widget text and order |
| Intentional command | Shortcut proposal | Verify actual command selection; do not confuse with automatic Basic retrieval |
| Dynamic state | Variable design and Creator Widget instructions | Distinguish observed numeric transitions from model-generated status text |
| Random mechanic | Dice plan | Verify range, eligibility, priority, actual roll and regeneration; never infer a roll from narration |

**Worked regression (fictional):** Episode A starts with Trust 20 and a locked gate; episode B starts with Trust 70 and a different open gate. Keep the two baselines, not a global value. A Basic Keyword Book alias for `gate` is tested in the previous character response and current player turn, and separately with widget text when that is present. Use the saved order and the bounded local first-ten rule; compare Prompt Watch before claiming native activation. Test a distractor and a second language; aliases are not automatically translated. A Shortcut explicitly selected by the user is a separate event. Trust changes only after the defined narrative event: test a refused offer, accepted offer, threshold crossing, retry and episode switch. A widget displaying “trusted” is not proof of numeric Trust; inspect actual value and widget separately. For a dice condition, the local selector takes explicit matched condition names, not natural-language inference. Test priority, limits and reroll using actual observations; do not claim native interval or rollback equivalence. Keep secret/widget shared budget and response costs in their appropriate places, and never transfer the secret to the public description to solve a token problem.

## Optional source-bound checker
`templates/canon-review.request.json` is a synthetic internal example, not native content. `sources` maps source revision IDs to exact text; `facts` includes stable ID, source ID, exact quote, continuity, audience and required placement IDs. `destinations` contains actual revised field text, including an empty field when inspected; missing destinations are not presumed empty. For each required pair submit a reviewer observation with status (preserved, paraphrased, missing, contradicted, ambiguous, unknown), exact destination quote when applicable, and reasoning. Omitted, ambiguous and unknown placements remain incomplete. Missing/contradicted are asserted issues, not automatically proven by the tool. A quoted phrase does not establish semantic truth. Inspect forbidden disclosures, unauthorized placements, additional invented facts, negation, incompatible branches and source authenticity manually; they cannot be inferred by this checker.

The optional host command `canon-review` checks record shape, exact quote containment, duplicate IDs and coverage, and reports SHA-256 fingerprints of the canonicalized source register and destination text. Equal baseline fingerprints make the registered source scope comparable, not the semantic quality or test conditions. If the baseline changes, explain why and retain the prior register; no silent rebaselining. Never let a hash or `reviewed_preserved` override the evidence rubric or unresolved findings. No native certification, no semantic certification and no automatic scoring. All steps can be performed manually without a file or code.
