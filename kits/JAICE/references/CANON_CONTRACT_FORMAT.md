# Source-bound canon contract
Optional input for `canon_matrix`. Use actual source documents and exact evidence. Example (fictional, format only):
```json
{"schema":"jaice-canon/v1","facts":[{"id":"identity.profession","source":"Lore/character.md","evidence":"The character works as a court scribe.","expected":"court scribe","required_in":["personality"],"forbidden":["reigning monarch"]}]}
```
`required_in` accepts name, chat_name, personality, scenario, first_messages, example_dialogs, bio_html. Source and quoted evidence must exist; `expected` must be present within evidence. Forbidden phrases are checked in fields and some immediate literal Scenario/Personality writes. A conflict is a review candidate; NOT_MENTIONED may be a paraphrase. No automatic rewrite. Host may call `canon_matrix` with bot, contract, scripts; `opening_matrix` with bot; `memory_trace` with paths, messages, scenario, persist, budget_bytes; `janitor_review` with path, scripts, canon_contract, simulate. These are optional local evidence checks; byte budgets are simulation choices, not native token limits.
