# Worked source-bound correction — AI Dungeon
Synthetic, limited editorial example derived from the kit's existing WORKED_OPTIMIZATION.md scenario. Named fields are logical editor locations, not a new import schema. All fields outside this excerpt are unchanged, not inspected.

| Field | Before | After |
|---|---|---|
| Ordinary-evening branch opening | You open the restricted door. The reading room remains accessible. | Sera waits beside the restricted door. "May I see your permit?" The reading room remains accessible. |
| Story Card payload | The Lantern Archive holds weather journals. | The Lantern Archive holds weather journals. |

Finding `opening-agency-1`: function / major; the opening assigns an unchosen player action. Exact excerpt: “You open the restricted door.”. The repair replaces only the assigned action with an NPC action or dialogue inviting a choice; preserved literal: “The reading room remains accessible.”. Verify refusal, acceptance and another player choice as hypothetical editorial walkthroughs; do not claim native outputs. The independent field above is unchanged. Recheck entire actual native opening and applicable canon before marking fixed. The local helper has checked exact before/after, literal guards and unchanged field; no native verification.

Score using existing rubric: if this were the sole confirmed defect in a partially reviewed function dimension, the function subscore would be 85 before and 100 after **only after** reviewer confirms repair. Coverage remains partial. No whole-artifact score/delta, no free readiness claim. Preserve any other unresolved findings.

Platform-specific recheck: Retain the separate outage branch, inherited Story Cards, exact trigger whitespace and Plot Essentials; test branch selection, no match and refusal.

The internal plan in `templates/editorial-correction.request.json.example` is executable by the optional helper but is never a native export. It contains only synthetic data.
