# RP-AICE

Development and test mirror of RP-AICE Suite (private repository).

The primary use remains conversational: load the relevant self-contained specialist ZIP into a compatible LLM. No installation, mandatory API or paid provider. The optional local adapter is separate.

## Layout

- `kits/`: 36 active platform specialist ZIPs and Bridge, with their original version names, internal tests and manifests.
- `local/`: optional Local Agent adapter (alpha).
- `qa/`: independent synthetic production exercise, not a native import or part of the creator roster.
- `docs/`: common contract and version/evidence register.

## Reproduce the production exercise

Extract the production QA ZIP and each of the four exact kit ZIPs into separate temporary folders. Verify the SHA-256 values in `KIT_PROVENANCE.json` and the kit member manifests before running trusted kit code. From the extracted QA folder:

```sh
python verify.py JAICE /path/to/JAICE
python verify.py SPAICE /path/to/SPAICE
python verify.py VFAICE /path/to/VFAICE
python verify.py STAICE /path/to/STAICE
```

The paths must point to the extracted kit root containing AGENT.md. The script writes verification reports only in the extracted QA folder. The four checks cover actual supplied source/candidate payloads, local structure, independent delivery inventory, literal conservation, and partial editorial review; they do not prove live platform import, policy compliance, model performance, or free entitlement. See the QA README for full scope and evidence. An optional manually triggered GitHub Actions workflow reproduces this pinned QA baseline and the Local Agent unit tests. See [CI instructions](ci/README.md). No automatic push, PR or scheduled execution is configured. Future revisions should preserve the original source and use the exact corresponding kit versions.

Drive remains the distribution source: https://drive.google.com/drive/folders/1V6ywv5PhoRuEfgMZLHxDxfWAzz-1ae9y
