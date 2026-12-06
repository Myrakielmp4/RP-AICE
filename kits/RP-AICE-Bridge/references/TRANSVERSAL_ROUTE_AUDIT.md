# Transversal route audit — 0.32.0-alpha

2026-11-28. Inventory of implemented bounded routes, not an all-pairs conversion claim. The 17 portable and 15 manual routes (animegf overlaps) were exercised with the same synthetic source, independently reviewed test fixture, and exact original preservation. Native behavior, real editorial acceptance, source/destination policy and free plan remain unverified. The four core destinations and AI Dungeon have separate existing test suites run in the full regression batch. No native export sidecars.

| Platform | Specialist | Local route | Limits / next step |
|---|---|---|---|
| agnai | AGAICE | portable V2 | Dedicated character and memory routes separately |
| aicharactercards | ACCAICE | manual editor worksheet | Submission worksheet, not upload-ready PNG |
| airevival | AIRAICE | portable V2 | Ten alternate greetings max; compiled prompt/free model still unknown |
| animegf | ANAICE | portable V2; manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| caveduck | CVAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| character_agent | CAGAICE | portable V2 | Dedicated V3/book route separately |
| character_tavern | CTAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| charactervault | CVLAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| charsnap | CSAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| chartale | CTLAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| chatterui | CUIAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| chub | CHAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| clankworld | CLAICE | manual editor worksheet | Manual only |
| crushon | COAICE | manual editor worksheet | Standalone OC; World Card maintenance only |
| dreamgen | DGAICE | manual editor worksheet | Scenario worksheet, not native import |
| errata | ERAICE | portable V2 | Portable source, fragment allocation review |
| fictionlab | FLAICE | manual editor worksheet | Scenario worksheet, not native import |
| hammerai | HAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| harpy | HARPAICE | manual editor worksheet | Manual only |
| moescape | MOAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| muahai | MUAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| rinchat | RICAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| risuai | RISAICE | portable V2 | Dedicated literal lore route separately |
| scyllachat | SCYAICE | portable V2 | Dedicated card/lore route separately |
| spicychat | SCAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| talemate | TMAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| tavernai | TVAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| tavernstudio | TSAICE | portable V2 | Verify destination field placement, policy, entitlement and context |
| tipsy | TIAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| wyvern | WYAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| xchar | XAICE | manual editor worksheet | Verify destination field placement, policy, entitlement and context |
| janitor | JAICE | reverse-companion / build-janitor; bounded lore partition | Review universe, tags, native card and script limits |
| saucepan | SPAICE | convert / build-saucepan; mechanics planning | Native review and linked resources required |
| vflip | VFAICE | plan/build-vflip-character and lorebook | Native review; preserve unverified fields and controls |
| sillytavern | STAICE | plan/build-st-character and lore profiles | Edition, model, provider and activation review |
| aidungeon | ADAICE | plan/build-aidungeon-story-cards | Story Card route only; scenario and character authoring in ADAICE |

## Free-only release gate
`ready` means the local route-specific checks passed, not FREE_READY. Shared static plan/build envelopes and portable plans now carry `free_release_status`: PROVISIONAL when technical checks pass, BLOCKED when static build rejects. This is intentionally conservative and does not evaluate entitlement. Other legacy routes still require manual gate and may not expose this field. Do not copy report metadata into the native payload. Apply `rules/FREE_ONLY_RELEASE.md` and `references/GUIDELINE_FRESHNESS.md` for source and destination and actual linked resources. Use destination specialist for substantive revision; do not infer free capacity or policy from static shape.

## CrushOn evidence
2026-11-28 retrieved indexed official guide: https://aiwiki.crushon.ai/wiki/World_Card_Guides — overview mentions Ultra and select Pro, attachment FAQ specifies Ultra only. Indexed https://aiwiki.crushon.ai/wiki/Ultra_Model_Limits excludes free tier (older snapshot). Conflict/possible rollout differences: free attachment not established; no full current entitlement certified. World Card builder retains exact historical/native-shaped payload for archival or maintenance only, and returns explicit restriction in report. For free deployment transfer essential lore to an autonomous OC through COAICE, review lost conditional retrieval and context; do not automatically flatten all lore. Recheck actual eligibility.

## Validation
355 local tests passed in six groups (59 + 67 + 48 + 42 + 74 + 65), including five new test methods and 32 route subtests across two of them. AIRAICE 68/68 including two boundary tests. No native tests. Existing alternate count caps from AIRAICE documentation were used without new current verification. All material losses still require actual manual review; fixture approvals are not actual creator approvals. Four pending platforms and historical Backyard unchanged.
