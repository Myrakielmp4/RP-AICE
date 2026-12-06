# HammerAI

Import standard JSON cards as candidates; official release notes describe V2 PNG export. Distinguish local and cloud models, storage and prompt settings. Check {{char}} and {{user}} replacement, model-specific context, alternate greetings, privacy and separate lorebook import; do not assume field preservation or runtime support.

Public references, checked 2026-11-27 (some available only as indexed excerpts):
https://www.hammerai.com/blog/hammerai-importing
https://www.hammerai.com/release-notes
https://www.hammerai.com/docs/creating-characters
https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Bounded V2 candidate, local validation only. Exact native import limits, fields, preservation and runtime not tested. No automatic lorebook or script conversion.

Updated 2026-11-28: see HAMMER_MODEL.md for documented literal retrieval, local model resource planning and editor workflows. Native runtime and exact lore JSON schema remain unverified. Bridge 0.26.0-alpha tested.


## 2026-12-06 — Indexed official editor and technical refresh

Rechecked https://www.hammerai.com/create, https://www.hammerai.com/docs/creating-characters, https://www.hammerai.com/docs/lorebooks and https://www.hammerai.com/release-notes via current indexed excerpts; direct fetch returned an access restriction. Display Info is not prompt context. The current indexed form lists Introduction, optional Display Name, rating Safe/Mature, tags and Creator's Note, then Name, Personality, Scenario, Example Dialogues, First Message, alternate messages, lore and System Prompt. The displayed text-counter references are recorded in HAMMER_MODEL.md; no exact UTF-16/native enforcement claim. The creation guide separates public display fields and model-facing fields, gives explicit example-dialogue speaker markers and warns against controlling the player in the first message. The lore guide confirms recent per-role two-message substring matching, insensitive case, one inclusion per entry and no recursion.

Release notes: 2026-03-03 Universal Author's Notes; 2026-03-31 V3 cards with embedded images; 2026-04-28 correction of swapped Introduction/Creator's Note on card export; 2026-07-02 chat JSON import/export, one free pinned message versus unlimited paid, persona duplication; 2026-07-18 daily rate limits for free users and local Piper/Kokoro TTS. The 10000-character lore limit appears in 0.0.200 (2025-05-22), not a newly verified current counter. Exact lore import schema, V3 preservation, downstream prompt allocation, installed versions and entitlements require independent review. The bounded V2 helper is unchanged, and foreign conversion remains a Bridge task.
