# Wave 9 — reviewed V2 candidates

## Tavern Studio (`tavernstudio`)

Tavern Studio supports original PNG and JSON character cards, independent world books, presets and local GGUF models. Import preview offers rename, overwrite or skip on duplicate names; encrypted cards may need a password. Review model backend and world bindings independently. This tool builds only bounded text-only V2 JSON candidates. No encryption bypass, native backup generation or automatic overwrite.

Sources: https://tavernstudio.com/docs/en/import-character-card/ ; https://tavernstudio.com/docs/en/interface-overview/

## AI Revival (`airevival`)

AI Revival imports Tavern V1–V3 PNG or JSON as a persona. The compiled system prompt is limited to 32000 characters and each greeting to 4000; lorebooks, group-only greetings, extra assets and CHARX are not imported. Macro substitution and model selection require review. Local checks conservatively limit individual greetings to 4000 UTF-16 units and combined source text to 30000 units; these do not simulate prompt compilation or guarantee no truncation. No automatic publication.

Sources: https://ai-revival.com/guides/import-character-cards ; https://ai-revival.com/guides/persona-hub

## CharTale (`chartale`)

CharTale documents V1–V3 PNG, JSON, YAML and CHARX imports, with greetings becoming scenarios and lorebooks becoming worlds, private by default. Published file ceiling is 16 MB; the local JSON candidate check uses 16000000 serialized UTF-8 bytes conservatively. Standalone world import is documented with up to 500 entries. This release constructs bounded text-only V2; generic Bridge container tools are separate. No native world export, translation or activation equivalence asserted.

Sources: https://chartale.app/import/sillytavern-card ; https://chartale.app/fr/facts

## Errata (`errata`)

Errata documents a Tavern V2/V3 JSON and PNG importer with character, knowledge, guideline and prose fragments. Main greeting becomes opening prose; scenario becomes knowledge and system prompts become sticky guidelines. Fragment name limit is 100 characters; a local source-name check uses 100 UTF-16 units, but generated names require review. Treat variants as branches, not successive events. This tool generates bounded V2 candidates, not native fragment bundles or prose-chain documents.

Sources: https://github.com/tealios/errata/blob/master/docs/fragments-and-prose-chain.md ; https://github.com/tealios/errata

Use `plan-portable-character` and `build-portable-character`. Retain source fingerprint and target-specific review. Source V2 checks run at plan; reviewed foreign-source data checks run at build. No native certification.
