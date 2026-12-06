# Internal examples (NOT vFlip import formats)
Every *.json.example is a VFAICE working plan, with placeholder field values and snake_case internal keys. Copy edited content into corresponding native UI fields only after confirmation; do not import these files. Character gender/age/control placeholders are illustrative, not creative defaults. Script source placeholder is not executable. Room objects and local references are working labels, not native IDs. A bundle is an array of {id,plan,requires:[local IDs]}; not an archive import. Actual native payload must be based on verified creator export schema. Bridge owns foreign mappings.

Native JSON workflow (0.3): consult `references/NATIVE_FORMATS.md` first; use `audit-native` for vFlip v1 JSON, separate from internal editor plans. Source-backed caps supersede older observations. Preserve unknown metadata, never silently normalize legacy data, and distinguish structural findings from editorial scores. Native example files are draft shapes, not tested imports. Bridge owns foreign conversions.

`STORY_DIRECTOR_DESIGN.md` is an optional editor preparation sheet for the current Story Director. Never import it or assume its columns correspond to serialized fields.

Current World editor (0.5.2): `references/WORLD_EDITOR_CURRENT.md` supersedes old tag count and adds confirmed 2–12 characters, up to 6 rooms, 40 chapters/endings combined and 100 visuals. Consult `templates/WORLD_STORY_DESIGN.md` for editor-only story planning; preserve unverified native nested fields.

World chapter editor (0.6.0): consult `references/WORLD_CHAPTER_EDITOR.md` and `rules/CHAPTER_WORKFLOW.md` for the supplied condition/effect catalog, group modes, confirmation and recurrence. Optional `audit-chapter-plan` uses `templates/requests/chapter_plan.json.example` (internal only, never native import). The older unknown-condition statements concern serialization and runtime, not the now-reported UI options.

`CHARACTER_BEHAVIOR_TEST.md` is an optional editorial worksheet for a controlled comparison of observed behavior, never a native import or required auxiliary file.

- `requests/native_acceptance.json.example`: pending private acceptance worksheet, not an import candidate.
