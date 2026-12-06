# Optional community library — pinned release reference (2026-12-06)

[Community Books repository](https://github.com/Myrakielmp4/RP-AICE-Community-Books/tree/85203a7c9a86d6fbc285a2db34e5be13d590637291dfebce1b7943b70ac2c384) · [English usage guide](https://github.com/Myrakielmp4/RP-AICE-Community-Books/blob/85203a7c9a86d6fbc285a2db34e5be13d590637291dfebce1b7943b70ac2c384/README.md)

This reference is separate from the RP-AICE specialist kits. It identifies the public native resources verified in the community reconstruction cycle, not personal content or a mandatory framework. The machine-readable [inventory](COMMUNITY_LIBRARY.json) pins exact paths, component versions, byte sizes and Git SHA-256 blob IDs. It is a dated snapshot, not an automatically updated dependency. Consult the current upstream README and compare the actual source before adopting another revision.

| Pack | Component versions | Native files |
| --- | --- | ---: |
| Combat | 0.2.0-alpha, 0.2.1-alpha, 0.2.2-alpha, 0.2.3-alpha | 7 |
| Companion Care | 0.4.5-alpha | 7 |
| Dating Sim | 0.2.0-alpha, 0.2.3-alpha | 7 |
| Gameplay Mechanics | 0.11.0-alpha | 7 |
| Living Roleplay | 0.3.3-alpha | 5 |
| Living Species | 0.4.3-alpha, 0.4.4-alpha | 7 |
| Living Worlds | 0.3.3-alpha, 0.3.5-alpha | 7 |
| Memory & Context | 0.2.5-alpha | 7 |
| Monster Tamer | 0.2.0-alpha, 0.2.3-alpha, 0.2.5-alpha | 7 |
| Physical Dynamics | 0.4.2-alpha | 7 |
| Power Atlas | 0.4.0-alpha | 7 |
| Roguelike | 0.2.0-alpha, 0.2.2-alpha | 7 |
| Scale Dynamics | 0.18.0-alpha, 0.18.11-alpha, 0.18.7-alpha | 7 |
| Universal Comfort | 0.3.1-alpha | 5 |
| Vorebook Encyclopedia | 0.8.6-alpha | 7 |

All 15 have five semantic projections (JanitorAI, Saucepan, vFlip, SillyTavern, AICharacterCards). Thirteen additionally contain platform-specific JS/Lua executables for JanitorAI, vFlip and Saucepan; Living Roleplay and Universal Comfort are semantic-only. A file count includes both lore and script components, not unique notices. Living Species does not restore the full historical species corpus, and Vorebook Encyclopedia is only the limited non-graphic boundary/reference edition. Do not label these exhaustive restorations.

## Use in a content task

Choose the target specialist and only the relevant book. Read the actual native source; never infer fields, activation, facts, capabilities or legal permissions from a filename or this inventory. Keep character identity, universe canon, contextual references and mutable event ownership separate. Import the native target projection, not a foreign script; Bridge owns conversions. Do not import several versions of the same pack or attach all books by default. Keep normal chat free-form. Optional calculators derive results from established inputs; they do not own an event unless the actual script contract says so. Preserve the user's source and independently licensed material.

For vFlip, the editor template describes entry-local state; actual hosted coexistence of independent stateful entries has not been confirmed. Combat, Dating Sim, Monster Tamer and Roguelike refuse foreign state in a local shared-root simulation, and leave the lorebook token budget unset. Do not infer native state sharing from that simulation. Verify the actual host, do not concatenate independent scripts, and treat declared budgets as settings rather than observed injection costs. VFAICE's existing design review and Script Lab provide optional diagnostics.

These are reviewed alpha-cycle native-shaped resources. Static, local and simulated evidence is distinct from live import, persistence, retrieval, model compliance and platform policy freshness. No hosted certification is claimed. The separate community repository has no assigned redistribution license in its current README; the suite's GPL does not automatically relicense it. Follow the actual rights and source terms.

The inventory is development documentation. Individual kits remain usable independently; a creator need not fetch the library or run validation code.

## Synchronized specialist snapshot (2026-12-06)

These independent versions were synchronized with the pinned community inventory. They are the dated tool-side compatibility and safety baseline, not a requirement to install every specialist.

| Specialist | Version | Focus of synchronization |
| --- | --- | --- |
| [VFAICE](../kits/VFAICE/README.md) | V 0.47.5.2026.12.06 | State scope and script composition checks |
| [JAICE](../kits/JAICE/README.md) | V 1.26.9.2026.12.06 | Context marker substitution safety |
| [SPAICE](../kits/SPAICE/README.md) | V 0.77.7.2026.12.06 | Playbook phase/message visibility and blocked-plan dependency diagnostics |
| [STAICE](../kits/STAICE/README.md) | V 0.42.6.2026.12.06 | Literal World Info preview compatibility |
| [ACCAICE](../kits/ACCAICE/README.md) | V 0.21.6.2026.12.06 | Hybrid World Info alias safety |
| [RP-AICE-Bridge](../kits/RP-AICE-Bridge/README.md) | V 0.57.0.2026.12.06 | Cross-format entry correspondence and conversion guards |

The community Git tree was rechecked against the complete 101-file inventory: all paths, blob IDs and sizes match, with no extra or missing native files. The 15 packs provide 75 platform-specific semantic projections and 39 executable units across the three script-capable platform routes (13 each; vFlip combines lore and script in the same files). These are not 114 separate files.

For the 15 SillyTavern/AICharacterCards pairs, all 1,003 exact content and ordered primary/secondary trigger tuples correspond uniquely, with no unmatched or ambiguous entries in this comparison. There are 32 reassigned local UIDs, 585 changed position values and 799 changed order values. These metadata differences overlap and must not be interpreted as text loss or automatically normalized. The count is from parsed source comparison, not native prompt inspection. All 224 hybrid entries in five AICharacterCards books have consistent observed identity, keyword and activation aliases. The 585 historical useRegex=false flags in SillyTavern exports are tolerated by STAICE's literal preview only, not automatically stripped from a conversion.

Bridge V 0.57.0.2026.12.06 passed its full local-regression suite in GitHub Actions (1,167 tests, zero skipped), and all 37 kit inventories were verified in [the same run](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47663468309). These are development tests, not hosted LLM or native-platform tests. See each kit's VALIDATION.md for the scope of its own evidence. The latest actual platform settings, policy/free entitlement, deployment, attachment, runtime equivalence and corpus reconstruction limitations still require independent review.

The follow-up five-specialist regression (run 47664810285) passed ACCAICE (588), JAICE (966), STAICE (989) and VFAICE (1,202) without skips; SPAICE ran 1,266 tests with two errors and zero skips. V 0.77.7.2026.12.06 addresses these two regressions while retaining the blocking phase contract. The [corrective regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47665948253) passed all 1,272 SPAICE tests, with zero skipped, and all 37 kit inventories passed integrity verification. Across the six synchronized specialists, 6,184 tests passed in the corresponding complete kit regressions, with no skipped tests. This is not a full regression of the other 31 kits or a native runtime certification.

## Static context-scope review — SillyTavern, 2026-12-06

All 15 pinned World Info files (1,003 enabled entries) contain 910,753 Unicode code points and 911,851 UTF-8 bytes of Content text, excluding titles, keys and other metadata. There are 4,837 distinct exact primary-key strings, 23 shared across packs, and no identical complete content strings. Five constant entries in Vorebook Encyclopedia total 4,495 characters; retain its applicable boundary rules whenever that resource is relevant. This audit does not authorize removal of protective guidance or importing all packs.

Separate JavaScript replay of the literal preview predicate on the actual source JSON used a one-message scan, case-insensitive, whole-word settings, entry-local overrides and no native budget or recursion. The same input was compared across deliberately selected scopes and all 15 packs. All source file byte sizes matched the pinned tree. Candidate volumes are original Unicode character counts, not measured injection, actual tokenizer counts or tested gameplay. No entries were undetermined under these local predicates; other actual host settings remain unknown.

| Synthetic message (exact input) | Selected packs | Selected candidates (entries / characters) | All packs (entries / characters) |
| --- | --- | ---: | ---: |
| No messages | Living Species | 0 / 0 | 5 / 4,495 |
| The naturalist studies the region's carrying capacity and food web. | Living Species + Living Worlds | 2 / 1,025 | 8 / 6,086 |
| The explorer checks the carrying capacity before packing supplies. | Roguelike | 1 / 566 | 7 / 5,750 |
| The guard explains the enemy formation and combat objective. | Combat | 3 / 4,292 | 10 / 9,837 |
| The guard explains the enemy formation and combat objective. | Combat + Roguelike | 5 / 5,342 | 10 / 9,837 |
| The ranger asks about animal welfare before creature recruitment. | Companion Care + Living Species + Monster Tamer | 5 / 4,445 | 10 / 8,940 |

These are counterfactual attachment-scope comparisons, not validated recommendations for every bot. Ecological and inventory carrying capacity legitimately share a phrase; generic combat and dungeon-specific tactical context can coexist when both are necessary. Select according to the actual scenario and applicability graph rather than indiscriminate key deletion. Actual native context measurements remain outstanding.

STAICE V 0.43.0.2026.12.06 extends the existing preview with optional per-book and aggregate candidate, undetermined, not-selected, disabled and constant-subset content volumes. It retains separate local identities and preserves original books. Full regression requested by the release commit; see its Actions results independently. No community resource changes or new mandatory dependencies.

The [STAICE V 0.43.0.2026.12.06 regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47667021929) passed 998 tests, zero skipped; all 37 inventories verified.

## Static context-scope review — AICharacterCards, 2026-12-06

All 15 pinned AICharacterCards World Info-shaped sources contain the same 1,003 entry texts (910,753 Unicode code points; 911,851 UTF-8 bytes) as the compared SillyTavern corpus. Source byte sizes agree with the pinned tree. The 224 hybrid entries are counted once each, not once per alias. Explicit native source flags designate 1,003 enabled entries: 998 nonconstant and five constant (4,495 characters), with zero disabled or missing flags. These are source declarations, not evidence of activation. There are 4,968 distinct primary-key-per-entry occurrences, 4,837 distinct exact primary-key strings, 23 cross-book shared strings and zero identical complete content strings; no populated secondary-key lists. This parsed-source comparison is separate from the Python implementation and not a native runtime test.

ACCAICE V 0.22.0.2026.12.06 adds optional selected-scope inventory via the existing CLI (lore-volume with repeated --also-book), using exact source preflight, per-book identity and digests, explicit flags and separate overlap/duplicate review. Never infer actual activation, count aliases twice, deduplicate different attachments, impose missing flag defaults, or convert character counts into measured tokens. Catalog links and downstream retrieval are distinct; the production devlog and November 2026 SillyTavern/Rin Chat guide describe different responsibilities. Select by actual applicability; retain protective rules whenever relevant. Full regression requested by release commit. No community files changed.

The [ACCAICE V 0.22.0.2026.12.06 regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47667842580) passed 598 tests, zero skipped; all 37 inventories verified.

## Static context-scope review — JanitorAI, 2026-12-06

All 15 pinned native JanitorAI standalone lorebooks use top-level arrays. Direct parsed-source inventory: 1,003 entries, 910,753 original Content code points, 911,851 UTF-8 content bytes, all explicitly enabled, 5 constant true (4,495 characters), 789 constant false, 209 constant absent (Combat, Dating Sim, Monster Tamer, Roguelike). Missing metadata must not be inferred from a different platform edition. All declared probability values 100 and minMessages 0; no contradictory observed key/enablement aliases, empty primary arrays or identical full content strings; 4,837 distinct exact primary-key strings and 23 shared across packs. Source byte sizes agree with the pinned tree. No matching, injection or budget parity inferred.

The 13 script files total 478,740 source bytes (maximum 122,899); dynamic assignments construct output from variables. File length and static literal sums are not emitted prompt size, even if source meets the project byte ceiling. Review owned blocks, repeated execution, order and foreign-text preservation separately, using the existing tools and actual observed prompt when available.

JAICE V 1.27.0.2026.12.06 repairs resource_overlap's erroneous rejection of native arrays. The existing janitor_review integration can now include them without conversion. Per-book/aggregate lore volumes distinguish explicit flags and unknown/unresolved content; script source/literal and unresolved-write metrics remain separate. Existing exact paragraph and key groups remain review candidates, not proof of coactivation, semantic overlap or a token-saving estimate. Six isolated local controls passed; full kit regression requested by release commit. No community files modified.

The [JAICE V 1.27.0.2026.12.06 regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47669189856) passed 974 tests, zero skipped; all 37 inventories verified.

## Static context-scope review — vFlip, 2026-12-06

All 15 pinned vFlip packages contain 1,003 legacy Write entries (910,753 Unicode code points; 911,851 UTF-8 bytes) and 13 Script entries. All 1,016 entries are explicitly enabled; five Write and all 13 Script entries declare constant activation. The Write constants total 4,495 characters; all Script content fields are empty and their separate code source totals 460,039 UTF-8 bytes. Empty Content does not mean zero injection; text and state are returned dynamically. No identical complete Write texts, populated secondary lists or explicit regex flags true; 4,837 distinct exact primary-key strings and 23 shared across packs. Source byte sizes agree with the pinned tree. This parsed-source inventory is separate from the Python implementation and not proof of native activation.

Eleven packages declare token_budget: eight 1,200, two 900 and one 1,000, total 12,400 declared. Combat, Dating Sim, Monster Tamer and Roguelike use explicit null, not absent or confirmed zero. Preserve them; do not fill defaults or treat the sum as an effective cap. Actual editor settings, matching, state isolation, return text, assembly and tokenizer measurements are required. No change to community files.

VFAICE V 0.48.0.2026.12.06 corrects the false missing-key warning for declared constant Write entries and the Write counter's inclusion of unexpected Script content. It aligns the review and collection classification with the existing structure route, isolates unknown kinds, preserves budgets individually and adds stored volume plus constant/literal candidate breakdown without double counting. All non-explicitly-disabled Scripts require independent output/state evidence; the legacy lexical probe stays unchanged. Eight focused isolated tests passed; the full kit regression is requested by the release commit. No new runtime or mandatory attachments.

The [VFAICE V 0.48.0.2026.12.06 regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47671202151) passed 1,210 tests, zero skipped; all 37 inventories verified.

## Static context-scope review — Saucepan, 2026-12-06

All 15 pinned Saucepan lorebooks contain 1,003 chapters, 1,008,167 original body code points and 1,009,487 UTF-8 body bytes. The local approximate splitting convention, replayed separately in JavaScript, yields 1,498 chunks and 1,074,378 proxy bytes including repeated titles and delimiters. These are not observed native chunks or tokens. No duplicate chapter IDs within a book or CR line endings in this corpus. All source file byte sizes matched the pinned tree.

Thirteen Playbooks declare 131 variables: 120 hidden from status and 11 explicitly visible, with no unspecified flag. Each has one phase_1 run_code action; total Luau source size 296,173 bytes, zero phase_2 rules or expression actions. All prompt/status templates are null and default lorebook attachment lists empty. These declarations establish neither actual output nor zero injection, model visibility, shared state or concurrent execution. Do not copy Janitor/ST deterministic key assumptions into semantic retrieval or aggregate native limits across independent Playbooks.

SPAICE V 0.78.0.2026.12.06 fixes common-state loss in lore-test and validates baseline state before independent case overrides. The existing approximate splitter treats CRLF/CR consistently. Lore inventory and preview disclose raw availability assumptions versus local gate state; original stored bytes and approximate available/unavailable proxy bytes remain distinct. The native Playbook audit inventories observed per-phase code and expression sources, status flags, defaults and template metadata only for structurally reviewable inputs. Unknown rule forms, actual injected tokens and live state remain unresolved. Ten isolated focused tests passed; the full regression is requested by release commit. No community files modified or new runtime introduced.

The [SPAICE V 0.78.0.2026.12.06 regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47672278299) passed 1,282 tests, zero skipped; all 37 inventories verified.

## Static context-scope review — RP-AICE Bridge, 2026-12-06

The direct native-array source route closes a concrete Janitor format gap. All 15 pinned JanitorAI arrays (1,003 entries) met the new observed source predicates in a separate JavaScript inspection; zero rejected fields, 209 absent comment/constant flags, five explicit constants, one unsafe-key entry and no disabled/dynamic/empty-body exclusions. All source file byte sizes matched the pinned tree. The 910,753 original body characters must be preserved; the existing semantic-cue convention would add 118,016 characters across a hypothetical complete direct Saucepan draft. This is not a reduction target, generated native prompt, or token estimate.

In the existing Combat, Living Worlds and Dating Sim native projections, 168/168 source texts had unique exact vFlip Write matches and 168/168 unique Saucepan matches (100 exact bodies, 68 exact semantic-cue-prefix plus original bodies). The result is a parsed-source comparison, not runtime equivalence or a full Python conversion on the real corpus. The 209 missing flags and labels must not be reconstructed from another edition as facts.

Bridge V 0.58.0.2026.12.06 recognizes the native array for inspection and existing direct vFlip/Saucepan static drafts, keeps original JSON Pointer paths and hashes, adds explicit activation/control review and retains source-bound build gates. vFlip remains disabled and Saucepan private pending review; scripts, actual gates/activation, dynamic state and attachment semantics remain separate. Strict Tavern and shared-stack formats are unchanged; same-format Janitor maintenance belongs to JAICE. Six isolated focused controls passed; full kit regression requested by release commit. No community files modified.

The [Bridge V 0.58.0.2026.12.06 regression](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47673383979) passed 1,179 tests, zero skipped; all 37 inventories verified.

## Context-scope review cycle — final local regression evidence (2026-12-06)

This table supersedes the earlier dated compatibility snapshot for the six updated specialists. These results belong to the separate, successful release-commit regression runs listed below, not one simultaneous all-kit run.

| Specialist | Version | Passed tests | Skipped | Release regression |
| --- | --- | ---: | ---: | --- |
| STAICE | V 0.43.0.2026.12.06 | 998 | 0 | [Actions 47667021929](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47667021929) |
| ACCAICE | V 0.22.0.2026.12.06 | 598 | 0 | [Actions 47667842580](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47667842580) |
| JAICE | V 1.27.0.2026.12.06 | 974 | 0 | [Actions 47669189856](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47669189856) |
| VFAICE | V 0.48.0.2026.12.06 | 1210 | 0 | [Actions 47671202151](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47671202151) |
| SPAICE | V 0.78.0.2026.12.06 | 1282 | 0 | [Actions 47672278299](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47672278299) |
| RP-AICE-Bridge | V 0.58.0.2026.12.06 | 1179 | 0 | [Actions 47673383979](https://github.com/Myrakielmp4/RP-AICE/actions/runs/47673383979) |
| **Total** | | **6241** | **0** | |

The final Bridge release passed repository integrity for all 37 kits. The other 31 kits were not functionally regression-tested in this context-scope cycle. The six updated kits retain separate native routes and existing conversion, conservation and release gates. The public community revision remains pinned at 85203a7c9a86d6fbc285a2db34e5be13d590637291dfebce1b7943b70ac2c384; no new native community export was published by this tool-side cycle.

This closes the local contextual audit and correction cycle, not hosted validation. Actual native retrieval, attachment, runtime/state persistence, effective prompt/token measurements, real model behavior and current policy/free readiness remain independent evidence requirements. Neither the 6,241 test results nor the static source measurements certify those properties. No mandatory runtime, installation, or additional creator attachment was introduced.
