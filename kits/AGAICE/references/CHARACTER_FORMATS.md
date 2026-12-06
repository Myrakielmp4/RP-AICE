# Character formats — user-witnessed 2026-11-28

Evidence: three JSON exports supplied by the creator as accepted formats, identical test character. This is stronger than generic V2 interchange speculation, but not a full native schema or a new import/readback test. Exact source data stays with the creator; examples in this kit are synthetic. Do not copy metadata from the test bot. No image bytes or PNG were provided, no native book or scenario JSON in this batch.

| Role | Agnai JSON (`kind: character`) | Tavern legacy JSON | Agnai's V2 export (`spec: chara_card_v2`, `spec_version: 2.0`) |
|---|---|---|---|
| Character name | `name` | `char_name` | `/data/name` and root `name` |
| Character personality/core | `/persona/kind: text`, `/persona/attributes/text: [string]` | `char_persona` | `/data/description`, root `description`, `/data/extensions/agnai/persona` (same text in witness) |
| Additional personality | persona attributes if actually supplied | not observed separately | `/data/personality`, root `personality` (empty in witness) |
| Public/cosmetic creator note | `description` | not present | `/data/creator_notes` |
| Situation | `scenario` | `world_scenario` | `/data/scenario`, root `scenario` |
| Opening | `greeting` | `char_greeting` | `/data/first_mes`, root `first_mes` |
| Demonstrations | `sampleChat` | `example_dialogue` | `/data/mes_example`, root `mes_example` |
| Alternatives | `alternateGreetings` | not present | `/data/alternate_greetings` |
| System instruction | `systemPrompt` | not present | `/data/system_prompt` |
| Post-history instruction | `postHistoryInstructions` | not present | `/data/post_history_instructions` |
| Prefill | `prefill` | not present | not present in supplied export |
| Insert/depth | `insert: {prompt,depth}` | not present | `/data/extensions/depth_prompt` |
| Visual prompt | `appearance` | not present | `/data/extensions/agnai/appearance` |
| Voice, sprite, opaque JSON | `voice`, `sprite`, `json` | not present | `/data/extensions/agnai/{voice,sprite,json}` |
| Metadata | `tags`, `creator`, `characterVersion` | not present | `/data/{tags,creator,character_version}` |
| Account/time/culture/visual metadata | `userId`, `createdAt`, `updatedAt`, `culture`, `visualType`, `voiceDisabled` | not present | not present in supplied export |

## Same-format optimization
1. Detect by discriminators and actual shape, not filename. Do not mistake `description` in the native object for the model-facing description of V2. The guide says the native Description is cosmetic outside character generation, and Appearance Prompt is for images. Move enduring visual/anatomical capabilities into the actual persona when they are established facts; preserve the image field for visual fidelity. No blanket duplication of cosmetics into context.
2. In the V2 witness, all six root mirrors match `data`; the character core also matches the single-element text persona. Count these as serialization mirrors, not three simultaneous prompt injections. If any disagree, preserve all originals and request or establish precedence using actual readback; never select one silently. Synchronize existing concordant mirrors when revising a fact. Nonempty V2 `personality` or multi-string/non-text Agnai persona requires separate semantic review; no automatic flattening or guessing join delimiters. Keep the actual persona kind and all attributes when editing. W++ is legacy guidance, not a forced migration.
3. Keep `insert`/`depth_prompt` as a pair; depth 3 is an observed value, not universal/default. Preserve `prefill`, empty objects, null sprite, booleans, metadata and unknown extensions in same-format changes. Do not invent account IDs, timestamps, asset URLs, image data, author or flags. Do not set dates to now just because content changed; application-owned metadata is left to application. Distinguish intentionally empty greetings from missing required native fields; existing narrower V2 helper is an authoring profile, not a global native requirement.
4. Identify literal UI labels copied into real instruction fields (e.g. "Character System Prompt (optional)") as review candidates; remove only if confirmed dummy values, not if genuine instruction. A foreign-platform integration paragraph is not proof of native capability. Replace actual incompatible assumptions with Agnai-appropriate behavior or preserve as explicitly non-executable fictional premise; use Bridge for foreign conversions and record losses.
5. The legacy export represents only five fields. Do not promise that it preserves alternates, notes, prefill, tags, voice, depth or other resources. For new rich content prefer the native editor/native JSON profile with source-confirmed metadata or the richer V2 form. If output must be legacy, list unsupported information and seek a reviewed conversion via Bridge; never silently drop it.
6. Existing `audit`, `build`, `compare`, `audit-card-book` remain bounded V2 helpers; use `inspect-character-profile` and `revise-character-profile` for the newly witnessed shapes. These are optional same-format structural checks. The revision helper edits only present explicitly mapped fields, and returns complete JSON; the LLM can author missing fields when their shape is evidenced, with a manual review of the target editor. Opaque keys remain intact. No native certification.

**Same-format revision guard (0.24.5).** For `insert` and `depth_prompt`, only `prompt` and `depth` are writable in this helper. Existing unknown members are retained byte-equivalently at the JSON value level; a complete inspected object may be resubmitted only if its unknown members are unchanged. For V2 with an embedded Agnai persona (including opaque forms), adding, replacing or clearing a nonblank additional `personality` requires a separate semantic review; a no-op or unrelated edit preserves it unchanged. Portable V2 without embedded persona keeps its ordinary personality revision route. Do not mistake the conservative helper restriction for a native platform prohibition. Guide and public character-editor field descriptions consulted 2026-12-01: https://agnai.guide/docs/creating-a-character/ and https://agnai.chat/character/create (search-visible documentation only, not a live authenticated import or full policy refresh).

For new cards, use the matching templates; replace illustrative text, do not export a blank template as finished content. Rich native template omits server-owned time/account metadata by design; re-export from editor to establish full native object if needed. If actual format changes, preserve user witness, verify source and update contract. JSON structure is not an optimization score.
