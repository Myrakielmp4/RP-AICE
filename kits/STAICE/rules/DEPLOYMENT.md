# Deployment rules
Native-first: use card JSON or PNG, World Info JSON, then manual STscript/Quick Reply, then explicitly requested extension. Minimize independent files without destroying portability or shared resources. Never duplicate embedded and global copies by default. No JAICE 400 KB or 9000-token ceiling; use installed configuration/model and measured prompt. Unknown fields preserved on migration; no silent normalization. Outputs never overwrite originals. No live install, server changes or external dependency without explicit request. No sample content beyond templates. Separate local developer package from exported native resources. Native tests are strongly recommended for claims about imports or runtime, not a prerequisite for a clearly labeled candidate.

Select the minimum profile in PROFILES.md. Default portable output: a native card (JSON or PNG) and a standalone World Info file only if required; use embedded lore where appropriate. No mandatory automation, Regex set, server plugin, or extra files. A separate automation dependency must be explicitly justified, documented and verified on the target installation.

Never deploy Bridge plans, STAICE batch registries or audit reports as runtime dependencies. Cross-platform transfers belong to Bridge; keep reviewed native SillyTavern candidates and private provenance separate.


Apply `rules/FREE_ONLY_RELEASE.md` (including `skills/FREE_TIER_AND_BUDGET.md`) and the applicable common skills in `references/COMMON_SKILL_MAP.md`. Use `templates/FREE_RELEASE_REVIEW.md` as an inline internal checklist, not a mandatory extra artifact. No premium recommendation; policy/free readiness stays separate from existing quality scores.
