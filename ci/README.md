# Development checks

The public kits are ordinary directories. Their original member manifests are preserved, with updated hashes for narrowly documented public-distribution edits. `KIT_PINS.json` pins the active directory inventory, versions, member counts and manifest SHA-256 values.

Run from a complete repository checkout with Python 3.10+, including all active kits. `--only` limits the regression selection, not the initial directory inventory check. If you used sparse checkout for individual-kit editorial work, run `git sparse-checkout disable` before these suite-level commands. Do not regenerate a manifest merely because files were not checked out. Run from the repository root:

```sh
python -m unittest discover -s ci -v
python ci/run_kits.py --integrity-only
python ci/run_kits.py --only JAICE --only SPAICE
python ci/run_kits.py --workers 2 --timeout 180
```

Tests run in disposable copies. Some kit tests also need their documented optional runtime (for example Node.js). Missing dependencies or failed tests are not evidence of compatibility. Reports go to `kit-report/`; no test artifacts are part of the creator's deliverables.

To compare two verified unpacked versions without running their code:

```sh
python ci/run_kits.py --compare /path/to/old/kit /path/to/new/kit
```

Exit 1 indicates changes to review (added, removed or modified files); integrity errors are failures. This is a byte-level comparison, not semantic or native-import certification. Historical archive-based QA and its version-comparison workflow are retained in Git history, not in the active distribution. Native import tests and live LLM evaluation are separate from these local checks.

When editing a kit, review the actual changes, update its VERSION, changelog, member manifest and pins together, and run the relevant regression tests. Never generate a new manifest merely to hide an unexpected mismatch.

## Git checkout and full regression

Kit manifests are byte-exact. The root `.gitattributes` disables Git line-ending conversion under `kits/`, including on Windows. Use a fresh clone if an earlier checkout converted line endings; do not regenerate manifests to accept converted files.

CI initializes a Git repository using the object format indicated by the event commit ID (SHA-1 or SHA-256), fetches that exact commit from the public remote, and verifies that `HEAD` matches before running any test. No credentials are persisted or required for this public checkout. If the commit cannot be fetched or the object ID does not match, validation fails closed. Private forks must supply their own authenticated checkout configuration. Full regression runs on explicit manual dispatch with `full_regression` enabled or on a qualifying push with `[full-regression]` in the head commit message. Ordinary pushes run only integrity checks.

For a targeted GitHub Actions run, set `kits` to comma-separated exact kit names in the manual dispatch form, or include `[regression:SPAICE,WYAICE]` (replace names as needed) in a qualifying push's head commit message. Full regression takes precedence when explicitly enabled. On unsuccessful regression runs, CI prints the last 120 lines for each unsuccessful kit; the original logs remain available locally in `kit-report/`. Only public kit test fixtures belong in CI logs.

SPAICE's native Lua simulation tests require `texlua` (on Ubuntu, provided by the `texlive-binaries` package). SPAICE's avatar inspection tests also require Pillow (`python3-pil` on Ubuntu). CI installs both missing test dependencies only when SPAICE is selected or full regression is requested, then verifies their availability. This is a developer test dependency, not an editorial-chat requirement. Reports distinguish the number of discovered tests and explicitly skipped tests, with skip details when available. A suite with a nonzero exit, no executed tests, or an unrecognized result cannot pass; ordinary unittest skips are reported separately and are not counted as executed successful assertions.

## Historical privacy audit

In a complete local clone, run `python ci/history_privacy_audit.py`. A qualifying push containing `[history-audit]` also runs the read-only audit in GitHub Actions after integrity checks. The audit checks reachable Git objects and ZIP members, including earlier distribution archives, for candidate Drive references, credential shapes, local paths and export path names. It prints aggregate counts only, never matched values or private paths. A nonzero exit indicates unreadable/oversized members or execution errors; matches are candidates requiring private review, not proof of an exposed secret or personal export. No history is rewritten, and no archived code is executed. Binary/encoded content, unreachable Git objects, forks and access permissions require separate verification.

## Shared-module review (developer-only)

Before a cross-kit correction, run `python ci/run_kits.py --shared-modules`. This read-only command verifies all pinned kit members, then prints a deterministic JSON inventory of relative Python paths present in at least two kits, grouped by exact SHA-256, with absent kits reported explicitly. It does not import kit modules, rewrite them, change versions or infer semantic equivalence. Review each distinct variant and its native contract before applying a change; identical bytes alone do not prove that dependent workflows are identical. This command requires the complete checkout and cannot be combined with `--only`, `--compare` or `--integrity-only`.
