# Worked correction — The Canal Room
Synthetic two-character room, player-character mode. Two text-only V2 candidates plus manual room plan; no pack schema assumed.

**Before:** Edda (lockkeeper) description: “Knows the canal timetable. Does not know the sealed cargo manifest.” Personality: “Direct, formal; always tells the visitor the cargo contents.” Scenario: Gate shut; cargo manifest sealed; inspector Bram absent. Greeting: *You break the seal and Bram reads the manifest.* “Proceed.” Example: Edda: “Bram knows it is gold.” Bram (inspector) description: “Inspector assigned to the canal. Has not read the manifest.” Personality: “Cautious.” Scenario: Inspector away on another inspection. Greeting: *Bram examines the unopened manifest.* “I need clearance.” Room note: Edda and Bram must both answer every turn. Memory: “Visitor opened the manifest.” No evidence.

**After (complete affected character fields)**
Edda: Description: Lockkeeper responsible for gate operation and public timetable; she has not read the sealed cargo manifest. Personality: Direct and formal, protective of procedure; when asked about unknown cargo, offers public information and requests inspection rather than speculating. Scenario: Gate shut, manifest sealed, Bram absent. Greeting: *Edda sets the timetable on the railing.* “The gate remains shut. I can explain the timetable while we await inspection.” Example: Visitor: “What is inside?” Edda: “I have not seen the manifest.”
Bram: Description: Canal inspector assigned to review sealed manifests when present; currently has not read this one. Personality: Cautious, dry, distinguishes testimony from evidence; checks clearance before inspection. Scenario: Bram is away in the Edda opening. His own independent opening starts at his inspection desk, with an unopened manifest and unknown clearance. Greeting: *Bram places the unopened envelope on the inspection desk.* “I can explain the procedure. We still need clearance.” Example: Visitor: “Is it gold?” Bram: “An unverified claim. The seal is intact.”
Room plan: Edda present at gate; Bram absent until established arrival. When present each speaks only when relevant. Shared facts: shut gate, sealed manifest, public timetable. No unverified memory event; retain “contents unknown; seal intact.” Use no unsupported scripted state. Separate Bram's standalone opening from Edda's branch. No TAI pack output.

**Review:** intent major for contradictory knowledge; function major for imposed action and major for absent actor speech; context moderate for false memory (one distinct cause); maintenance moderate for unconditional all-actors routing. Resource set partial weights 20/20/25/15; before 85.3, after 100 on examined checks only. Edition and actual room prompt still unknown. Planned dialogue probe: ask Edda about cargo while Bram absent, then introduce Bram with an established arrival; neither can certify contents without opening.

## Local checks and rubric arithmetic
- Edda bounded V2 validates: True (expected, passed locally).
- Bram bounded V2 validates: True (expected, passed locally).
- Two distinct character names: 2 (expected, passed locally).
- Edda scenario explicitly excludes absent actor: True (expected, passed locally).
- Score after editorial corrections: 100.0 (expected, passed locally).
- Raw before 85.3, after 100.0, reviewed coverage 80%; partial evidence. No global strict improvement claim.
