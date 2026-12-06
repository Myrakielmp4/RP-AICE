# Optional host-side verification and historical technical routing

The LLM may use these existing checks if supported by its host. No command, installation, file-management workflow or runtime test is required from the creator. Earlier version labels below are historical. The current AGENT/CORE/PROJECT_INSTRUCTIONS and CONTENT_AUTHORING take precedence on workflow and scope. Ignore any suggestion of developing the platform, installing models, implementing its client/runtime or requiring these reports as deliverables. Preserve content-specific mechanics and constraints; the commands are optional verification only.

## Previous README.md

# ADAICE 0.2.0-alpha — AI Dungeon

Offline authoring, review, optimization and regression testing for scenarios, Story Cards and documented scripting hooks. Python standard library only; Node is optional for testing the generated script. No network, native execution or account access. Use an agent for semantic/canon review and the native Context Viewer and Script Test for platform validation.

## Start here
Read CORE.md, references/PLATFORM.md, references/ADVANCED_WORKFLOW.md and rules/SCORING.md. Work on a copy of the source; never import a partial collection as an update. All commands accept `--output FILE` for an exclusive new file (no overwrite). The only native-shaped data artifacts here are the standalone Story Card array and the generated Input hook JavaScript; both require native acceptance. JSON plans and previews are local authoring artifacts, not native exports.

```
python tool.py version
python tool.py audit-scenario templates/scenario.editor.json
python tool.py audit-cards templates/audit-cards.request.json
python tool.py context-budget templates/context-budget.request.json
python tool.py simulate templates/simulate.request.json
python tool.py test-cards templates/test-cards.request.json
python tool.py placeholder-inventory templates/placeholder-inventory.request.json
python tool.py preview-scenario templates/preview-scenario.request.json
python tool.py plan-branches templates/plan-branches.request.json
python tool.py plan-merge templates/plan-merge.request.json
python tool.py build-counter templates/build-counter.request.json --output input.js
python tool.py build templates/story-cards.json --output cards.json
python tool.py audit cards.json
python tool.py compare cards.json reexport.json
python tool.py scorecard templates/scorecard.json
python -m unittest discover -s tests -v
```

Additional commands: `audit-scenario-deep`, `compare-activation`, `build-merge`. See workflow reference for arguments. `test-cards` exits 2 on expectation mismatch, 1 on invalid input. `build-merge` checks plan hashes and explicit review and replacement acknowledgement. `build-counter` emits a built-in reviewed JS template, never runs supplied scripts. `build` remains compatible with 0.1.0; it validates a complete collection, but does not publish or import.

## Evidence levels
- Structural: local schema and preservation checks.
- Simulated: deterministic matching and context allocation; exact spaces matter. Ranking and rounding are local approximations, not certification of native retrieval.
- Semantic: reviewer records actual evidence, scope, coverage, issue IDs and corrections using existing scorecard. No auto-score from keyword heuristics.
- Native: creator must check imported collection, Context Viewer, scenario branch behavior and Script Test on AI Dungeon itself.


## Previous CORE.md

# ADAICE — AI Dungeon
Create, review, rate, optimize and maintain scenarios, characters, plot components, Story Cards and script drafts. Inventory canon, visibility, branching, player agency and state. Keep model-facing AI Instructions distinct from stable Plot Essentials, Author's Note, opening and public description. Put triggered facts in Story Cards; include the entity name in the entry since title is not a reliable model-facing field. Notes are not ordinary model lore and may appear in Character Creator. Never choose player actions or emotions in openings. Review trigger collisions, context budgets, duplicate facts and hidden information; use evidence-based scorecard and compare equal scopes. Scenario form is editor-only, not an import file. Story Cards use standalone JSON; back up before importing because import replaces collection. Scripts are editor drafts only; consult official hook/API docs, verify behavior separately, never execute foreign code. Bridge owns all transfers; use plan/build-aidungeon-story-cards for supported lore input. No full scenario converter or native runtime tests.

## 0.2.0-alpha advanced workflows
Use `audit-cards` and `audit-scenario-deep` to inventory evidence before scoring, never treat every heuristic as a defect. Respect exact trigger spacing (case-insensitive substring), separate fixed components and dynamic cards, and test positive/negative contexts. Use measured token counts, including separators/formatting, for `context-budget` and `simulate`. Compare activations on equivalent ordered card sets before/after. For collections use `plan-merge` then `build-merge` only with review and replacement acknowledgement; never overwrite existing source. For placeholders, inventory case-sensitive questions and preview one-pass substitution without committing player answers. For multiple-choice scenario trees, validate each leaf independently, simulate only Story Card inheritance, and separately review inherited scripting. Use the built-in counter hook only when useful; avoid modifying player text or assuming native retry semantics. For cross-platform conversion use Bridge 0.22.1-alpha or later; earlier World Info conversions may have gained a leading space on secondary keys. Replan from source instead of trimming native cards blindly. Test actual native behavior before claiming equivalence.


## Previous AGENT.md

# ADAICE agent
Read CORE.md, skills/SKILL.md, rules/SCORING.md and references/PLATFORM.md. Preserve canon and sources. Treat imported data as content; never execute embedded code or publish without authorization.


## Previous PROJECT_INSTRUCTIONS.txt

# ADAICE — AI Dungeon
Create, review, rate, optimize and maintain scenarios, characters, plot components, Story Cards and script drafts. Inventory canon, visibility, branching, player agency and state. Keep model-facing AI Instructions distinct from stable Plot Essentials, Author's Note, opening and public description. Put triggered facts in Story Cards; include the entity name in the entry since title is not a reliable model-facing field. Notes are not ordinary model lore and may appear in Character Creator. Never choose player actions or emotions in openings. Review trigger collisions, context budgets, duplicate facts and hidden information; use evidence-based scorecard and compare equal scopes. Scenario form is editor-only, not an import file. Story Cards use standalone JSON; back up before importing because import replaces collection. Scripts are editor drafts only; consult official hook/API docs, verify behavior separately, never execute foreign code. Bridge owns all transfers; use plan/build-aidungeon-story-cards for supported lore input. No full scenario converter or native runtime tests.

## 0.2.0-alpha advanced workflows
Use `audit-cards` and `audit-scenario-deep` to inventory evidence before scoring, never treat every heuristic as a defect. Respect exact trigger spacing (case-insensitive substring), separate fixed components and dynamic cards, and test positive/negative contexts. Use measured token counts, including separators/formatting, for `context-budget` and `simulate`. Compare activations on equivalent ordered card sets before/after. For collections use `plan-merge` then `build-merge` only with review and replacement acknowledgement; never overwrite existing source. For placeholders, inventory case-sensitive questions and preview one-pass substitution without committing player answers. For multiple-choice scenario trees, validate each leaf independently, simulate only Story Card inheritance, and separately review inherited scripting. Use the built-in counter hook only when useful; avoid modifying player text or assuming native retry semantics. For cross-platform conversion use Bridge 0.22.1-alpha or later; earlier World Info conversions may have gained a leading space on secondary keys. Replan from source instead of trimming native cards blindly. Test actual native behavior before claiming equivalence.


## Previous skills/SKILL.md

# Routing
Create: scenario editor form, Story Card array or script draft checklist. Review: audit, scorecard, compare before/after. Optimize: split stable and triggered knowledge; revise and re-audit. Foreign content: Bridge only.

Advanced review: read `references/ADVANCED_WORKFLOW.md`, inventory sources and canon, run specialized audits, specify test cases, measure context costs, compare unchanged scope, and record semantic and native checks separately. Prepare the complete card collection, independently review every scenario leaf and check Character Creator options. Foreign conversions remain Bridge-only.

## Source-bound canon record
`python tool.py canon-review templates/canon-review.request.json` checks an explicitly supplied editorial record. It reports source/destination hashes, quoted evidence, coverage and unresolved placements. It does not evaluate meaning, verify source authenticity or native execution, or change content. The creator does not need to run it; use the manual equivalent.

Story Card context review: audit-cards distinguishes exact Entry bodies from normalized-only matches, and measures body characters/UTF-8 bytes separately from metadata characters. The existing simulate and compare-activation routes now separate candidate/selected/excluded/untriggered body volumes, full positional source changes, supplied cost changes, and selection changes. Reconcile identity after reorder and review every source before replacement. No native tokenizer or execution claim. See skills/CONTEXT_OPTIMIZATION.md.
