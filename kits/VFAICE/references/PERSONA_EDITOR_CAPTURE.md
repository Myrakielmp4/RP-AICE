# Persona editor — captured client evidence, reviewed 2026-11-27

Reopened the exact saved bundle `Requested HTML/vFlip/Chat _ vFlip_files/0yz4wpbejffp9_aUIr.js` (SHA-256 `6158e3f264c282435d64d1bf0bc54127afef43758b1f5e17cc6103380ad0b382`) from the reassembled Requested HTML archive. The second captured module `41y6h5m_npfht_aUIr.js` (SHA-256 `d7805e91a23342459210f6f6f1bbcb410320c480078c63cbb3864a74afb0ad9a`) also contains the native exporter. Static source inspection only; no live editor, server, or chat access.

| Editor field | Native key | Captured maxLength |
|---|---|---:|
| Name | name | 120 |
| Pronouns | pronouns | selection |
| Appearance | appearance | 6000 |
| Personality | personality | 6000 |
| Background | background | 6000 |
| Likes | likes | 6000 |
| Dislikes | dislikes | 6000 |
| Anything else | details | 10000 |
| Photo | image_url | importer trims HTTP(S) URL to 2048 UTF-16 units |

These client values supersede the earlier 2000/6000 memo for Persona audit guidance only. The browser counters are not confirmed current server limits. Captured pronouns options: not specified (stored empty string), she/her, he/him, they/them, she/they, he/they, any pronouns. Unknown values are review flags, not grounds for rewriting the player's identity. No age or gender enum for Personas inferred from Character. Nonempty name is required by captured editor save/export. Other fields may remain empty; do not force a full identity or role.

`vflip_persona_v1`, integer schema_version 1, `persona` object. Captured importer reads exactly the nine keys in the table; missing/nontext text is normalized to empty by client, image_url is sanitized, and is_default set false. The offline audit intentionally reports malformed authored fields instead of silently coercing them. Native export strips id, user_id, is_default, assignedAvatars, created_at, updated_at. The UI also offers Use in chats, Persona lorebook attachment and assignment to specific characters. These are separate manual account settings/associations; exact lorebook linkage serialization is not established by the explicit import mapping. Do not promise preservation of account associations on import. Do not infer identity or access from a display name.

The 22 native-shaped Persona examples in Forge_R2.17J_P4_STANDALONES_PERSONAS_UTILS.zip are reconstructed artifacts, not fresh vFlip exports. All include the extra `anythingElse` field, not read by the captured importer. Do not automatically copy, drop or merge that field into `details`. Compare and reconcile the player's intent first. Native imports and current Persona activation/precedence remain untested; Chat > Persona > World > Character > Lorebook remains creator-reported, not a runtime guarantee.

## Native export corroboration (0.16.1-alpha, 2026-11-27)

A fresh creator-provided JSON export has exactly `schema: "vflip_persona_v1"`, integer `schema_version: 1`, and a `persona` object containing all nine keys in the table. All nine values are strings in this sample, including the hosted HTTPS WebP portrait in `image_url`. The text fields retain embedded line breaks. The sample uses `he/him` and contains no account settings, IDs, `anythingElse` alias or separate lorebook references. This confirms serialization of the populated fields, not that those fields are always required, that image references survive reimport, or that account associations are exported elsewhere. The prior 22 Forge examples remain reconstructed historical evidence. No live import, limit test, association test, media fetch or runtime test was performed. No creator content is bundled.
