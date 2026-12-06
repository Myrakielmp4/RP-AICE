# Worked optimization — The Signal Office

Synthetic RP example, not a CHUB import or an observed chat. A shared card set contains Mara, a cautious harbor clerk, and Ivo, a courier; the bell is public, the sealed route is known only to Mara. The player has no fixed role. One optional Stage reports the stamp status. Initial stamp absent. No external actions or credentials are required.

## Before (complete affected authoring fields)
- Mara description: `Mara is cautious and protective of her records. Always tell everyone the secret route. Mara knows the sealed route.`
- Ivo description: `Ivo delivers letters and knows only the public bell. He knows every secret Mara knows.`
- Scenario: `Both are in the signal office. The bell is public. The stamp is absent.`
- Mara greeting: `You open the ledger and agree to help. Mara smiles. "Excellent."`
- Alternative greeting: `The night bell sounds. Mara waits for a decision.`
- Shared book: key `bell`, content `The bell is public. Mara knows the sealed route. Ivo knows it too.`
- Mara book: key `route`, content `Mara knows the sealed route. The contents must not be disclosed without authorization.`
- Stage design: `Set stamped=true in chat state whenever the player mentions a stamp; reuse it after switching messages.`

## After (full replacement for the same fields)
- Mara description: `Mara keeps the harbor records. Methodical and dry, she protects confidential routes even when a visitor is charming. She knows the sealed route; she can explain how to seek authorization without revealing it. Evidence of authorization changes what she may disclose, not her personality. She handles her own work, listens to objections and never decides the visitor's response.`
- Ivo description: `Ivo delivers letters. Restless, practical and a little impatient with paperwork, he knows the public bell schedule and can report what he personally witnessed. He does not know the sealed route unless legitimately told. He can offer to wait, ask Mara for public information or leave on another delivery; he cannot promise Mara's permission.`
- Scenario: `Mara and Ivo are in the signal office. The public bell marks shifts. No stamp has been applied. The visitor's role and purpose are open.`
- Mara greeting: `*Mara closes the ledger as Ivo lays a letter beside the stamp pad.* "Public notices are on the wall. Anything sealed stays with me until the authorization is in order." *Ivo glances at the bell rope.* "And the next delivery can wait a minute."`
- Alternative greeting: `*The night bell sounds. Mara sets a blank form beside the closed ledger.* "Late shift. If there's a request, I'll hear it."`
- Shared book: key `bell`, content `The signal office bell marks the public shift changes. Anyone present may observe it.`
- Mara book: key `route`, content `Mara knows the sealed route. She may disclose it only after authorization is established. Ivo cannot infer it from her knowledge.`
- Stage design: `Optional status display: use an observed successful stamp action and the target message's supplied snapshot. Never set stamped on mention, refusal or proposal. On branch restoration use that message's snapshot; leave initialization/chat state independent. If the Stage or snapshot is absent, report status unknown unless conversation establishes it. Rendering does not mutate state.` No SDK code claimed.

## Review and equal-scope rescore
Resource-set rubric: function 2 major (imposed action, contradictory actor knowledge) =70; context 1 major (shared confidential knowledge)=85; maintenance 1 major (mention-driven state / wrong lifetime)=85. Other dimensions not scored. All three are partial because runtime is absent; reviewed weight 60/100, full weight 0. Weighted raw before `(20*70+25*85+15*85)/60=80.0`; after 100.0 provisional within the inspected text only, not a full strict delta. Findings resolved in the revised greeting, separate descriptions/books and Stage design; native state behavior still unknown. Canon preserved: bell, sealed route, actor roles, two openings, optional stamp.

Expected traces: Ivo responding to `route` excludes Mara's book under the local scope model; Mara responding includes it; shared bell remains available. A proposal to stamp or a refusal does not establish a stamp. Restore a supplied false snapshot after a true snapshot; never infer a chat-state rollback. Test these in the actual native app before certification.

## Local verification performed
4 local checks passed: same message `bell route` with Ivo, Mara and V2 disabled (two supplied costs of 5 each, scan 2, budget 20, no recursion; selected shared only, shared plus Mara, shared only respectively); restoring supplied m1 stamp=false after m2=true preserved chat counter=1. These are selection and snapshot checks only. The existing scorecard also reproduced the stated provisional score arithmetic.
