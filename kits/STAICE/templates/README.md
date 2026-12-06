# Templates
`cards/*.json` and `world-info/*.json` are fictional placeholder native examples (not production characters). Replace placeholders, validate and deploy only selected resources. Do not deploy the examples together: standalone and embedded lore represent alternative sharing choices. Other directories are manual editor/design templates, not native import files. STscript snippets require the stated manual activation and native verification. No gameplay content is bundled.

`stscript/quick-reply-v2.json` is a native-format manual-only candidate template, not a deployed mechanic. Replace its set name and content; verify import in the target UI.

`memory/checkpoint-request.json.example` is an offline STAICE input example; copy to a private request JSON, replace placeholders and never import it into SillyTavern.

`regex/rule.json` is a disabled native-format standalone Regex example. Replace name, ID, match and replacement; review scope, enable only after native testing. Optional local preview uses Node.js; exports need no Node dependency beyond SillyTavern itself.

- `mechanics/`: host-only design workbench and abstract review contract; not a native import or game pack.
- `prompts/plan.json.example`: host-only context-budget workbench; replace identity placeholders and fill verified counts. Null values intentionally denote incomplete evidence. Never import into SillyTavern.

- `batch/request.json.example`: private host-only inventory of native JSON candidates. Replace IDs, declared links and placeholders. Do not import this registry into SillyTavern or deploy it with a character.

- `acceptance/report.json.example`: private host-only evidence record; fill actual target and applicable scope, retain proof separately. Never deploy with a character.

## Template selection and expected local result
| Template | Role | Expected check before replacing placeholders |
|---|---|---|
| `cards/card-v2.json`, `card-v3.json` | Native card candidates | `inspect` valid; semantic authoring still required |
| `cards/card-v2-embedded.json`, `card-v3-embedded.json` | Native card candidates with exclusive lore | `inspect` valid; use instead of duplicate standalone copy |
| `world-info/world.json` | Native standalone candidate | `inspect` valid; audit actual activation after authoring |
| `stscript/quick-reply-v2.json` | Native QR candidate | Manual-only, no automation ID |
| `regex/rule.json` | Native Regex candidate | Disabled, display-only by default |
| `mechanics/design.json.example` | Private workbench | Static design valid, not a game engine |
| `batch/request.json.example` | Private registry | Static inventory valid, not an import |
| `memory/checkpoint-request.json.example` | Private checkpoint request | Requires a supplied solo-chat JSONL |
| `prompts/plan.json.example` | Private budget plan | Valid structure, budget status `unknown` until filled |
| `acceptance/report.json.example` | Private unfilled evidence report | Deliberately invalid target identity; replace unknowns and record real evidence |
| `*/editor.md`, `extensions/contract.md`, `stscript/manual-variables.md`, `memory/checkpoint.md` | Manual guidance | Not importable |

Read `rules/WORKFLOWS.md` for practical sequencing. All these are templates, not deployable final content. Never rename a private workbench to a native resource or mark a placeholder example as native acceptance.

- `CONTENT_INTEGRATION_PILOT.md`: optional private evidence worksheet, not native JSON.
- `review/evidence.json.example`: optional private evidence record. Replace scope and revision, enumerate reviewed features and checks; intentionally unscored until evidence is supplied. Not native content.
