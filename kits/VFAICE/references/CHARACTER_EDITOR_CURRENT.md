# Character editor — current creator-provided transcription (2026-11-26)

Evidence: the user's French transcription of Essentiel, Détails, Mise en scène, Carte, Style de chat and Avancé in the current conversation. This supersedes older Character limits in PLATFORM_BASELINE and NATIVE_FORMATS. The older captured client source establishes some JSON mappings, not today's complete serialization or server acceptance. Do not extrapolate Character changes to World or Persona. The public/private and Limited/Limitless settings are distinct. Age 18+; upper bound not supplied.

## Field inventory and maximum counters
| Current surface | Field | Counter / option | Native mapping or status |
|---|---|---|---|
| Essentiel | Photos / cover | first gallery image is cover; 8 photos (Détails) | gallery; cover handling verify |
| Essentiel | Name | 60 characters | name |
| Essentiel | Gender | Femme / Homme / Non-binaire | gender; current wire enum verify |
| Essentiel | Age | 18+ | age representation verify |
| Essentiel / Style de chat | Personality / how they speak | 140000 | personality (mapping from earlier evidence) |
| Essentiel / Style de chat | Visible opening | 80000 | greeting; firstMessages[].text for alternate (same cap inferred, not independently supplied) |
| Essentiel / Carte | Public bio | 20000 | bio; styled text, Markdown Source, images/GIF/color |
| Essentiel / Carte | Tags | up to 80; catalogue or custom #tag | tags; Dead Dove/Smut/Limitless require age verification per UI |
| Essentiel / Carte | Rating | Limited / Limitless | contentRating limited/limitless; adults only in Limitless |
| Essentiel / Carte | Visibility | Public / Private | current key not verified; private usable by owner, not discoverable/shared |
| Détails | Chat name | optional; current counter not given | chatName, prior memo 40 |
| Détails | Chat background | image/GIF <=25 MB; MP4/WebM/MOV <=12 MB and <=8 sec; fallback portrait; character chats outside world location | serialization not verified; separate asset |
| Carte | Bio stacked-image gap | example UI value 12px; 0 merges; range unknown | current key unverified |
| Carte | Soundtrack | optional SoundCloud track/playlist/profile | soundcloudUrl from capture; old memo max 2048 |
| Style de chat | Scenario | 40000 | scenario |
| Style de chat | Private opening staging / setup | current counter absent; old memo 4000 | greetingSetup / firstMessages[].setup |
| Style de chat | Alternate openings | count unknown | firstMessages; objects text/setup observed in captured JS |
| Style de chat | Example dialogue | optional, cap unknown | exampleDialogue |
| Style de chat | Lock visitor persona | off default; on hides persona selection and keeps written visitor role | key and role representation unverified |
| Style de chat | Let AI decide | on = natural rhythm; off = explicit controls every reply | creatorControls object observed, exact latest shape unverified |
| Style de chat | Player agency | Strict shown; strict is safe default | historical guided option not retested |
| Style de chat | Initiative | Balanced shown | low/high historically reported, not retested |
| Style de chat | Reply length | Medium shown | short/long historically reported, not retested |
| Avancé | Generate definition | fill empty optional sections, then refine | UI tool; not an import field |
| Avancé | Appearance, Background, Psychology, Behavior, Relationships, Voice, Guidance, Sexuality, Intimacy | 16000 each | definitionSections.{appearance,background,psychology,behavior,relationships,voice,guidance,sexuality,intimacy} |
| Avancé | ElevenLabs character voice | generate 3 unique options from character, choose one; optional voice description | current serialization and description cap unknown; distinguish speech synthesis from text voice |
| Avancé | Main prompt override | 20000 | systemPrompt (captured key) |
| Avancé | Post-history instructions | 8000 | postHistoryInstructions (captured key) |
| Avancé | Character note | 4000 | characterNote (captured key) |
| Mise en scène | Story Visuals | 50; finished character responses monitored; best visual selected; no AI memory injection; unlock to persistent album | storyVisuals; exact triggers and storage schema unverified |

Counters are storage/authoring limits, not context or token allowances. Rich text source may include formatting and media; exact counting method (rendered vs raw, Unicode units) unverified. Report both code points/UTF-16 where possible; warn rather than assert live import rejection. Same cap for alternative text is a conservative design assumption; 4000 for setup, 40 for chat name, 2048 SoundCloud URL remain historical. No invented custom-tag length or max age. No automatic public publication. Never put media binary/base64 into URL fields.

## Mise en scène — native Story Director features
- Initial relationship: Inconnu, Curieux, Complice, Proches, Liés; functions of selected level unlocked at first message. Starting relationship must respect scenario and player consent; do not force player feelings or actions.
- Visibility: chapter and progress gauge / completely hidden / chapter name only. The system itself is not exposed as such to character.
- Progression modes: natural conversation + creator rules / only on creator-rule triggers / no progression. Chapters replace fixed Inconnu → Lié scale. Add/remove/rename; emoji, name, starting value, maximum, description. Previous memo's band limits (label 40/guidance 500/icon 12) not retested; no new numerical range implied.
- Relationship loss: natural decrease toggle. Chapter regression: independent toggle, below exit threshold. Maximum natural change per message applies to conversational drift, not creator rules. Exact bounds and sequencing unknown.
- Variables: independent counters (alert, coins, lies). Story gauges: independent forces (trust, distrust etc.). Scars: cap a gauge until repair conditions satisfied. Endings: terminal or defining relationship outcomes (rivalry/loyalty etc.; whether terminal in runtime unknown).
- Rules: deterministic triggers, single or repeated; precise triggers, one-time choices, branches, world location unlocks. Conditions and effects DSL, conflict order, events, scope and replay semantics not transcribed. Do not invent JSON keys or assume rule execution order.
- Built-in test: hypothetical bond + message, reports chapter and rules that would trigger, without saving or sending real message. Use this for positive/negative/boundary tests and record observed outcomes, not as proof of entire runtime behavior.
- Story Visuals: visuals do not insert facts into AI memory; preserve canonical facts separately in appropriate narrative fields or lore. Character album unlock is persistent according to UI, not proof of export serialization.

## Prompt discipline
Main override replaces writing-style instructions for this character; content rules, real capabilities and photo protocol remain active. Post-history instructions are last after conversation and take precedence over preceding text, including scene, per UI; use one or two durable rules. Character note inserted a few messages before end; stable concise facts/habits. Exact insertion depth not stated. Leave overrides empty unless required, avoid conflicting directives across these fields, preserve user agency and avoid repeating entire character definitions. This is a more precise description of three fields, not proof of universal cross-layer precedence. Private staging/setup is model-facing and not visible in bubble, not a secrecy guarantee against generated output.

## Remaining information needed
Current native Character export with all advanced controls enabled (synthetic/private example, no account tokens). In particular: new Story Director rule/condition/effect editors and test screen, actual min/max counters and field types; automatic control toggle and persona lock payload; media, spacing, TTS voice IDs; visibility and initial relationship serialization; alternate setup/voice description/dialogue limits. Current UI transcription verifies capabilities, not exact JSON payload keys. Native advanced options must stay editor-ready design notes until verified. No changes to other platform tools or source content.
