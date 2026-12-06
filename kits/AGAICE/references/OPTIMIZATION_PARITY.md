# JAICE reference comparison (2026-11-28)

Reviewed JAICE 1.4.0 vs AGAICE 0.6.0-alpha. JAICE has dedicated bot authoring, narrative contradiction/agency analysis, scene consequences, dialogue-only editing, context coupling, canon/memory, public presentation, and quality/release methods. The old AGAICE CONTENT_AUTHORING provided a short common cycle and basic native memory/event checks; it was not equivalent in editorial depth. This release adds normative conversation-first counterparts:

| JAICE method | AGAICE route |
|---|---|
| bot authoring/audit and narrative review | CHARACTER_OPTIMIZATION, BEHAVIORAL_REVIEW, native field templates |
| canon and memory | existing CANON_CONTINUITY + MEMORY_OPTIMIZATION |
| scene consequences and trace audit | BEHAVIORAL_REVIEW explicit evidence and lifecycle |
| dialogue naturalness | CHARACTER_OPTIMIZATION scoped dialogue revision and sample diversity |
| context coupling and lorebook review | MEMORY_OPTIMIZATION, existing memory/event/prompt helpers |
| public presentation and release | CHARACTER_OPTIMIZATION field allocation, freshness and scorecard |
| native card format | CHARACTER_FORMATS, observed export profiles |
| integration review | existing CONTROLLED_INTEGRATION_REVIEW + case selection |
| script runtime, JS, HTML publishing and game save specifics | not inherited; no evidence of equivalents in Agnai |

Do not claim complete parity: actual Agnai format coverage of non-text personas, native book/scenario/preset exports, prompt engine grammar, provider-specific runtime, publication policies and real conversations remains incomplete. More files or tests do not establish parity. Apply editorial protocols directly; do not force the creator to run a CLI or fill a form. Conversion remains Bridge's responsibility.

`WORKED_OPTIMIZATION.md` demonstrates field-level correction, evidence, retained canon and partial scoring on an original synthetic character. It does not certify parity or live behavior.

## Content-profile pass 0.8.0-alpha
Added specialized production and scoring profiles, public/visual templates and filled synthetic examples. Same rubric, native contracts and Bridge ownership. This addresses template/criterion gaps, not full parity or native verification.
