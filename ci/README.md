# RP-AICE CI — V 0.2.6 (2026-12-01)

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
