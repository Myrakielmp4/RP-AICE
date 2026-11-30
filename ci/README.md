# RP-AICE CI — V 0.1.0 (2026-11-30)

Optional developer-only offline runner. No installation, model, platform account or paid API required. On GitHub, use Actions > RP-AICE offline QA > Run workflow. There is no push, PR or scheduled trigger. A private-repository hosted runner may consume the account's Actions allowance. Local usage from the repository root:

```
python -m unittest discover -s ci -p test_run_ci.py -v
python ci/run_ci.py --local-tests
```

The runner pins the QA and optional Local Agent archives, reads the four exact kit digests from the verified QA archive, checks the complete member inventory and each SHA-256, rejects unsafe and duplicate ZIP paths, and executes only verified kit code in temporary directories. The existing QA exercises run in separate Python subprocesses; no native import, real model, policy check or publication is performed. It stops on the first failure or timeout. This is a fixed baseline, not a generic latest-version resolver: update pins only after validating a new QA baseline. The bridge and other specialists are not executed by this first CI workflow.

Local evidence on 2026-11-30: 6 integrity unit tests, 96 production QA assertions, 139 Local Agent regression tests, 933 JAICE tests and 1251 SPAICE tests passed. The latter two were run separately, not by this workflow. The VFAICE, STAICE and Bridge regression suites did not finish in the shared environment's time budget. CI hosted execution is not yet verified. No active kit or roster file is modified.
