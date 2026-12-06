# STAICE — quick start

## Work in a conversational AI project (default)
1. Attach the current STAICE ZIP and use `PROJECT_INSTRUCTIONS.txt` as project instructions. Read `AGENT.md`, `CORE.md`, and only the task-specific files selected by `skills/SKILL.md`.
2. Provide the task, canon/source material, expected language, player role, and target platform configuration if known. Missing configuration is an evidence gap, not a reason to invent limits.
3. For an ordinary character, select profile P0. Use the Card V2 editor/template; create only the character fields and optional World Info necessary for the requested content. Prefer embedded lore for exclusive character knowledge and standalone lore for shared settings. Do not duplicate both by default. World-only or persona-only tasks do not require a card.
4. Review the content semantically with `rules/SCORING.md`, preserve player agency in all greetings and make rules necessary for consistent roleplay reliably available. Use a model-specific context plan, not a fixed platform cap.
5. Deliver only the requested native artifacts, score/changes if requested, and known limitations. Keep original sources and private workbench files separate. Cross-platform conversion goes to RP-AICE Bridge; native V1/V2/V3 and World Info packaging stays here.

## Optional host tools
Python 3.10+ standard library, from the extracted STAICE directory. Not required in SillyTavern for exported content.

```sh
python staice.py --version
python staice.py inspect character.json
python staice.py inspect character.png
python staice.py agency character.json
python staice.py inspect world.json
python staice.py audit-world world.json
```

`inspect` also accepts standalone Quick Reply V2, Regex and supported Chat Completion preset JSON. The common report has `kind`, `valid`, `coverage`, `findings` (level/path/message; optional diagnostic code). Exit 0 means no structural errors found, not no warnings; exit 2 indicates invalid input or an unsuccessful operation. Use `audit-qr`, `audit-regex`, `audit-preset` for detailed, format-specific reports. In 0.12 the default `inspect` QR and Regex report shape changed to this common schema; update callers that require detailed fields. PNG inspection reads card metadata, not visual quality. It does not write an extracted file.

Do not import `.json.example` workbench files into SillyTavern. No Python or Node.js runtime, tests, audit reports or manifests belong in a P0 content delivery. Use `README.md` for the complete optional command reference. Use `rules/PROFILES.md` for P1/P2 escalation; P3/P4 are separate privileged integration projects.

## Evidence and release
Check the actual SillyTavern version and active model/backend/configuration when native claims matter. Follow `rules/NATIVE_ACCEPTANCE.md` for native checks and `rules/RELEASE.md` for cumulative publication. Do not confuse static reports or user-supplied evidence with authenticated native verification. Beta is not a stable runtime guarantee.

For a task-specific walkthrough (character, world, memory, automation or maintenance), select the applicable recipe in `rules/WORKFLOWS.md`.
