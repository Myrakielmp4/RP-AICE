# Platform-specific optimization — literal lore, independent settings and portable card review

Read `references/HAMMER_MODEL.md`, `references/CANON_CONTINUITY.md` and `references/GUIDELINE_FRESHNESS.md` before applying this method. Existing documented limits and assumptions take precedence; no new native claim.

## Card authoring
Use bounded V2 only as a candidate, preserve original PNG/JSON. Put stable identity and constraints in model-facing description/personality, current situation in scenario, alternate greetings as independent starts. Distinguish creator note from narrative knowledge. Verify macro replacements in actual editor; do not assume post-history instruction or metadata placement. Keep dialogue examples short enough to preserve history, but retain necessary behavior distinctions. Review the character's decisions under refusal, missing evidence and delayed recovery, not just initial greeting.

## Literal lore and the two-by-role window
Use comma-separated literal keys, no special regex or wildcard semantics. Case-insensitive substring matching creates near-misses such as `art` in `cart`; choose specific phrases and test both. The documented last two user and last two character messages may differ from last four total messages when roles are uneven. Probe an old user mention surviving assistant turns, and expiry after two new user messages. No recursion from inserted content. Keep indispensable rules fixed; optional lore must be self-contained. Respect the current editor cap if observed; the existing release-note warning is not an exact native counter. Compare active candidates and supplied token costs with matching settings; report overflow, never quietly drop required facts.

## Settings, privacy and handoff
Resolve explicitly supplied global overrides before comparing context or voice; reserve response length and history under the effective limit. Do not attribute a change in response style to the card when model or sampler changed. Keep storage location distinct from inference location; review whether remote processing is permitted. Preserve public rating and note separately from private source. Provide editor worksheet and readback checks, not an installer, model loader or unsupported native lore import. For foreign cards, use Bridge.


For state ownership, transition evidence and recovery regression, use `skills/MECHANICS_LIFECYCLE.md`. Use the documented two user plus two character message window, literal case-insensitive substring keys, no recursive insertion assumption. Test near-match, role-specific expiry, overlapping triggers, missing lore and selected greeting; track actual state separately from retrieved text and global settings. Use semantic rules with manual snapshots, no invented native state/script or required premium/local model installation.
