# Agnai Chat

Check character editor field placement, personality format and memory books separately. Group chat speaker and macro binding must be tested separately. V2 interchange is not the native Agnai backup format.

Public references, checked 2026-11-27:
https://agnai.guide/docs/creating-a-character/
https://github.com/agnaistic/agnai/issues/330
https://github.com/malfoyslastname/character-card-spec-v2/blob/main/spec_v2.md

Evidence: documented interchange; local V2 profile tests only. No account/native import test. Unknown native limits are not asserted.

## 0.2.0 update
See MEMORY_AND_EVENTS.md for documented memory engine and Library Scenarios, local simulation assumptions and independent review workflow.


For the user-supplied Agnaistic technical documentation, read `references/AGNAI_GUIDE_REVIEW.md` and consult the preserved `references/AGNAI_GUIDE_SNAPSHOT.txt` when needed. Apply `templates/PROMPT_EMBED_REVIEW.md` to prompt, embedding and preset requests. The optional `python tool.py review-prompt templates/prompt-review.request.json` checks a limited documented lexical subset, not native rendering or semantic compliance. The snapshot is not a current guideline verification.

Current format evidence supersedes the older bounded-V2-only authoring choice: see `references/CHARACTER_FORMATS.md` and the three witnessed formats. Older helpers retain their explicit limited profile.
