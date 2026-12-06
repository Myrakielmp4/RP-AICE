# CHUB — platform evidence
Use V2 Spec must be enabled for character-specific system prompt/post-history instructions and Character Book. Chat settings override character book scan depth and token budget. Shared lorebooks and embedded books differ; multi-character retrieval excludes lorebooks of participants not being prompted for (0.5.7 release note). Default keyword matching is case-insensitive, whole word. Stage chat-level settings override character-level settings. Message state is tied to individual messages; chat state spans branches; initialization state persists after initial creation.

Public references, consulted for this release (some indexed documentation was available where the direct page failed):
- https://docs.chub.ai/docs/the-basics/character-creation
- https://docs.chub.ai/docs/advanced-setups/lorebooks
- https://docs.chub.ai/docs/advanced-setups/prompting
- https://docs.chub.ai/docs/patch-notes/0.5.7
- https://docs.chub.ai/docs/stages/overview
- https://docs.chub.ai/docs/stages/using-a-stage
- https://docs.chub.ai/docs/stages/developing-a-stage/state
- https://docs.chub.ai/docs/stages/developing-a-stage/concepts
- https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Documented V2 structure and editorial fields; no account or live runtime tests. No confirmed CHUB V3 support, native advanced entry extension mapping, full Stage SDK compatibility or platform-specific size bounds. Local limits are protective, not native limits.
