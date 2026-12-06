# CrushOn

Separate public introduction from greeting, character definition, examples and private guidance. Single or multiple NPCs require distinct voices, knowledge and objectives. JSON/PNG import is documented but exact V2 mapping is not proven. Review rating, tags, gender and definition visibility manually. Native World Card spec crushon_world_card v1.0 uses six note categories, keyword/always_on trigger and priority 1–5. Optional age/gender only on character notes; do not infer them. Local strict subset rejects extra fields rather than stripping them, rejects invalid ages and duplicate names. World intro is public-facing; never move private notes into it. Always-on entries should be sparse; high-priority entries compete for finite context. World creation access may be restricted; docs describe model eligibility for chat attachment and one pre-attached world per character. Test private attachment and inspect active notes in live chat. No live import or script execution tested.

Public references, checked 2026-11-27:
https://aiwiki.crushon.ai/wiki/Crushon_Character_Creation
https://aiwiki.crushon.ai/wiki/Import_Characters
https://aiwiki.crushon.ai/wiki/World_Card_Guides
https://aiwiki.crushon.ai/wiki/Basic_Multi-character_guide

Documentation evidence only. No live import/runtime test. Worksheet field names and required fields are local design conventions, not native limits.

Read references/WORLD_CARD_ENGINE.md and references/CONTROLLED_INTEGRATION_REVIEW.md. Use the specialized commands and corpus before and after edits; separate review alerts from confirmed findings, test native note chips privately and keep unpublished reports private.

## Free-only restriction — 2026-11-28 (supersedes older generic attachment suggestions)
World Card runtime attachment is documented as Ultra-only in the official FAQ; free access is not established. Under FREE_ONLY_RELEASE, do not recommend attaching or generating a World Card as a required free deliverable. Existing card review and local simulation remain available without asserting free deployment. Produce standalone character fields retaining essential rules; report functional losses and preserve the source. Never treat a pre-attached card as an entitlement bypass. Recheck current official evidence at use. See references/PLATFORM_GUIDELINES.md.

## Character editor evidence — consulted 2026-12-01
The official Basic Single character guide identifies Personality, Appearance and Scenario as distinct persistent-context fields. It describes Introduction as public presentation, not behavior instructions. Use Appearance for explicitly separated source text; preserve legacy combined descriptions as a whole rather than inventing a split. The worksheet title is not proof of a separate native title field; when distinct from Name, preserve it for manual placement.
- https://aiwiki.crushon.ai/wiki/Basic_Single_character_guide (documentation retrieved; no live editor test).
- https://aiwiki.crushon.ai/wiki/World_Card_Guides (documentation retrieved; overview names Ultra/select Pro, FAQ Q7 specifies Ultra; no free activation established).
This targeted review does not certify full current policy, paid/free eligibility or actual import.


## 2026-12-06 — World Card and standalone context refresh

Rechecked official [World Card Guides](https://aiwiki.crushon.ai/wiki/World_Card_Guides) and [Basic Single character guide](https://aiwiki.crushon.ai/wiki/Basic_Single_character_guide) via indexed documentation. The former describes keyword/always-on notes, whole-note selection by priority, model-dependent budget, note-chip visibility, restricted creation access and inconsistent Ultra/select-Pro versus Ultra-only attachment statements. No free activation established. The latter distinguishes persistent Personality, Appearance and Scenario and recommends concise stable scenario information. Do not infer native field limits or actual prompt inclusion. The existing editor plan now accepts optional explicit standalone note placement into Personality/Scenario while retaining the source and reporting unplaced notes and lost conditional behavior. This is a manual preparation route only, not a native importer or verified free runtime.
