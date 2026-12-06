# SpicyChat

Create name, personality, greeting and advanced scenario/examples, then review tags and visibility separately. JSON/PNG character import is documented, but field coverage and V2 variant handling are unverified: use editor worksheets. Lore entries have name, keywords, content; local validator conservatively counts UTF-16 units against the documented 1000-character ceiling, at most 5000 entries. Documented scan checks the last four messages; entries can remain active about two turns. No recursive activation from lore body. Prefix/suffix wildcards and user/character macros documented; verify case and actual matching. Shared keys can activate multiple entries; budget accordingly (about 20% of context in the guide, dependent on subscription). The guide describes one attached lorebook and private characters only; verify current editor availability before publication. No lorebook import claimed: docs list it as planned. Do not equate lore with dynamic user memory.

Public references, checked 2026-11-27:
https://docs.spicychat.ai/product-guides/lorebook
https://docs.spicychat.ai/product-guides/creating-chatbots
https://docs.spicychat.ai/advanced/importing-characters
https://docs.spicychat.ai/product-guides/creating-chatbots/advanced-settings

Documentation evidence only. No live import/runtime test. Worksheet field names and required fields are local design conventions, not native limits.

## Targeted character field documentation review — 2026-12-01
Official search-indexed guides consulted; the indexed pages may lag the live editor. Name 3–20 characters and permitted letters, numbers, spaces, hyphens and underscores; Title 3–100 characters and used for display/discovery; Personality maximum 5,000; Greeting maximum 2,000. The worksheet requires a nonblank opening as an editorial convention. The combined personality and selected greeting are checked before manual transfer; alternate greetings are retained, with a warning when too long. Maxima use conservative UTF-16 units locally (native Unicode counting not verified). A separate public_description field is not established by the creation guide; retain publication notes for editorial review. Public, unlisted and private visibility documented; lore attachment remains documented for private characters only. Advanced Scenario/Example Dialogue optional; no undocumented length limits imposed.

Sources:
- https://docs.spicychat.ai/product-guides/creating-chatbots/name
- https://docs.spicychat.ai/product-guides/creating-chatbots/title
- https://docs.spicychat.ai/product-guides/creating-chatbots/personality
- https://docs.spicychat.ai/product-guides/creating-chatbots/greeting
- https://docs.spicychat.ai/product-guides/creating-chatbots
- https://docs.spicychat.ai/product-guides/creating-chatbots/visibility
- https://docs.spicychat.ai/product-guides/creating-chatbots/advanced-settings
- https://docs.spicychat.ai/product-guides/lorebook

No actual editor, native import, full policy or free entitlement verification.


## 2026-12-06 — Indexed documentation and standalone authoring

Rechecked official [Lorebook](https://docs.spicychat.ai/product-guides/lorebook), [Tokens & Context](https://docs.spicychat.ai/advanced/tokens-and-context), [Memory Manager](https://docs.spicychat.ai/product-guides/premium-features/memory-manager), [Importing Characters](https://docs.spicychat.ai/advanced/importing-characters), [Advanced Settings](https://docs.spicychat.ai/product-guides/creating-chatbots/advanced-settings) and [Visibility](https://docs.spicychat.ai/product-guides/creating-chatbots/visibility) indexed excerpts. Direct lore/context/visibility fetch failed. The import guide explicitly describes filling Name, Greeting and Personality from imported cards, leaving tags, visibility and advanced fields for manual completion. Do not infer full V2 conservation. Definition Visibility is separate from listing visibility; a public or unlisted listing may still hide its definition, but do not assume hidden prompts guarantee secrecy. The Memory Manager guide limits manual memories to 250 characters and describes access for subscribers. Context documentation gives examples and reply limits, not verified account capacity. The indexed lore guide cites about 740 free lore tokens and approximately two-turn activation; the existing private-only, one-attached-book baseline is retained conservatively, not newly established by direct inspection. The optional standalone route uses no native book attachment and no premium memory requirement. Preserve source, review actual editor and disclosure before delivery. No native lorebook import or current free-fit certification.
