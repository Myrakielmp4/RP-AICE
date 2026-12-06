# JAICE — Hybrid audit protocol (provider neutral, v1 + integrity extension 0.33)

This is a **handoff protocol**, not a claim that GPT, Claude, Gemini or a local model
has been contacted. JAICE deterministic rules run locally and remain a reference.

## Level A — local deterministic baseline

Run `python jaice.py --workspace WORKSPACE inspect bot.json` or
`python jaice.py --workspace WORKSPACE hybrid-audit bot.json`.
The latter emits the audit packet, source, reference findings, and semantic instructions.
Each finding has JAICE legacy `rule`, `severity` (`blocking`, `important`, `warning`,
`info`), `line`, `col`, `confidence` (legacy method label) and `message`.
Structured narrative diagnostics also expose `category`, `source_field`,
`source_line`, `evidence`, `detection_method`, `confidence_score`, `suggested_fix`.
Severity labels are JAICE internal classifications, not official platform verdicts.

## Level B — optional external semantic review

Provide the packet unchanged to a selected LLM. Require these fields and copy the source SHA-256 from the packet unchanged:

```json
{"source_sha256":"<64-character SHA-256 from hybrid-audit>","findings":[{"code":"EXAMPLE_CODE","severity":"warning","category":"narrative_quality","source_field":"scenario","source_line":1,"evidence":"Exact phrase copied from the source line","explanation":"What is observed, interpreted or hypothesized and why","detection_method":"hypothesis","confidence":0.61,"suggested_fix":"Optional context-sensitive revision"}]}
```

- Each evidence excerpt must be verbatim, source line correctly numbered **within the indicated source field**. For a Markdown/text source use `source_field: "text"`; for a JSON bot use e.g. `personality` or `first_messages[0]`.
- Explain conflicting statements *and their surrounding conditions*. Distinguish
  true impossibility, likely tension, stylistic intention, and unknown context.
- The absence of obstacles, weakness, dialogue variety, or emotional growth is
  **not** mechanically provable to be a defect. Ask how it affects playability.
- Repetition can be intentional for voice or dramatic form.
- Never report an observed runtime loop unless a conversation actually ran.
- Do not infer hidden canon, diagnose people, invent JanitorAI limits or claim
  content moderation approval.
- Keep semantic/hypothesis confidence under 1.0.
- Do not delete or overwrite deterministic findings. Evidence-led disagreement
  belongs in a distinct reviewer note.

Run `python jaice.py --workspace WORKSPACE call semantic_validate '{"path":"bot.json","report_path":"report.json"}'`
for an exact-evidence, line, method and confidence check. This **does not** verify
semantic truth, independently test the model, or compare provider output quality.

JAICE currently provides no network integration and no claim of real parity among
GPT, Claude, Gemini and local models. Model-specific token estimates must use the
actual model tokenizer. Authoring folder format and 400000 bytes/script are
JAICE project constraints, not official JanitorAI requirements.

## Source binding and independent model comparison (0.33)

`hybrid-audit` now exports `source_sha256`, the SHA-256 digest of the **exact UTF-8
source string**, not of a reserialized or normalized JSON object. Supply it to
reviewers and ask them to echo it unchanged. A changed source invalidates the
report if this key is present. Older reports without it remain readable by
`semantic-validate` but show `source_bound: false` and cannot count in a consensus.

With `bot.json`, `claude.json`, and `gpt.json` inside a workspace:

```bash
python jaice.py --workspace WORKSPACE hybrid-audit bot.json
python jaice.py --workspace WORKSPACE call semantic_validate '{"path":"bot.json","report_path":"claude.json"}'
python jaice.py --workspace WORKSPACE call semantic_compare '{"path":"bot.json","reports":{"Claude":"claude.json","GPT":"gpt.json"}}'
```

`semantic-compare` validates all reports against the same current source, discards
invalid/unbound evidence, and counts at most one vote per named provider for an
identical code, source field, line and verbatim excerpt. A finding supported by
two or more distinct names is a **textual agreement**, NOT verified semantic
truth; the provider labels are supplied by the caller, not authenticated.

`single_provider_findings` records non-consensus critiques. `disputes` records
multiple codes applied to the same passage and `severity_disagreements` identifies
inconsistent severity labels. They require independent expert examination; JAICE
does not average scores, invent missing context or overwrite deterministic findings.

The command never invokes the models, so a genuinely independent multi-model
assessment must first be obtained externally and its model identity documented.
Neither model correctness nor source-intent interpretation is established solely
by a valid textual citation.


## Extension v0.34 : observation distincte de l'interprétation

Les résultats issus de `trace-audit`/`trace-compare` concernent uniquement des
transcripts déclarés, non l'analyse sémantique d'une fiche ou un benchmark officiel.
Ils ne sont jamais substitués aux résultats déterministes de `hybrid-audit`.
Voir `ROLEPLAY_TRACE_AUDIT_PROTOCOL.md`.
