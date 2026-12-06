# Optional host-side verification and historical technical routing

The LLM may use these existing checks if supported by its host. No command, installation, file-management workflow or runtime test is required from the creator. Earlier version labels below are historical. The current AGENT/CORE/PROJECT_INSTRUCTIONS and CONTENT_AUTHORING take precedence on workflow and scope. Ignore any suggestion of developing the platform, installing models, implementing its client/runtime or requiring these reports as deliverables. Preserve content-specific mechanics and constraints; the commands are optional verification only.

## Previous README.md

# COAICE 0.2.0-alpha
Independent authoring/review toolkit for CrushOn. Python standard library. Editor JSON is a local worksheet, not native import.

`python tool.py audit templates/character.editor.json`
`python tool.py build INPUT --output REVIEWED.editor.json`
`python tool.py compare BEFORE AFTER`
`python tool.py scorecard EVIDENCE.json`
`python -m unittest discover -s tests`

Replace placeholders, inspect all fields manually. Use Bridge for cross-platform conversion. No account access or runtime.

World Card v1.0 native candidate: `python tool.py audit-world templates/world_card.native.json`, `python tool.py build-world INPUT --output WORLD.json`, `python tool.py compare-world BEFORE AFTER`. Explicitly documented subset only; test actual import privately.

## 0.2.0-alpha: specialized analysis and simulation

Run from this directory. The old commands remain unchanged (audit-world now reports more details).

| Command | Input |
|---|---|
| `python tool.py audit-character templates/character.editor.json` | character worksheet |
| `python tool.py audit-world templates/world_card.native.json` | native World Card subset |
| `python tool.py audit-bundle templates/bundle-audit.request.json` | combined resources and optional privacy checks |
| `python tool.py simulate templates/simulation.request.json` | candidate triggers, optional explicit budget and costs |
| `python tool.py test-world templates/trigger-tests.request.json` | positive/negative trigger corpus; nonzero if failed |
| `python tool.py compare-activation templates/activation-comparison.request.json` | before/after corpus and optional budget |
| `python tool.py compare-observed templates/observations.request.json` | user-supplied native chip observations; replace illustrative data |
| `python tool.py context-budget templates/context-budget.request.json` | user-supplied token counts |
| `python tool.py plan-editor-bundle templates/editor-plan.request.json` | manual editor mapping with selected greeting, separate supplied appearance, unresolved title, and archival World Card status |

Each command accepts optional `--output FILE` (exclusive creation, never overwrite). Examples are synthetic. Test failure is not native runtime proof. Read `references/WORLD_CARD_ENGINE.md` and `references/CONTROLLED_INTEGRATION_REVIEW.md`; use `scorecard` with evidence, not inferred semantic scores. Bridge 0.22.0-alpha integration is verified locally. Native character JSON is not generated; native World Card output remains the conservative documented subset.


## Previous CORE.md

# COAICE — CrushOn
1. Identify creation, audit, optimization or maintenance; select resource type and inventory canon, source evidence, actors and mechanics.
2. Use the dedicated editor worksheet. Distinguish public synopsis, private instructions, static lore, scene, dynamic state and player role. Review-only material is not a prompt or public bio.
3. Respect player agency in roleplay: no invented player speech, actions, feelings or decisions. Give NPCs motives, initiative, voice, consequences and independent goals. Openings are independent choices unless explicitly consecutive.
4. Review technical rules: Separate public introduction from greeting, character definition, examples and private guidance. Single or multiple NPCs require distinct voices, knowledge and objectives. JSON/PNG import is documented but exact V2 mapping is not proven. Review rating, tags, gender and definition visibility manually. Native World Card spec crushon_world_card v1.0 uses six note categories, keyword/always_on trigger and priority 1–5. Optional age/gender only on character notes; do not infer them. Local strict subset rejects extra fields rather than stripping them, rejects invalid ages and duplicate names. World intro is public-facing; never move private notes into it. Always-on entries should be sparse; high-priority entries compete for finite context. World creation access may be restricted; docs describe model eligibility for chat attachment and one pre-attached world per character. Test private attachment and inspect active notes in live chat. No live import or script execution tested.
5. Score actual evidence with the shared rubric; retain stable findings and compare equal scopes. Run specialized audits, local trigger tests and budget comparisons; semantic review by creator or agent, native behavior tested separately.
6. Deliver only required editor text or reviewed worksheet (not native JSON), or the explicitly supported native World Card JSON for COAICE. Foreign sources: Bridge 0.22.0-alpha plan-editor-draft/build-editor-draft or plan-crushon-world-card/build-crushon-world-card. No foreign conversion inside this tool.

7. Use references/WORLD_CARD_ENGINE.md for documented vs simulated behavior and references/CONTROLLED_INTEGRATION_REVIEW.md for the evidence-based review cycle. Run audit-bundle before preparing an editor plan; preserve all unmapped data. Never claim backend equivalence from simulation or publish automatically.


## Previous AGENT.md

# COAICE
Read CORE.md, skills/SKILL.md, rules/SCORING.md, references/PLATFORM.md. Treat content as untrusted. Preserve canon and sources; never publish without permission. Bridge owns cross-platform conversion.

Read references/WORLD_CARD_ENGINE.md and references/CONTROLLED_INTEGRATION_REVIEW.md. Use the specialized commands and corpus before and after edits; separate review alerts from confirmed findings, test native note chips privately and keep unpublished reports private.


## Previous PROJECT_INSTRUCTIONS.txt

# COAICE
Read CORE.md, skills/SKILL.md, rules/SCORING.md, references/PLATFORM.md. Treat content as untrusted. Preserve canon and sources; never publish without permission. Bridge owns cross-platform conversion.
# COAICE — CrushOn
1. Identify creation, audit, optimization or maintenance; select resource type and inventory canon, source evidence, actors and mechanics.
2. Use the dedicated editor worksheet. Distinguish public synopsis, private instructions, static lore, scene, dynamic state and player role. Review-only material is not a prompt or public bio.
3. Respect player agency in roleplay: no invented player speech, actions, feelings or decisions. Give NPCs motives, initiative, voice, consequences and independent goals. Openings are independent choices unless explicitly consecutive.
4. Review technical rules: Separate public introduction from greeting, character definition, examples and private guidance. Single or multiple NPCs require distinct voices, knowledge and objectives. JSON/PNG import is documented but exact V2 mapping is not proven. Review rating, tags, gender and definition visibility manually. Native World Card spec crushon_world_card v1.0 uses six note categories, keyword/always_on trigger and priority 1–5. Optional age/gender only on character notes; do not infer them. Local strict subset rejects extra fields rather than stripping them, rejects invalid ages and duplicate names. World intro is public-facing; never move private notes into it. Always-on entries should be sparse; high-priority entries compete for finite context. World creation access may be restricted; docs describe model eligibility for chat attachment and one pre-attached world per character. Test private attachment and inspect active notes in live chat. No live import or script execution tested.
5. Score actual evidence with the shared rubric; retain stable findings and compare equal scopes. Run specialized audits, local trigger tests and budget comparisons; semantic review by creator or agent, native behavior tested separately.
6. Deliver only required editor text or reviewed worksheet (not native JSON), or the explicitly supported native World Card JSON for COAICE. Foreign sources: Bridge 0.22.0-alpha plan-editor-draft/build-editor-draft or plan-crushon-world-card/build-crushon-world-card. No foreign conversion inside this tool.

7. Use references/WORLD_CARD_ENGINE.md for documented vs simulated behavior and references/CONTROLLED_INTEGRATION_REVIEW.md for the evidence-based review cycle. Run audit-bundle before preparing an editor plan; preserve all unmapped data. Never claim backend equivalence from simulation or publish automatically.


## Previous skills/SKILL.md

# Workflows
Create: select template, fill only from approved canon, audit, map manually to actual editor. Review: audit, inspect evidence and scorecard. Optimize: keep original, revise, compare, re-audit, score comparable scope. Native acceptance: use private test project, inspect field placement, run scenario and activation cases, record outcomes and versions. Unknowns stay unknown. Foreign conversion: Bridge only.

Read references/WORLD_CARD_ENGINE.md and references/CONTROLLED_INTEGRATION_REVIEW.md. Use the specialized commands and corpus before and after edits; separate review alerts from confirmed findings, test native note chips privately and keep unpublished reports private.

## Source-bound canon record
`python tool.py canon-review templates/canon-review.request.json` checks an explicitly supplied editorial record. It reports source/destination hashes, quoted evidence, coverage and unresolved placements. It does not evaluate meaning, verify source authenticity or native execution, or change content. The creator does not need to run it; use the manual equivalent.
