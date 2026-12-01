# RP-AICE CI — V 0.3.3 (2026-12-01)

Optional developer-only offline runner. No installation, model, platform account or paid API required. On GitHub, use Actions > RP-AICE offline QA > Run workflow. There is no push, PR or scheduled trigger. A private-repository hosted runner may consume the account's Actions allowance. Local usage from the repository root:

```
python -m unittest discover -s ci -p test_run_ci.py -v
python ci/run_ci.py --local-tests
```

The runner pins the QA and optional Local Agent archives, reads the four exact kit digests from the verified QA archive, checks the complete member inventory and each SHA-256, rejects unsafe and duplicate ZIP paths, and executes only verified kit code in temporary directories. The existing QA exercises run in separate Python subprocesses; no native import, real model, policy check or publication is performed. It stops on the first failure or timeout. This is a fixed baseline, not a generic latest-version resolver: update pins only after validating a new QA baseline. The bridge and other specialists are not executed by the original production QA workflow.

Historical V 0.1.0 local evidence on 2026-11-30: 6 integrity unit tests, 96 production QA assertions, 139 Local Agent regression tests, 933 JAICE tests and 1251 SPAICE tests passed. The latter two were run separately, not by this workflow. The VFAICE, STAICE and Bridge regression suites did not finish in the shared environment's time budget. CI hosted execution is not yet verified. No active kit or roster file is modified.


## V 0.2.0 — full kit coverage

`KIT_PINS.json` locks the 37 exact Git blob SHA-256 values of the distribution baseline. The controller checks the archive inventory, Git blob digest, every internal manifest entry, and VERSION.txt before executing the existing test suite in a temporary directory. It supports a read-only integrity audit, independent per-kit regression runs, timeouts, machine-readable results and per-kit logs. Failed, empty, skipped, timed-out or unverified suites never count as a successful complete run. The original production QA runner is unchanged.

From the repository root (or after copying the 37 exact kit ZIPs to `kits/`):

```sh
python -m unittest discover -s ci -v
python ci/run_kits.py --integrity-only
python ci/run_kits.py --workers 2 --timeout 180
python ci/run_kits.py --only JAICE --only SPAICE
```

The full inventory must be present even when selecting a subset. See `kit-report/results.json` and the per-kit logs; the process returns nonzero if any selected suite is not fully successful. On GitHub, use **RP-AICE kit regressions** with `integrity` (default) or `full` mode. Both workflows remain manual; hosted runner use can consume private repository quota. No live platform import or LLM evaluation is performed. No specialist archive is changed.

## V 0.2.1 — Bridge promotion

Only the active Bridge pin changes from 0.56.2 to 0.56.3. The previous baseline is available at GitHub commit c9e394c. All 72 Bridge test modules passed separately (1,122 tests); monolithic discovery exceeded the local execution limit. Historical QA remains pinned to its original inputs. Hosted Actions execution is unverified.

## V 0.2.2 — Local Agent 0.3.0-alpha

The production QA runner pins the new Local Agent archive. Its suite now includes 153 tests, with 14 specialized adapter tests. The 37 kit pins are unchanged. Historical CI 0.2.1 remains the fixed input for the separate specialized parity verifier; it is not silently replaced. Hosted Actions execution is unverified.

## V 0.2.3 — Local Agent 0.4.0-alpha

The production QA runner pins Local Agent 0.4.0-alpha (165 unit tests). All 37 kit pins are unchanged. The separate secondary compatibility verifier uses the archived CI 0.2.2 baseline, with 26 positive and 26 negative independent source comparisons and 13 cross-target refusals. Hosted Actions execution is unverified.

## V 0.2.4 — Local Agent 0.5.0-alpha

Pin Local Agent 0.5.0-alpha (179 tests) with 38 static checks across all 37 kits. The 37 kit pins and historical Production QA inputs are unchanged. The final eight-kit source parity verifier is separate and uses the archived CI 0.2.3 baseline (32 source/HTTP comparisons). Hosted Actions execution is unverified.

## V 0.2.5 — JAICE 1.26.4 promotion-ready candidate

The historic Production QA inputs retain their original SHA-256 pins. Exact filenames are resolved in `kits/`, then `archives/kits/` only if absent from the active directory. Existing mismatched active files are rejected instead of silently bypassed. Unknown, unsafe or missing filenames are rejected. The proposed active pins replace only JAICE 1.26.3 with 1.26.4; 36 other kit pins are unchanged. The Local Agent pin becomes 0.5.1-alpha. Do not apply these pins until the candidate distribution archives are available. Hosted workflow remains manual and unverified.

## V 0.2.6 — Bridge 0.56.4 promotion

Only the active Bridge pin changes from 0.56.3 to 0.56.4. The Local Agent pin becomes 0.5.2-alpha. The historical QA inputs and 36 other kit pins are unchanged. All 72 Bridge test modules passed separately (1,123 tests). Hosted workflow remains manual and unverified.


## V 0.3.0 — Digest-pinned version comparison and review gate

`ci/compare_versions.py` compares two exact revisions of the same specialist (or Local Agent), read-only, without executing any archived code. Supply the actual SHA-256 of each ZIP, **not** its Git blob ID. Both complete member manifests, archive digests and version/filename identity must validate; no inference from a newer manifest alone. This is separate from specialist runtime tests, which are still required before promotion.

```sh
python ci/compare_versions.py "archives/kits/JAICE V 1.26.3.2026.11.30.zip" "kits/JAICE V 1.26.4.2026.12.01.zip" --baseline-sha256 "$BASELINE_SHA" --candidate-sha256 "$CANDIDATE_SHA" > version-report.json
```

Exit codes: `0` = byte inventory unchanged or all exact changes explicitly reviewed; `1` = at least one unreviewed change; `2` = invalid input/integrity/review error. The report goes to stdout; verification messages go to stderr. Do not direct the report to an input archive. The generated `MANIFEST.sha256` is checked but excluded from the content delta. All other files (including version metadata, newly added files, and removed files) require review when changed. Name-based categories are advisory, text line counts and JSON pointer changes are diagnostic only. Text/JSON diagnostics are bounded; exact byte comparisons always cover every member. A unique removed/added pair with identical bytes is a rename hint, not an approval.

A reviewer may create a JSON file with exactly `baseline_sha256`, `candidate_sha256`, `changes` (list). Each change row has exactly `path`, `before_sha256`, `after_sha256`, `reason` (nonblank explanation after inspecting the actual diff). Use JSON `null` for an absent file on the corresponding side. Copy the exact hashes and paths from the report. Pass `--review review.json` on a second invocation. Missing approvals leave a nonzero result; unknown, duplicate or stale approvals fail closed. An example draft generator is shown below; its blank reasons must be replaced with actual review explanations, not blanket approvals.

```python
import json
from pathlib import Path
r = json.loads(Path('version-report.json').read_text(encoding='utf-8'))
review = {'baseline_sha256': r['baseline']['sha256'],
          'candidate_sha256': r['candidate']['sha256'],
          'changes': [{k: row[k] for k in ('path','before_sha256','after_sha256')} | {'reason': ''} for row in r['changes']]}
Path('review-draft.json').write_text(json.dumps(review, indent=2)+'\n', encoding='utf-8')
```

A dedicated **RP-AICE version review** workflow can be manually dispatched with repository-relative ZIP paths, their independently established SHA-256 values and an optional committed review JSON. It runs the existing CI controller tests and then the comparison; unreviewed changes intentionally fail the workflow. No automatic push/PR/scheduled trigger. Hosted runner use can consume private repository quota; hosted execution is not yet verified. Local execution needs only Python 3.10+ and does not require external packages or APIs. This gate is opt-in before promotion, not an automatic merge/publish mechanism. It does not claim semantic preservation, native import compatibility or runtime equivalence. No kit pins or historical QA inputs change in this release.


## V 0.3.1 — Local Agent 0.6.0-alpha

The optional local test runner now pins Local Agent 0.6.0-alpha (206 tests, including 21 contextual resource selection tests). The historical Production QA inputs and all 37 active kit pins are unchanged. The five-kit contextual retrieval replay is separate from the historical production QA; run `python tests/verify_resource_selection.py --kit-dir /path/to/active/kits --pins /path/to/ci/KIT_PINS.json` from the extracted Local Agent archive. It verifies the five exact Git blob pins and complete internal manifests, uses a mock backend and checks that mandatory resources and full source survive budget checks. No actual model call, platform runtime or hosted Actions validation is claimed.


## V 0.3.2 — Local Agent 0.7.0-alpha

The optional local test runner now pins Local Agent 0.7.0-alpha (220 tests, including 14 session tests). All 37 specialist pins and historical Production QA inputs are unchanged. Reproduce the separate real-kit session replay with `python tests/verify_sessions.py --kit-dir DIRECTORY --pins /path/to/ci/KIT_PINS.json` from the extracted Local Agent archive. It verifies the exact JAICE and SPAICE archives, authenticated loopback HTTP, database reopen, restore, conflict and budget checks with a simulated backend. No actual model call, platform runtime or hosted Actions validation is claimed.


## V 0.3.3 — Local Agent 0.7.1-alpha

The optional local test runner now pins Local Agent 0.7.1-alpha (222 tests, including two new secondary native-reference regression tests). The 37 specialist pins and historical Production QA inputs are unchanged. Reproduce the separate 37-kit selection replay with `python tests/verify_all_resource_selection.py --kit-dir DIRECTORY --pins /path/to/ci/KIT_PINS.json` from the extracted Local Agent archive. 69 cases, standard and tight-focused plans, complete manifest and Git blob SHA-256 checks, simulated backend only. No live model, native platform or hosted Actions validation is claimed.
