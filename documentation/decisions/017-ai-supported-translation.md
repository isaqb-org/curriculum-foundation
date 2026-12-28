# 017 - Translate Languages Other Than DE and EN with AI Support and a Reference Vocabulary

## Status: Proposed

## Context

- The isaqb.org website keeps copies of translated curricula (ES, IT, PT from 2021, ZH from 2023, ES and IT from 2025). From January 2027 on, it only links to https://public.isaqb.org/, so these copies disappear.
- For most of these languages there are no active volunteer translators.
- The ES, IT and PT PDFs attached to the releases 2023.1 and 2025.1 are still the 2021.1 translations.
- Issue #876 asked how to handle these languages. The working group favored option 1: AI translation, clearly labelled, based on the earlier human translations.

## Decision

- Languages other than DE and EN are translated with AI support (DeepL), using a reference vocabulary per language derived from the earlier human translations.
- English and German remain authoritative. The FLWG keeps both consistent.
- Translations are stored in a tree of their own, `docs-ai/`. It mirrors `docs/` and contains a copy of the English text plus the translations. `docs/` stays German and English only. Every translated block carries a fingerprint marker of its EN source block and its review status.
- AI-supported translations are marked on the title page, in the page header and on a notice page.
- Details: [Concept for AI-supported translation](../translation/translation-concept.adoc).

## Rationale

- An up-to-date, clearly labelled AI translation is preferable to outdated translations or removing languages (comments in #876).
- The reference vocabulary keeps the terminology the human translators established.
- Fingerprints make outdated translations detectable and protect human review work from being overwritten.

## Consequences

- `docs-ai/` must be brought in sync with `docs/` by a script after every change of the English text.
- Translations stay marked "not reviewed" until native-speaking reviewers are found.
- A DeepL API account and key must be managed by iSAQB.

## Alternatives Considered

- Remove the languages (option 2 in #876). Rejected: contradicts the international orientation of iSAQB.
- Pay for human translation (option 3 in #876). Not chosen for now: costly with every release; may still be used for reviews.
- Store the translations as language tags in the existing files of `docs/`, like DE and EN. This was the first decision. Replaced by `docs-ai/`: with four more languages, every file the FLWG edits would hold six language blocks.
- Translate fresh at every release without committing the result. Rejected: human corrections and review status would be lost.

## Related Decisions

- none

## Stakeholders

- iSAQB Foundation Level Working Group
- Trainers and candidates using translated curricula

## References

- Issue #876: https://github.com/isaqb-org/curriculum-foundation/issues/876
