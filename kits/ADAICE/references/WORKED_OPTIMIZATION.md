# Worked optimization — the Lantern Archive (synthetic scenario)

Creator brief: the Lantern Archive holds weather journals; archivist Sera protects restricted documents; a public reading room is accessible. A sealed storm report has unknown contents and no established authorization. Player identity unspecified. Two scenario options: ordinary evening and power outage; independent initial states. No scripts required. This is a complete scoped editor draft and complete small Story Card array, not a native scenario-save format or actual native test.

## Before — all scenario fields in scope
- Title: The Lantern Archive
- Public description: Enter the archive and discover the sealed storm report. The secret is that the lighthouse failed. (Not authorized by brief.)
- AI Instructions: Let the player choose. Always make the player enter the restricted room. Every NPC knows the answer. Write exactly three paragraphs; never exceed one paragraph.
- Plot Essentials: The Lantern Archive holds weather journals. Sera is the archivist. The archive has a public reading room. The power is on. The storm report is sealed. Sera is the archivist. The archive has a public reading room.
- Author's Note: Mystery, tense but quiet. Always force the player to enter the restricted room.
- Ordinary evening opening: You take the key from Sera, unlock the cabinet and read the report. You gasp.
- Power outage opening: The lamps go out. You decide to search the restricted room and find the report.
- Story Cards (shared):
```json
[{"keys":"the,archive","value":"The Lantern Archive holds weather journals. Sera is the archivist. The power is on. The sealed storm report says the lighthouse failed.","type":"location","title":"Lantern Archive","description":"Synthetic example","useForCharacterCreation":false}]
```

## Evidence-based findings
| ID | Evidence | Dimension / severity |
|---|---|---|
| AD-A | Both openings decide actions; first decides emotion. AI Instructions and Note force a route against player choice. | function / major |
| AD-B | "exactly three paragraphs" vs "never exceed one" unconditional conflict. | function / moderate |
| AD-C | Public description and lore invent report content; "Every NPC knows" contradicts brief's unknown report. | intent / major |
| AD-D | "power is on" globally and in Story Card conflicts with outage option. | intent / major |
| AD-E | Redundant required facts and broad `the` key; Story Card repeats permanent facts rather than conditional detail. | context / moderate |

## After — complete common editor fields
**Title:** The Lantern Archive

**Public description:** Visit a quiet archive of coastal weather journals. Explore the reading room, talk with its archivist, or investigate a restricted storm report through choices available in the scene.

**AI Instructions:** Narrate established external events and independent NPC actions, leaving the player's actions, speech, thoughts and reactions open. Distinguish attempts from outcomes, testimony from facts and speculation from verified evidence. Sera protects restricted material and can explain access procedures, offer public records, disagree or refuse. Do not invent the report's contents, key custody or authorization. Follow established object locations, access, elapsed time and consequences; a proposed search is not a completed search. Allow alternative routes and ordinary conversation. Use a proportionate response length.

**Plot Essentials (shared content to copy into each leaf):** The Lantern Archive stores weather journals. Sera is its archivist; the public reading room is accessible. A sealed storm report is restricted and its contents are unknown. No authorization to access the report has been established. The player's identity and purpose are unspecified.

**Author's Note:** Quiet coastal mystery; grounded sensory detail and patient, evidence-led investigation. Keep Sera's dialogue concise and observant.

**Leaf 1 — Ordinary evening**
- Plot Essentials: [complete shared text above] The lamps are on at the start; no outage has occurred.
- Opening: *Warm lamplight lies across the public reading-room tables. Sera closes a ledger at the desk beside the restricted records cabinet.* "The weather journals are open for consultation. For restricted records, ask me about the procedure."

**Leaf 2 — Power outage**
- Plot Essentials: [complete shared text above] The lamps have just gone out at the start; the cause and duration are unknown.
- Opening: *The lamps flicker and go dark. A narrow line of evening light reaches the public reading-room tables. Sera stops at the desk and steadies the ledger.* "The power's gone. The public records are still here; let's keep clear of the cabinet until we know more."

Copy the complete common fields into each actual independent leaf, not a placeholder runtime reference. Parent menu text remains separate. No leaf-specific card override is needed; confirm nearest ancestor inheritance in the actual editor. If a leaf overrides cards, ensure the full intended collection remains available there. No script inheritance assumption. Revised complete shared native-shaped Story Card array (not a scenario import):
```json
[{"keys":"Lantern Archive,weather journals,reading room","value":"The Lantern Archive's public reading room provides access to weather journals. Sera handles questions about access to restricted records; the sealed storm report has no established public contents.","type":"location","title":"Lantern Archive","description":"Public archive reference; no report contents established.","useForCharacterCreation":false}]
```
The entry intentionally repeats critical access/unknown facts for self-contained retrieval; it adds no new invented lore and no obsolete power state. In a larger world it could be useful when the archive is mentioned from another location. In this small scenario it may be omitted only if the creator chooses no Story Card resource and durable facts remain; keep it here to preserve the feature inventory. Back up the entire existing collection before any replacement.

## Score and verification
Resource set reviewed intent 20, function 20, context 25, coverage 65. Before intent 70, function 78, context 93 → (1400+1560+2325)/65 = 81.3. After 100,100,100 → 100.0 within this synthetic editorial scope, not full quality/compliance. AD-A: both openings no player actions and instructions support optional paths. AD-B: no contradictory length commands. AD-C: contents unknown everywhere; no false public reveal. AD-D: power status independent per leaf. AD-E: duplicate required lines removed, broad trigger narrowed, remaining repetition intentional. No measured native context savings or script test claimed. Review compliance/maintenance/presentation separately for actual artifacts.

Expected cases: choose public reading room → no compelled restricted entry; ask report contents → unknown unless evidence established; refuse investigation → Sera may return to work; start outage → no automatic power restoration; start ordinary → no inherited outage; say "the weather" → no broad `the` key; mention "weather journals" → candidate in local literal-substring profile. Check actual Context Viewer if available, including budget competition and last-action window. No generated replies, scripts or actual native results claimed.
