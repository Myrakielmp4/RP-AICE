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
