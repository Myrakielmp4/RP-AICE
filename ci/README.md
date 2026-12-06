# Development checks

The public kits are ordinary directories. Their original member manifests are preserved, with updated hashes for narrowly documented public-distribution edits. `KIT_PINS.json` pins the active directory inventory, versions, member counts and manifest SHA-256 values.

Run from the repository root with Python 3.10+:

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
