# SpicyChat, Moescape and CrushOn
## Character draft
`plan-editor-draft` with `target` and bounded `source` V2; review and build with the same request plus `source_sha256`, `reviewed:true`, `classification_reviewed:true`, `resolutions` and exact `draft`. The result is a manual worksheet, not native import. Other V2 routes may be used first to create reviewed V2 input. No silent loss of opening variants or private metadata.
## Lore worksheets
For `spicychat` and `moescape` use `plan-editor-draft` with `name` and `source` consisting solely of `entries` keyed by ID; each entry accepts `key`, `content`, `comment`, optional false `constant` and `disable`. Literal keywords only; unknown controls reject. Output `entries` are named records with keywords and content, copy into real editor after review. SpicyChat guide describes one private-character attachment, no recursive trigger, last-four-message scan and maximum 1000 characters per entry. Moescape guide describes multiple attachments and retrieved content up to 4096 characters at a time (not individual entry cap). Verify live behavior.
## CrushOn World Card
`plan-crushon-world-card` accepts `source` as documented World Card v1.0 subset, or minimal World Info plus `name`, `introduction` and `placements` keyed by every entry ID with explicit `note_type` and `priority_level`. Supports literal keywords or `constant:true` (always_on); refuses disabled, unknown controls, decorators and regex. No age or gender inferred. For build, pass original parameters, `source_sha256`, `reviewed:true`, `classification_reviewed:true`, `resolutions` covering every review path and exact `world` from plan. Candidate native JSON has no sidecars. Do not equate documented shape with live acceptance; verify publication, attachment, model eligibility, triggers, priority and context behavior. Preserve source independently.
## References (checked 2026-11-27)
https://docs.spicychat.ai/product-guides/lorebook
https://docs.spicychat.ai/advanced/importing-characters
https://docs.moescape.ai/tavern-chatbot-guide/lorebook
https://docs.moescape.ai/tavern-chatbot-guide/memory-box
https://aiwiki.crushon.ai/wiki/Import_Characters
https://aiwiki.crushon.ai/wiki/World_Card_Guides
