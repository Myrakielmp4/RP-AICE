# anime.gf

Studio provides description, greeting, lore, alternative greetings and examples; separate identity, scene, style, public tagline and visibility. Tavern-style JSON/PNG import is documented, but exact field mapping, lore activation and V2 extensions are not established. Bridge can relay a bounded text-only V2 candidate; review its mapping in a private character. The token estimate of roughly four characters per token is not a hard limit. Avoid redundant lore, check each alternative opening independently, compare examples under the same model, and distinguish imported chat history and persona from character content. No native chat import builder or script support in this release.

Public references, checked 2026-11-27 (some indexed excerpts only):
https://docs.anime.gf/studio/importing-characters-and-chats
https://docs.anime.gf/studio-reference
https://docs.anime.gf/field-guides/lore-and-examples
https://docs.anime.gf/tokens-and-faq

No live import/runtime test. Worksheet field names and required fields are local design conventions, not native limits.

Studio transfer: Title is public presentation; Name is the in-chat name. Never substitute the title automatically for the name. Description holds stable identity and behavior; a separate Personality worksheet heading is authoring material to map into Description, not proof of a separate native field. If name, description or an explicit Public/Unlisted/Private visibility choice is missing, keep the worksheet editable and mark placement unresolved before delivery. Unlisted is link-based, not private. Verify actual save/update restrictions before changing visibility. The Studio permanent estimate counts Name and Description; Total additionally includes Greeting, Lore and Message Examples. Do not equate this displayed estimate with a measured runtime prompt or assume keyword-triggered Lore. Use actual counter/readback for alternate openings. Preserve text when reallocating. New characters need an avatar; check current editor image requirements rather than assuming a text-only draft is publication-ready.

2026-12-02 — indexed official Studio guidance: https://docs.anime.gf/field-guides/identity-and-greeting ; https://docs.anime.gf/field-guides/images-and-presentation ; https://docs.anime.gf/field-guides/lore-and-examples ; https://docs.anime.gf/field-guides/visibility-and-publishing . Direct visibility page retrieval failed; current policy/free access and native behavior remain unverified.
