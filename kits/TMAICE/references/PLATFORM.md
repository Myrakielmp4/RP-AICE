# Talemate

Talemate imports V0–V2 and basic V3 JSON or supported image cards into scenes. Alternate greetings can become episodes. Character Book entries become manual world-state context; activation metadata may be retained but is not used as activation rules. Explicitly choose cast, player character, shared world and writing style. Review AI-generated attributes and dialogue against canon. This tool builds only bounded text-only V2; its scene worksheet is not a native scene file.

Public sources, consulted 2026-11-27:
- https://vegu-ai.github.io/talemate/user-guide/character-card-import/
- https://vegu-ai.github.io/talemate/user-guide/scene-browser/

Evidence: documentation/source or indexed documentation; no native import or model behavior verified.

## Platform-specific review
- Review detected cast and player selection before scene creation.
- Review episodes, shared world context and generated attributes against canon.
- Check imported book metadata separately: it is not an executable activation rule.

## 0.2.0-alpha
See `SCENE_MODEL.md` for the verified documentation, conservative local pin semantics, import-plan contract, budgets and native acceptance checklist. V2 cards with a bounded Character Book can now be constructed separately. No native scene serializer.

Technical source rechecked 2026-12-02: https://vegu-ai.github.io/talemate/user-guide/character-card-import/ documents character detection, alternate greetings as episodes and optional book import. Preserve the selected scene-opening source and verify the imported episodes separately. No native acceptance or policy/free-plan certification.


## 2026-12-06 — Knowledge and context documentation refresh

Official [Character Card Import](https://vegu-ai.github.io/talemate/user-guide/character-card-import/), [Knowledge](https://vegu-ai.github.io/talemate/user-guide/world-editor/knowledge/), [knowledge flow reference](https://vegu-ai.github.io/talemate/user-guide/world-editor/knowledge-how-it-works/), [Pins](https://vegu-ai.github.io/talemate/user-guide/world-editor/pins/), [Tracked states](https://vegu-ai.github.io/talemate/user-guide/world-editor/characters/states/) and [Interacting](https://vegu-ai.github.io/talemate/user-guide/interacting/) reviewed through accessible pages/indexed excerpts on 2026-12-06. Knowledge and flow pages were available through search excerpts; direct Knowledge page fetch incomplete. Standard uses shared prose and explicit knowledge controls; Character Perspectives additionally builds individual perceptions, with extra analysis and retry requirements. Known by applies to authored inputs, pins and retrieval, with ordered Learn/Never Learn rules. Scene knowledge effort is distinct from import generation options. Editing history/presence can invalidate perspectives and summaries. Pins supplement relevance retrieval rather than replacing it. Passive/sequential/conversation/all attachment methods are separate from deterministic Game State variables. Existing local audience filtering and condition evaluation remain bounded editorial assumptions; no native save schema, complete dynamic budget or privacy guarantee inferred.
