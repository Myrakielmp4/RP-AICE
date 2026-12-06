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


## 2026-12-06 — Studio transfer and context evidence

Official indexed [Identity & Greeting](https://docs.anime.gf/field-guides/identity-and-greeting) describes Name as in-chat identity and Description as stable facts. [Lore & Examples](https://docs.anime.gf/field-guides/lore-and-examples) describes additional background text, independent alternative greetings and structured exchanges. Permanent tracks Name and Description; Total adds Greeting, Lore and Message Examples. The rough four-character-per-token counter is a writing estimate. The treatment of alternates in the live counter is not established; compare each opening separately for editorial review. No hard numeric limit, native tokenizer or keyword retrieval behavior inferred.

[Visibility & Publishing](https://docs.anime.gf/field-guides/visibility-and-publishing) distinguishes Public, Unlisted (tokenized link), Private and restrictions on some private/delete actions after a message threshold. Verify the actual threshold and update controls before any irreversible change. [Importing Characters & Chats](https://docs.anime.gf/studio/importing-characters-and-chats) documents Tavern-style JSON/PNG and supported public link imports; separately JSONL, TXT and supported JSON chat uploads linked to an existing character. TXT import requires self-speaker identification; JSONL can use the exported user name. Native JSONL chat export is recommended for higher-fidelity backup, but not proof that every associated resource survives. Preserve original chat, persona, card and media separately. [FAQ](https://docs.anime.gf/tokens-and-faq) describes automatic memory fragments after roughly 8000 new chat tokens with bounded active memory and later condensation/archive. This is not a guaranteed retrieval window or creator-authored lore mechanism. Current account entitlements remain unknown.
