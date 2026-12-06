# Primary-library correspondence (source inspection; not native equivalence)
| Domain | JAICE | SPAICE | VFAICE | STAICE |
|---|---|---|---|---|
| Temporal | UMWC/AWSE templates; scoped scenario capsules | `SPAICE_CORE/clock.py`, `game_domains.py` calendar | `programmable_mechanics.py` elapsed/deadline + action journal | same arithmetic/journal; manual STscript projection |
| Memory | `JAICE_CORE/game_save.py`, `chat_save.py`, UMWC | `SPAICE_CORE/game_save.py`, `chat_save.py` | prefix checkpoint in composer; no certified native restore | same; manual variables are not safe stale replay |
| Narrative | RINE, authored AWSE commands | `templates/mechanics/narrative.json`, editor-plan gates | existing required flags; DAG reference only | existing required flags; DAG reference only |
| Game | AWSE explicit economy/state commands | `game_domains.py` inventory, economy and editor plan | local atomic resource journal | local atomic resource journal |
| Magic | authored AWSE rule/command, no assumed magic | reviewed authored Playbook logic | cooldown and nonstacking journal, advanced stacks local only | same; no automatic commit |
| Spatial | AWSE spatial feasibility hints; not route graph | `room_layout.py`, `portable_dungeon.py` (review scope separately) | linked numeric travel recipes; conditional routing local only | same |
| Random | reviewed ES6+ authored logic; do not assume seed parity | `game_domains.py` seeded dice uses the same Park–Miller 48271 core but a different command, limit and state contract; verify exact sequence and retain individual draws | confirmed dice recipes, new RNG local only | same |

All four share the internal `advanced_state.py` expected-state oracle; not an export format. For migration preserve scope, unit, action IDs, revisions, seed/algorithm and draws, exact quest edges, expiration semantics, routes and private/public state. Do not map the seed alone between engines. No cross-platform native restoration, automatic transpilation or account state mutation. Existing `bridge_core/mechanics_migration.py` binds source/destination artifacts and independent observation evidence; use matching cases from the shared reference, never use its predictions as observed runtime evidence. Unverified native behavior or unavailable free control requires explicit loss/manual fallback review.
