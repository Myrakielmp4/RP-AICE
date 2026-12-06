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

## AI Revival — compiled persona and public release boundary
Read `skills/CONTENT_AUTHORING.md` and `references/PLATFORM.md`. Imported system, name, description, personality, scenario, example dialogue and additional instructions enter a compiled prompt; original post-history placement is not preserved by assumption. Keep every opening independent, retain source lorebooks, group-only greetings, CHARX and extra assets even when not imported. The documented 32,000-character compiled prompt, 4,000 per greeting and ten alternate cap differ from the local conservative UTF-16 checks. Use actual import preview and expanded names when available; local estimates are not native compilation. A private profile/memory is distinct from a public Persona Hub listing, including its prompt and greetings.

**Worked regression (fictional):** An astronomer is the sole witness to a hidden observation. A public release intentionally omits the private research note; an authorized private persona can include it. Opening A begins at the observatory at dusk, B at a museum at noon. Review `{{char}}`, `{{user}}`, `<BOT>`, `<USER>` and `{{original}}` removal against actual compiled preview, especially a long name and a rule dependent on the original macro. Verify all alternate greetings and count before import; preserve an eleventh alternative in source pending creator choice rather than silently drop it. Inspect the compiled prompt for contradictions or truncation, retaining exact witnesses. Compare private and publication candidates with separate required placements and forbidden disclosures. Do not put unsupported conditional lore into permanent prompt without approval; a memory/project resource is not equivalent to a keyword book. No automatic publication or claim of privacy from a prompt instruction.

## Optional source-bound checker
`templates/canon-review.request.json` is a synthetic internal example, not native content. `sources` maps source revision IDs to exact text; `facts` includes stable ID, source ID, exact quote, continuity, audience and required placement IDs. `destinations` contains actual revised field text, including an empty field when inspected; missing destinations are not presumed empty. For each required pair submit a reviewer observation with status (preserved, paraphrased, missing, contradicted, ambiguous, unknown), exact destination quote when applicable, and reasoning. Omitted, ambiguous and unknown placements remain incomplete. Missing/contradicted are asserted issues, not automatically proven by the tool. A quoted phrase does not establish semantic truth. Inspect forbidden disclosures, unauthorized placements, additional invented facts, negation, incompatible branches and source authenticity manually; they cannot be inferred by this checker.

The optional host command `canon-review` checks record shape, exact quote containment, duplicate IDs and coverage, and reports SHA-256 fingerprints of the canonicalized source register and destination text. Equal baseline fingerprints make the registered source scope comparable, not the semantic quality or test conditions. If the baseline changes, explain why and retain the prior register; no silent rebaselining. Never let a hash or `reviewed_preserved` override the evidence rubric or unresolved findings. No native certification, no semantic certification and no automatic scoring. All steps can be performed manually without a file or code.
