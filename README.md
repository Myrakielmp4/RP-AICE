# RP-AICE Suite

![RP-AICE Suite logo](assets/logo.png)

**Roleplay AI Content Enhancer — a free, open-source collection of AI-assisted content creation, editing, quality review and conversion specialists.**

RP-AICE is for creators of roleplay characters, bots, personas, worlds, scenarios, lorebooks, and native mechanics. It works with a compatible language model as an editorial assistant, not as a roleplay platform, model, game engine, or hosted API. Each specialist contains the instructions, platform references, templates, skills and optional validation tools needed for its target platform.

The suite itself is free to use, modify and redistribute under the [GNU General Public License v3.0](LICENSE), subject to third-party rights. The model or roleplay service you choose may have its own costs, terms and content restrictions.

## What it can do

- **Create:** turn a brief into coherent native-ready content while preserving player agency.
- **Review and score:** evaluate narrative quality, consistency, behavior, context efficiency, and platform compatibility using the selected kit's criteria.
- **Correct and optimize:** fix contradictions, redundancy, formatting, and mechanical problems without silently deleting unique information.
- **Convert:** use RP-AICE Bridge to map content between platforms, identify unsupported fields and preserve original material.
- **Validate:** distinguish editorial review, structural validation, simulation, actual import, and live-model evidence.

The assistant must not invent missing canon, pretend to have read unavailable files, or claim that a simulated test proves native execution.

## Quick start — hosted LLM chat

No RP-AICE installation is required.

1. Choose a specialist from the platform table below. Open its directory and read its `README.md`.
2. Retrieve that **entire specialist directory**, keeping the original relative paths, together with the root `LICENSE` and applicable notices. Clone the repository using the command in the local section or download the files from the same GitHub revision. Do not mix different specialist versions. The current distribution uses ordinary source directories: references to attaching a kit ZIP in older specialist instructions mean supplying the corresponding directory/files in this distribution. You do not need to create an archive.
3. Start a new conversation or project in a compatible hosted LLM that can read uploaded files or a connected repository. Add the selected kit's resources. Set `PROJECT_INSTRUCTIONS.txt` as project instructions when the host supports this; otherwise provide its contents as the initial instruction message.
4. Tell the assistant to read `AGENT.md` first, then the relevant references, skills, rules and templates. If it cannot access a required file, supply that file or let it explicitly mark the result provisional. A URL alone does not guarantee repository access.
5. Provide your source material or creative brief, specify the target platform and desired content type, and select creation, review, optimization, or conversion. Keep originals separate from generated output.
6. Review the result, ask for exact native fields or files, and import or paste only the relevant output into the target platform. Retain the source and verify the actual editor/import behavior.

For hosts with attachment or context limits, keep the full kit available locally or in a connected repository, provide the entry-point instructions and load only the applicable references and templates as needed. Do not spend the context budget on all kits or the entire community library. A referenced resource is not available until the host can actually read it. Do not silently substitute a generic prompt for a specialist. If the host cannot read the necessary files, use a compatible file-aware host or a local agent instead.

### Example first message

```text
Use the supplied JAICE specialist for JanitorAI.
Read PROJECT_INSTRUCTIONS.txt and AGENT.md, then the relevant native
references, rules, skills and templates.
Create a character from the brief below, with complete native fields.
Preserve player agency and distinguish verified constraints from assumptions.
Return only the requested content and clearly report any validation limits.
[Insert brief or attach source files.]
```

Examples of possible hosts include ChatGPT, Claude and Gemini in configurations that support the necessary file access and context. This is not a claim that every account tier, model or configuration supports the entire workflow. A host without code execution can use manual checks; optional scripts require an appropriate execution environment.

## Local use — local model + file-aware assistant

RP-AICE does not require a separate server or paid service. You need your own local LLM runtime and a chat or coding agent capable of reading the kit's files. A text-only model can work with manually supplied relevant resources, but cannot independently access files or run validators.

### 1. Get the source

Install a current Git version with SHA-256 repository support if needed, then run in a terminal (Windows, macOS or Linux):

```sh
git clone https://github.com/Myrakielmp4/RP-AICE.git
cd RP-AICE
```

For a single kit, Git sparse checkout is optional:

```sh
git clone --filter=blob:none --sparse https://github.com/Myrakielmp4/RP-AICE.git
cd RP-AICE
git sparse-checkout set kits/JAICE
```

Replace JAICE with the specialist directory you need. For optional suite-wide references, include `docs` in the same selection (for example `git sparse-checkout set kits/JAICE docs`). The root license and applicable notices must accompany redistribution. Git preserves exact kit bytes via `.gitattributes`; do not normalize kit line endings or regenerate manifests to compensate for a modified checkout. If an older checkout has changed line endings, use a fresh clone. Sparse checkout is suitable for editorial work but does not contain every kit required by the repository-wide integrity check.

### 2. Connect your local model

Choose a locally installed instruction-following model and a compatible runtime such as llama.cpp or Ollama. A file-aware client or coding agent (for example OpenCode configured with a compatible local provider) can expose the working directory to the model. Follow the runtime/client's own installation and provider configuration instructions; RP-AICE does not bundle model weights, a runtime, provider configuration or a separate local agent.

Choose a context window large enough for the relevant references and your source. Model size, quantization, RAM and VRAM determine feasibility; a smaller model may miss instructions or make unreliable judgments. Use a new chat for each task or a well-maintained project context. Avoid loading all kits into a single prompt.

### 3. Start the specialist

Open the repository or selected kit directory in the local assistant. Give it read access to that kit and a separate writable workspace for your own material. Copy `PROJECT_INSTRUCTIONS.txt` into the assistant's project/system instructions if supported, then instruct it to read `AGENT.md` and the applicable resources. For example:

```text
Work as the RP-AICE specialist in kits/SPAICE.
Read kits/SPAICE/PROJECT_INSTRUCTIONS.txt and kits/SPAICE/AGENT.md.
Use the applicable native references, skills and templates.
Review the companion in my separate workspace, preserve the original,
and write only the requested revised native content to my output folder.
Run relevant local validators if available; report unverified native behavior.
```

Never grant an agent broader filesystem or network access than needed. Disable remote providers, telemetry and cloud sync if fully offline use is required. A file-aware local agent may support shell tools; review any commands before approving them.

### 4. Optional local validation

The kits include optional tools and tests, where provided. Consult the specialist's README and its documented commands rather than guessing a common CLI. Python 3.10+ and, for relevant JavaScript simulation, Node.js may be required. They are **not prerequisites for the editorial chat workflow**.

The following developer commands require a **complete checkout** of the repository, even when `--only` selects a subset of tests. If you previously used sparse checkout, run `git sparse-checkout disable` first. Do not treat a deliberately partial checkout as an integrity failure in the downloaded kit or regenerate its manifest. From the repository root:

```sh
python -m unittest discover -s ci -v
python ci/run_kits.py --integrity-only
python ci/run_kits.py --only JAICE --only SPAICE
```

These commands check the suite and run available local tests; they do not prove a specific model's behavior, native platform execution, or a successful import. For developer controls and optional runtime dependencies, see [ci/README.md](ci/README.md). Individual-kit authoring and the host-side tools documented by that kit do not require a complete checkout.

### 5. Deliver and import

Ask the assistant to produce the requested native fields/files, keep incompatible information separately, and check the final delivered files. Do not import the kit itself into the roleplay platform. Check that the actual platform supports the requested resource type and verify retained content after import. Keep your personal content outside this repository unless you deliberately intend to share it.

## Platform specialists

**Available** means a specialist is included in this repository. It does not imply that every feature, version, account tier, import/export route or live behavior has been verified. Each linked kit contains its own more detailed instructions and versioned references; use these rather than extrapolating capabilities from other platforms. The 37 platform specialists and the separate Bridge have independent versions, listed in [the active kit inventory](ci/KIT_PINS.json).

| Target platform | Specialist | Content focus |
| --- | --- | --- |
| JanitorAI | [JAICE](kits/JAICE/README.md) | Character and scenario definitions, personas, lorebooks, and native JavaScript script content; optional analyzers and simulator. |
| Saucepan | [SPAICE](kits/SPAICE/README.md) | Companions, lorebooks, Playbooks, native prompt fields, and evidence-based import preparation. |
| vFlip | [VFAICE](kits/VFAICE/README.md) | Characters, personas, Worlds, lorebooks, relationship and AI guidance fields; native editor-aware preparation. |
| SillyTavern | [STAICE](kits/STAICE/README.md) | Character cards (including V2/V3), World Info, prompts, and Quick Replies; optional native-format tools. |
| AICharacterCards | [ACCAICE](kits/ACCAICE/README.md) | Portable character cards, catalog metadata, public previews, and submission review. |
| AI Dungeon | [ADAICE](kits/ADAICE/README.md) | Scenarios, openings, AI Instructions, Plot Essentials, Author's Notes, Story Cards, and documented script hooks. |
| Agnai Chat | [AGAICE](kits/AGAICE/README.md) | Characters, Memory Books, Library Scenarios, scope, triggers, and context budgets. |
| AI Revival | [AIRAICE](kits/AIRAICE/README.md) | Character authoring, supported editor fields, and platform-specific content review. |
| anime.gf | [ANAICE](kits/ANAICE/README.md) | Character profiles, openings, tags, visibility, and editor field mapping. |
| Character Agent | [CAGAICE](kits/CAGAICE/README.md) | Character/persona content, supported card formats, lore scopes, greetings, and launcher content planning. |
| CHUB | [CHAICE](kits/CHAICE/README.md) | Character cards, Character Books, lore activation, public descriptions, and documented Stage content. |
| Clank World | [CLAICE](kits/CLAICE/README.md) | Platform-specific character authoring, native editor mapping, and review. |
| CrushOn | [COAICE](kits/COAICE/README.md) | Characters and World Cards, including documented entry scopes and activation conditions. |
| CharSnap | [CSAICE](kits/CSAICE/README.md) | Character descriptions, openings, tags, and supported editor fields. |
| Character Tavern | [CTAICE](kits/CTAICE/README.md) | Character cards, Character Books, public metadata, and supported writing-style and memory prompts. |
| CharTale | [CTLAICE](kits/CTLAICE/README.md) | Character definitions, reusable world lore, retrieval hints, and source-linked import review. |
| ChatterUI | [CUIAICE](kits/CUIAICE/README.md) | Character cards, greetings, voices, and linked lore, according to client-version evidence. |
| Caveduck | [CVAICE](kits/CVAICE/README.md) | Characters, Keyword Books, episodes, variables, dice rules, and documented widget content. |
| CharacterVault | [CVLAICE](kits/CVLAICE/README.md) | Character-card and linked lore preparation, public metadata, rights, and private-note separation. |
| DreamGen | [DGAICE](kits/DGAICE/README.md) | Plots, settings, character and scenario elements, styles, openings, and examples. |
| Errata | [ERAICE](kits/ERAICE/README.md) | Character, Knowledge, Guideline, Prose and Marker fragments; narrative and timeline continuity. |
| FictionLab | [FLAICE](kits/FLAICE/README.md) | Characters, scenario content, public presentation, and documented native fields. |
| HammerAI | [HAICE](kits/HAICE/README.md) | Character definitions, openings, public descriptions, and platform-specific content preparation. |
| Harpy | [HARPAICE](kits/HARPAICE/README.md) | Character profiles, scenarios, independent openings, group roster and free-versus-paid editor route review. |
| Moescape | [MOAICE](kits/MOAICE/README.md) | Character content, supported native fields, public presentation, and conversion review. |
| MuahAI | [MUAICE](kits/MUAICE/README.md) | Core Data/Core Prompt, Look Like, X-Card transfer review, independent openings, and slot-aware memory review. |
| RinChat | [RICAICE](kits/RICAICE/README.md) | Bounded V2 card preparation, manual AICC editor routes, lore/memory, Game Mode and extension authoring review. |
| RisuAI | [RISAICE](kits/RISAICE/README.md) | Character cards, lore and supported native content, RisuRealm presentation, and format review. |
| RedLine | [RLAICE](kits/RLAICE/README.md) | Universe, Story Template, Character/OC profiles, openings, Codex, Secrets, Systems/Forge, media and HTML; manual editor-ready alpha. |
| SpicyChat | [SCAICE](kits/SCAICE/README.md) | Character definitions, public descriptions, greetings, and supported editor fields. |
| ScyllaChat | [SCYAICE](kits/SCYAICE/README.md) | Character content, local library metadata, and portable creator notes. |
| Tipsy | [TIAICE](kits/TIAICE/README.md) | Single/multi-character Background, public Description, independent openings, Role Cards and attachment-aware review. |
| Talemate | [TMAICE](kits/TMAICE/README.md) | Scenes, cast, knowledge, episodes, game-state context, and player-role separation. |
| Tavern Studio | [TSAICE](kits/TSAICE/README.md) | Platform-specific character and narrative content authoring and native field review. |
| TavernAI | [TVAICE](kits/TVAICE/README.md) | Legacy/current character formats, room participants, World Info, and supported prompts. |
| Wyvern | [WYAICE](kits/WYAICE/README.md) | Characters, worlds, parties, Lexicon, lore, and documented StoryEngine content. |
| Xchar | [XAICE](kits/XAICE/README.md) | Profiles, advanced Definition/OOC, greetings, personas, and cross-conversation memory review. |

### Cross-platform conversions

[**RP-AICE Bridge**](kits/RP-AICE-Bridge/README.md) is a separate specialist, not an additional roleplay platform. Give it the source content, source platform, destination platform and intended output. It identifies native equivalents, incompatible mechanics, omitted fields and manual adjustments; use the destination specialist for final native authoring and validation. Keep an independent source and never assume a lossless conversion where formats differ.

### Registered platforms — upcoming updates

These platforms do **not** have an active specialist in this release. Their inclusion records research or intended work, not a promise of a release date or compatibility.

| Platform | Status |
| --- | --- |
| Afterglowchat | Next update / research pending — no current creation contract verified. |
| Pinkerton AI | Next update / research pending — creation contract not sufficiently verified. |
| DarluxAI | Next update / research pending — creation contract not sufficiently verified. |
| DarLink | Next update / research pending — creation contract not sufficiently verified. |
| Backyard | Historical migration research only; closure was recorded in the source register but has not been reverified. No active specialist; a future update is conditional on availability. |

## Suite-wide validation status (2026-12-08)

**Current inventory: 38 kits (37 platform specialists and Bridge).** [RLAICE](kits/RLAICE/README.md) V 0.2.0.2026.12.08 is the first public RedLine alpha, based on the creator-supplied 5 December guide and 8 December editor report. [Targeted CI](https://github.com/Myrakielmp4/RP-AICE/actions/runs/48087000302) passed 74 tests with zero skipped and verified all 38 kit inventories; the other 37 pins are unchanged. The local worksheets are not native imports; native acceptance and a dedicated automated Bridge mapping remain unverified. The full regression of the preceding 37-kit inventory remains the historical baseline below.

**Previous 37-kit baseline (2026-12-07): all 36 then-active platform specialists and Bridge completed the context-scope and content-production review.** The [full regression on the published kit inventory](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47793148669) succeeded at commit `b8db1d8e30605114d239950a98ab2fd080758132eeedcf0e076c6b839b869c2e` on 2026-12-07: 24,772 kit tests, zero failures, zero skipped; 5,965 verified kit members; 27 additional CI infrastructure tests. All reported kit versions and member counts match the pinned inventory. The Lua and image-inspection test dependencies were available in this run; WYAICE's previously skipped Lua test was executed successfully. These are local regression and integrity results, not native import, live-model, current policy or free-account acceptance. No remaining specialist is outstanding in this review cycle.

### Historical review sequence (2026-12-06 to 2026-12-07)

The initial contextual audit covered STAICE, ACCAICE, JAICE, VFAICE, SPAICE and Bridge. See [the dated results](docs/COMMUNITY_LIBRARY.md#context-scope-review-cycle--final-local-regression-evidence-2026-12-06) for their 6,241 successful local regression tests. The subsequent [whole-suite regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47673818604) passed 24,534 tests, with zero skipped, and verified 5,965 kit members across all 37 kits at commit `7d3fa6906315f70e2693f1fd9ea39329a4c6f57567f2a991124a44379f15e7d5`. AGAICE was subsequently updated to V 0.25.0.2026.12.06 for its Memory Book context review, passing [637 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47675056960), with all 37 kit inventories verified. CHAICE was subsequently updated to V 0.24.0.2026.12.06 for its Character Book context and conservation review, passing [616 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47677420272) on its review branch before publication. RISAICE was subsequently updated to V 0.24.0.2026.12.06 for its literal lore context and module conservation review, passing [608 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47677925430) on its review branch before publication. CAGAICE was subsequently updated to V 0.23.0.2026.12.06 for its launcher and chat lore context review, passing [592 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47678614936) on its review branch before publication. ADAICE was subsequently updated to V 0.23.0.2026.12.06 for its Story Card source conservation and context review, passing [610 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47679069780) on its review branch before publication. CVAICE was subsequently updated to V 0.23.0.2026.12.06 for its Keyword Book source conservation and explicit episode assignment, passing [621 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47679575952) on its review branch before publication. WYAICE was subsequently updated to V 0.23.0.2026.12.06 for its literal lore source conservation and recursive eligibility review, with [615 passing tests of 616 discovered, one skipped because Lua was unavailable](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47680022742), and all eight new lore checks passing before publication. TMAICE was subsequently updated to V 0.25.0.2026.12.06 for its scene knowledge conservation and qualified context budget review, passing [604 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47681080210) on its review branch before publication. ERAICE was subsequently updated to V 0.23.0.2026.12.06 for its branch-aware fragment conservation and context review, passing [626 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47681758790) on its review branch before publication. DGAICE was subsequently updated to V 0.23.0.2026.12.06 for its multi-interaction conservation and context review, passing [611 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47682854795) on its review branch before publication. FLAICE was subsequently updated to V 0.23.0.2026.12.06 for its Story Card source coverage and Memory Card branch provenance, passing [607 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47683393301) on its review branch before publication. CTAICE was subsequently updated to V 0.24.0.2026.12.06 for its Character Book scan-depth conservation and current writing/memory context review, passing [620 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47683975656) on its review branch before publication. CTLAICE was subsequently updated to V 0.24.0.2026.12.06 for its source-aware linked-world revisions and character attachment scope, passing [627 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47685098029) on its review branch before publication. COAICE was subsequently updated to V 0.23.0.2026.12.06 for its standalone lore placement and World Card context review, passing [612 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47685814240) on its review branch before publication. CUIAICE was subsequently updated to V 0.23.0.2026.12.06 for its standalone lorebook authoring and native import reconciliation, passing [581 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47686457019) on its review branch before publication. CVLAICE was subsequently updated to V 0.23.0.2026.12.06 for its V2 embedded lore and shared-book conservation, passing [586 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47687023022) on its review branch before publication. HAICE was subsequently updated to V 0.23.0.2026.12.06 for its native editor field allocation and context review, passing [614 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47687890607) on its review branch before publication. TVAICE was subsequently updated to V 0.23.0.2026.12.06 for its bounded TavernAI 2 TAI Pack 1.0 card authoring and independent Chat Presets, passing [578 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47688799648) on its review branch before publication. TSAICE was subsequently updated to V 0.24.0.2026.12.06 for its World Book context scope and declared migration association readback, passing [629 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47691477410) on its review branch before publication. SCAICE was subsequently updated to V 0.23.0.2026.12.06 for its source-only standalone lore allocation and context review, passing [610 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47693079684) on its review branch before publication. MOAICE was subsequently updated to V 0.23.0.2026.12.06 for its retrieval scope, creator preset separation and disclosure review, passing [612 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47694007194) on its review branch before publication. SCYAICE was subsequently updated to V 0.23.0.2026.12.06 for its embedded V2 character-book authoring and context scope, passing [614 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47694603324) on its review branch before publication. AIRAICE was subsequently updated to V 0.23.0.2026.12.06 for its direct persona authoring and storage/free-context distinction, passing [595 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47695350597) on its review branch before publication. ANAICE was subsequently updated to V 0.22.0.2026.12.06 for its explicit Studio transfer and independent opening context inventory, passing [590 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47696682662) on its review branch before publication. CLAICE was subsequently updated to V 0.21.0.2026.12.06 for its optional manual web lore, ensemble authoring and context review, passing [486 existing tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47698472491) on its review branch before publication. CSAICE was subsequently updated to V 0.22.0.2026.12.06 for its explicit editor and creator/player lore attachment scope review, passing [583 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47699856436) on its review branch before publication. HARPAICE was subsequently updated to V 0.21.0.2026.12.06 for its free group production, independent public openings and access-aware context review, passing [493 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47700570557) on its review branch before publication. MUAICE was subsequently updated to V 0.22.0.2026.12.06 for its slot-aware production and stored-text context inventory, passing [589 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47705317789) on its review branch before publication. RICAICE was subsequently updated to V 0.22.0.2026.12.06 for its native AICC authoring routes, lore/memory and game/extension review, plus stored-text V2 context inventory, passing [587 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47706112136) on its review branch before publication. TIAICE was subsequently updated to V 0.22.0.2026.12.07 for its stored-text context inventory, multi-character editor mapping, attachment-aware review and conflicting free-memory evidence, passing [586 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47791324755) on its review branch before publication. XAICE was subsequently updated to V 0.22.0.2026.12.07 for its character and persona context inventory, corrected cross-conversation memory guidance and free-access review, passing [591 tests, zero skipped](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47793003702) on its review branch before publication. Context-scope and content-production review has now covered all 37 kits (including Bridge). This completed the specialist-by-specialist campaign. The final full-suite regression succeeded as recorded above; native editor, provider, policy and actual free-context verification remain evidence-specific.

Development proceeds across every active specialist, using its actual supported content routes and evidence. Shared modules can be improved together when their contracts and original bytes agree; native fields, retrieval, mechanics, scoring and editorial requirements stay platform-specific. A full regression provides a starting baseline, not a substitute for individual production review. No automatic version bumps or new runtime solely to mark progress.

## Repository structure

```text
RP-AICE/
  README.md                 Public manual
  LICENSE                   GNU GPL v3.0
  AGENTS.md                 Development scope and instructions
  assets/                   Suite branding
  docs/                     Common contract and platform reference register
  kits/
    JAICE/
    SPAICE/
    VFAICE/
    STAICE/
    ...                     Other independent specialists
    RP-AICE-Bridge/
  ci/                       Developer-only validation and regression controls
  .github/workflows/         Optional GitHub Actions checks
```

Each specialist normally contains `AGENT.md`, `PROJECT_INSTRUCTIONS.txt`, `README.md`, `VERSION.txt`, `MANIFEST.sha256`, and the applicable templates, skills, references and tools. Version numbers are independent. The active files are distributed directly as source directories; there are no committed ZIP packages in the current tree. Git history retains earlier distributions.

The [common contract](docs/RP-AICE_COMMON_CONTRACT%20V%200.34.0.2026.12.01.md) and [platform guidelines register](docs/RP-AICE_GUIDELINES_REGISTER%20V%200.75.16.2026.12.01.md) are shared development references. They are versioned snapshots, not a substitute for checking current platform documentation. Historical release instructions that mention archive packaging describe earlier distribution workflows, not the current public repository format.

## Optional community books

The separate [RP-AICE Community Books](https://github.com/Myrakielmp4/RP-AICE-Community-Books) repository provides reusable native roleplay references and optional mechanics for supported platforms. See the [pinned release reference](docs/COMMUNITY_LIBRARY.md) for the audited snapshot, component versions and limitations. These books are optional, not dependencies of the specialists. Select only relevant resources and verify the actual target format; the suite does not automatically attach them or transfer the separate repository's rights. Use the matching target-native book or mechanics file rather than importing a foreign format. The pinned reference records the synchronized specialist versions and the distinction between static comparisons, executable mechanics and actual runtime verification.

## Public distribution and limitations

This repository publishes the suite, its original templates, tests, and technical references, not the maintainer's personal character roster, personas, worlds, or exported roleplay content. Source references to private materials are evidence notes, not downloadable user content. The public distribution omits private folder links and identifies certain private test sources generically. Earlier Git history may contain former release packages and references from before public distribution.

RP-AICE does not bypass platform rules, model restrictions, access requirements, or content policies. Generated files may require manual review; native import, live-model evaluation and real-world compatibility must be established separately. Keep personal data and credentials out of prompts and public commits.

## Contributing

Read [AGENTS.md](AGENTS.md) before changing a specialist. Preserve the native format, relevant references, unique source information, player agency, versioning and reproducible validation. Include focused evidence and tests for behavioral changes. Report the affected kit version, model/host, target platform version where known, reproduction steps and expected behavior. Do not post private source content or tokens in public issues.

## License and credits

Copyright (c) 2026 Myrakiel (Myrakielmp4). The copyright holder has expressly selected the [GNU General Public License, version 3](LICENSE) (SPDX: `GPL-3.0-only`) as the license for the original RP-AICE Suite material. You may use, study, modify and redistribute the suite, including commercially, in accordance with the GPL. When conveying covered modified versions, comply with the GPL's corresponding source, notice and licensing requirements. If redistributing an individual specialist, include the root license and applicable notices with it.

Merely using RP-AICE does not place your independently created characters, personas, worlds, lorebooks, or other output under the GPL. Output incorporating protected RP-AICE material remains subject to applicable license terms.

**License clarification (2026-12-06):** An MIT license notice was mistakenly introduced during the GitHub migration without the copyright holder's approval. It has been replaced by the GPL v3 selected by the copyright holder. The former notice does not reflect the intended licensing of RP-AICE.

Third-party platform names, trademarks, documentation excerpts, specifications, and independently licensed components remain subject to their respective rights and licenses; references do not imply affiliation or endorsement. The license does not grant rights to third-party or user-provided content. Respect applicable platform terms and the rights of original creators.
