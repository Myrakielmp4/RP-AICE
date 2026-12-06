# Conversion workflow — Bridge 0.1.1-alpha

## Scope
Local, deterministic, reversible-by-retaining-source preparation for Saucepan. The converter is an optional host tool, not an LLM or a platform importer. It does not rewrite prose, infer warnings, execute code, verify UUID ownership, attach resources, call a model or publish. Existing Saucepan backups should be edited in place on a copy with unknown keys preserved; this builder is for new candidates, not full backup overlays. Keep the original independently; the plan hash is SHA-256 of canonicalized JSON, not raw-file bytes.

## Stage 1: prepare
`python bridge.py convert source.json --output plan.json`
For an unnamed SillyTavern World Info: `python bridge.py convert world.json --name 'Lantern Harbor' --output plan.json`.
Read `draft`, `mapping`, `review`, `unmapped_tags`. Review findings refer to source paths; source values are not duplicated in the report. The draft is deliberately not a native payload.

| Source | Treatment |
|---|---|
| Tavern V2 | description/personality/scenario become provisional Core sections; first_mes + alternate_greetings become titled starters; dialogue preserved. Creator notes never become public by default. system_prompt, post_history_instructions, character_book and extensions are flagged for manual adaptation. |
| vFlip character | chatName/name mapped to name/display_name; bio proposed as public profile, personality + definitionSections + scenario to provisional Core. Exact duplicate blocks suppressed; no semantic merge. firstMessages can be strings or objects with text/setup; setup and other metadata flagged, not inserted as global facts. Controls, rating, age/gender, resources, images, prompt settings remain review tasks. |
| vFlip authoring-only | bio is character definition, not assumed public; supports first_message and alternate_first_messages. Source warning remains explicit. |
| vFlip lorebook / ST World Info / standalone `lorebook_v3` | one draft chapter per enabled nonempty entry; source titles/text retained, literal keys represented as semantic cues, never claimed executable. Disabled entries withheld. Review every activation and metadata field; no claim about equivalent gating, priority, randomness, cooldown, regex, insertion, recursion, secondary keys or constant inclusion. Unnamed books require supplied name. |
| vFlip persona / world / arbitrary scripts | unsupported by builder; editor specification only until evidence. |

For both character shapes, invalid Companion tags are listed, not guessed; valid slugs are suggestions, not classification approval. Review essential agency rules and Core independence from AP, scene-specific setup (including default greetingSetup), public description and warnings, all starters and related lore. For lorebooks separate public knowledge and private truths; do not attach a secret merely because it was mapped. Regroup chapters and keep coherent chunks paste-safe; preserve raw original. Embedded books, stateful mechanics and unsupported source logic require separate work. Do not mark review complete until these are resolved or the user explicitly accepts their loss. In particular, do not equate a textual cue with a conditional trigger. No source-specific content is bundled in release.

## Stage 2: build
Create a request JSON with `draft` (reviewed draft), `metadata` and `reviewed: true`. This last field is a user/editor attestation, not independently verified. Provide explicit public text, tags and classification flags. See templates.

For converted lore use the source-bound builder described in PRIMARY_LORE_ROUTES.md: include the original source, exact hashes, classification review and every resolution; the older source-free manual builder cannot check conversion losses.

For a new JSON export, generate one fictive UUID v4 for the resource `id` and reuse it for `image.id` (Companion) or `image_id` (Lorebook), unless explicit UUIDs are supplied. `metadata.object_id` and `metadata.image_id` are optional; one supplied UUID fills both fields, two explicitly supplied UUIDs are preserved. Omit unspecified identifiers or use null; malformed non-null values block output. Generate distinct chapter UUIDs when `chapter_ids` is omitted/null; explicitly supplied chapter IDs must be valid, distinct and separate from object/image IDs. Never invent an author/account ID, a reference to an existing external resource or a portrait reference. Fictive IDs are local placeholders, not evidence of remote ownership, media upload or import acceptance. Keep existing backup IDs unchanged during intentional maintenance.

`python bridge.py build-saucepan request.json --output candidate.json`
The response includes ready, payload, errors, audit and native_verified:false. `ready` means local candidate checks passed only. `--output` writes only on success, exclusively creates a new file (refuses overwrite). Visibility always private; locked_starting_message and open_definition default false unless explicitly supplied; other server-side fields are not guessed. Companion public text and classification flags must be explicitly supplied. No actual import, ownership, tokenizer, moderation or retrieval check. Inspect warnings and review the candidate in Saucepan, then preserve an accepted backup. Never use candidate as proof of a successful import.

## Next work
Additional independently verified destination adapters, loss-aware transfer of scenario-specific setup, batch queue, and native import verification. Native backup maintenance and Playbook engineering remain in SPAICE. No universal execution engine.
