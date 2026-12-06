# Fragment and timeline model — ERAICE 0.2.0-alpha

Evidence consulted 2026-11-28: public Errata documentation at
https://github.com/tealios/errata/blob/master/docs/fragments-and-prose-chain.md
(indexed document with schema, native import/export examples and porting guide),
https://github.com/tealios/errata/blob/master/docs/timelines.md
(indexed description of isolated content copies), and
https://github.com/tealios/errata (project features).
The raw source for the clipboard implementation and full timeline page could not
be fetched. No host instance, account, model, or actual native import tested.

## Native candidate vs editorial representation

`build-bundle` constructs the documented `_errata: fragment-bundle`, version 1
JSON envelope, with explicit source UUID, timezone-aware timestamp and story name.
Use an actual source identifier or a UUID assigned to this authoring project;
do not impersonate an installed instance. Only the six fields shown in the
public text-only bundle example are supported for each fragment. Names and
short descriptions are bounded to 100 and 250 UTF-16 units respectively.
The 8 MiB / 4096 fragment bounds are LOCAL resource guards, not native limits.
No content truncation, automatic placement change, or unknown-field dropping.
The bundle does not represent placement, refs, internal IDs, attachments,
version histories, or the prose-chain structure in this verified subset.
Check those in the native editor; do not treat a bundle as a story backup.
`audit-bundle` reports duplicate names and missing capabilities. The input
schema is intentionally conservative: prose and markers may not be sticky.

`plan-card` is an import preflight, not a converter. It projects the documented
Tavern importer items, keeps original greetings in separate variant lists,
identifies fields to review by path, and preserves the source hash. It proposes
full description/personality, scenario, primary opening, system prompt and
book-entry contents; does not inject private creator notes or other advanced
metadata. The book heuristic proposes guideline for constant or before_char,
knowledge otherwise. The detailed table separately ties sticky to constant and
system placement to before_char; these descriptions are not fully consistent
when only one condition holds. The preflight uses the type heuristic and
requires review of sticky and placement. Keyword tags are NOT literal triggers.
Disabled entries are unselected, not discarded. No claim of equivalence for
secondary keys, priority, order, regex, probability, or extension semantics.
`reconcile-import` compares supplied observations of the default selection by
explicit source path. It does not retrieve the native result or certify it.
An intentionally changed selection will appear as a difference for review.

## Editorial timeline

`eraice.story/v1` is an ERAICE worksheet, NOT Errata's filesystem schema.
Its fragments retain stable IDs, versions, archived status, tags, references,
sticky and placement. Each chain slot selects exactly one variant; chapter
markers occupy standalone slots and do not consume prose context. References
must resolve; archived references are flagged. Detached prose is preserved.
`plan-branch` deep-copies the story, retains through a specified zero-based
slot index (-1 = empty chain), and applies only explicit variant selections.
All fragments remain in the new worksheet even when later slots are detached.
Source/candidate fingerprints support controlled review. It does not write to
Errata's timeline directories or recreate native librarian state or history.
`compare-stories` identifies added, removed, changed IDs, changes without a
version change and chain differences. Semantic conflicts still require review.

`context-budget` uses caller-measured nonnegative token costs and explicitly
retrieved non-prose IDs. Sticky non-archived fragments and explicit retrieval
are mandatory in this local projection; deduplicate IDs. Retain the newest
contiguous selected prose suffix, stopping at the first non-fitting passage.
Markers, archived content, unselected variants, and detached prose do not enter
this projection. References do not imply retrieval. Report overflow rather
than trimming mandatory content; include the reserve and fixed overhead in
used tokens. This is a conservative planning policy, not the native context
compactor, agent tool retrieval, hierarchical summary or prewriter.

## Review workflow

1. Preserve original card, notes, rights, warnings and exact opening variants.
2. Use Bridge for foreign cards, ERAICE for native candidates and preflight.
3. Build a text-only bundle from separately authored/approved fragment rows.
4. Review the intended prose chain, selected versions, sticky placement,
   references, publication visibility and player agency. Never append all
   greetings as sequential events.
5. Import manually on a disposable story and record actual fragments, chain,
   agent configuration, model and token usage. Reconcile observations.
6. Compare versions and independent timeline worksheets before replacing canon.
No executable script blocks, plugins or API writes are performed by ERAICE.


## Timeline and context review — V 0.23.0.2026.12.06

The existing `audit-story` reports body volumes by mutually exclusive fragment status and references from potentially active sources to archived or off-chain targets. `plan-branch` validates new names against a conservative 100 UTF-16 unit limit and reports detached chain IDs (including markers), switched variants, inherited review surfaces and continuity review needs. All fragments remain unchanged. Actual native forks copy branch data before optional chain truncation, so review inherited librarian analyses, logs, character chat and prompt/agent configuration as well as shared story metadata. No automatic cleanup or semantic inference. `compare-stories` reports changed fields, version regression, source order, story and timeline name changes and before/after reference risks; a lower version across divergent timelines is a review signal only. `context-budget` retains prior token arithmetic and contiguous suffix selection while identifying included/excluded body volumes and unretrieved reference status. complete_prompt_budget remains false; no native packing or semantic retrieval claim. See `skills/CONTEXT_OPTIMIZATION.md`.
