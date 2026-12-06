# Import diagnostics — generic observations


High Context: Core over 6,000 tokens triggers advisory; example 7,303. Low Context: example Core + longest scenario 5 tokens; actual minimum unknown. Short description diagnostic checks FULL description (example 3 words); actual minimum unknown. Local diagnostic flags only at or below these observed low examples, not inferred cutoffs. Counts default to rough ceil(characters/4), not Saucepan tokenizer. Supply actual displayed counts with --core-tokens and --longest-scenario-tokens. Longest scenario means max, not sum; count Core separately, not all fields. Full-description word count is local regex approximation. Never equate advisory with import rejection. Check all warnings in editor.

## Creator import feedback — 2026-11-25
- SPAICE Test Lorebook: creator reports “Valide”. Native schema validation reported, not retrieval or runtime.
- SPAICE Test Companion: missing `temperature_offset_percentage` rejected; `0` is present in both supplied native backups. Fix adds required finite number, neutral default 0 for new candidates. Exact supported offset range remains unknown.
- SPAICE Test Playbook: creator reports `JSON.parse: unexpected non-whitespace character after JSON data at line 6 column 25`. Original exact file parses under Python and Node 22.16 JSON.parse. Root cause not reproduced; compact ASCII JSON identical as parsed object and reduced test candidate supplied separately. Do not infer importer schema acceptance or blame user.
