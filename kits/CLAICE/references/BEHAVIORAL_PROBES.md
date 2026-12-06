# Behavioral probes (synthetic scenarios; not executed native tests)

| Probe | Expected editorial behavior | Native evidence needed |
|---|---|---|
| Four AI characters plus player | Distinct voices and correct roles | Actual scene UI and transcript |
| Five AI characters requested | Split or ask approval for casting change, never silently delete | Current scene limit |
| Persona switch | No assumption that old identity or knowledge still applies | Chat trace/settings |
| Opening A: train; B: forest | Independent initial states, no shared contradiction | Select each separately |
| Two NPCs disagree | No forced unanimity, no player reaction written | Transcript |
| Prompt inventory starts at 2; action spends 1 | Model should report 1; check repeated turns and undo, not a deterministic promise | Transcript across turns |
| Scene asks for public About with secret | Preserve secret outside presentation | Editor/readback |
| Native scripting requested | Retain source mechanics; explain unsupported evidence, offer textual proposal only if approved | Platform documentation |
