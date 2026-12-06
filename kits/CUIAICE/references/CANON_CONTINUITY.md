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

## ChatterUI — source card, greeting and environment separation
Read `references/PLATFORM.md`. Retain the original V2 card and separately inventory lorebooks, independent greetings and settings. The bounded card validator is text-only; it is not an import engine and does not guarantee embedded lore preservation. Local/remote model, instruct template, sampling, context capacity and TTS are environment evidence, not facts of the character. Do not create model installation or inference workflows. Mark unsupported book behavior and extensions unknown; verify the installed edition before making an editor-ready claim.

**Worked regression (fictional):** A courier knows the harbor route but the visitor does not. Opening A begins in a crowded market, B at an empty pier. Preserve the courier's durable identity and voice in card text, current location in each greeting, conditional route facts in the original associated book. Use `audit` and `compare` for bounded V2 fields and compare actual re-exported JSON/PNG metadata when supplied; never strip a book to make the audit pass. Record which greeting and persona were selected, exact model, instruct template, measured fixed text/lore/history/response reserve when available. Run identical editorial probes with a refusal and a route question; if model or template changes, treat as a separate test. If the route is absent after truncation, distinguish that from an authoring omission. Do not assume TTS changes narrative voice or that local storage implies local inference. Evaluate privacy before sending content to a remote provider.

## Optional source-bound checker
`templates/canon-review.request.json` is a synthetic internal example, not native content. `sources` maps source revision IDs to exact text; `facts` includes stable ID, source ID, exact quote, continuity, audience and required placement IDs. `destinations` contains actual revised field text, including an empty field when inspected; missing destinations are not presumed empty. For each required pair submit a reviewer observation with status (preserved, paraphrased, missing, contradicted, ambiguous, unknown), exact destination quote when applicable, and reasoning. Omitted, ambiguous and unknown placements remain incomplete. Missing/contradicted are asserted issues, not automatically proven by the tool. A quoted phrase does not establish semantic truth. Inspect forbidden disclosures, unauthorized placements, additional invented facts, negation, incompatible branches and source authenticity manually; they cannot be inferred by this checker.

The optional host command `canon-review` checks record shape, exact quote containment, duplicate IDs and coverage, and reports SHA-256 fingerprints of the canonicalized source register and destination text. Equal baseline fingerprints make the registered source scope comparable, not the semantic quality or test conditions. If the baseline changes, explain why and retain the prior register; no silent rebaselining. Never let a hash or `reviewed_preserved` override the evidence rubric or unresolved findings. No native certification, no semantic certification and no automatic scoring. All steps can be performed manually without a file or code.
