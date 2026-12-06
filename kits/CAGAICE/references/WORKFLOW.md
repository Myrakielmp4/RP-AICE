# Controlled review and integration

## Create / optimize
Record the resource revision, stable content IDs, chosen language, canon and required behavior. Identify non-negotiable player agency, character knowledge boundaries and narrative controls. Inventory every opening and linked resource; use source text unchanged unless an actual issue requires a revision. First-message variants are alternatives, not sequential events. Give each character independent goals, action triggers, bounded knowledge and a recognizable voice; avoid bloating context by repeating the same fact in every field.

Use the native builder for authored fields. For separate lore use one entry per coherent subject, sufficiently discriminating keys and minimal constant facts; preserve details that are actually necessary. Avoid copying secrets to a public note or globally active book. The resource-set template holds development references and selected books/characters/personas, not account IDs. `greeting: 0` selects the main opening; subsequent values select alternate greetings in array order. Memory labels identify intended associations, not actual chat memory content.

## Review and validation matrix
| Check | Evidence | Failure / action |
|---|---|---|
| Schema and fields | native candidate builder/audit | Fix malformed or unsupported content; preserve original |
| Resource references | audit-bundle | Missing references or greeting indices block delivery |
| Canon, voice, scene, autonomy | semantic review with exact source evidence | Correct root cause; heuristics alone are not defects |
| Keyword overlap and duplicate content | audit-bundle + manual judgment | Remove only genuinely redundant injections |
| Constant and maximum local lore text | inventory | Verify real model tokenizer and prompt budget separately |
| Scope and memories | launcher worksheet | Keep independent continuities separate unless sharing intended |
| Trigger positives | simulate with expected entry IDs | Verify target facts become available in relevant turns |
| Trigger negatives and history boundary | simulate with unrelated or older messages | Check unwanted collisions and stale triggers |
| Native import and readback | creator/app preview and export | Confirm fields, scopes, greeting and media; retain evidence |
| Native runtime | new chats under chosen provider/model | Verify trigger behavior, persona, agency, continuity; do not reuse old chat as sole evidence |

Use a scenario with both a normal and a constant entry, one message that matches, one that should not, and a message that falls outside the chosen synthetic window. Test each launcher separately. The simulator is not the native prompt engine. It deduplicates standalone book references by ID, matches text without case sensitivity and treats constants as always included. It neither evaluates prompts nor guesses a native scan window. Exact native priority and memory budgets are unknown.

## Score and release
Use the shared `rules/SCORING.md` and `scorecard` command. Record stable issue ID, dimension, evidence, impact, resolution, status and coverage. Do not call a review candidate a confirmed defect until checked. Before/after comparison requires equivalent coverage; store the previous scorecard and evidence. Deliver a card and/or book as standalone native candidates plus a separate manual launcher worksheet if needed. Keep development cases and audits optional, not dependencies. No release-ready claim if a verified blocker remains. Never automate native publication, App Tools, MCP or private-data access.
