# Design: Translations on the Curriculum Website

Status: approved, implementation plan in issue #877. Branch: `website-translations-page`, based on `2025.1-rev3-translations`.

## Intent

From January 2027, isaqb.org only links to public.isaqb.org/curriculum-foundation. Readers must see which versions the Foundation Level Working Group (FLWG) maintains, and what each translation really is. Today the ES, IT and PT PDFs listed under 2025.1 are human translations of 2021.1.

## Goals

- Remove the 2023.1 section. The link to older releases on GitHub stays.
- Separate DE/EN from the translations.
- Add a very short page "On Our Translations".
- Publish the reference vocabularies, one page per language.
- Go live now, as release `2025.1-rev3`.

## Non-goals

- Translating with DeepL. ES, PT and IT follow later, each in its own step.
- Creating the IT vocabulary (`en-it.csv`). It comes with the IT translation.
- Changing the DE or EN curriculum text.

Must not happen: a translation labelled as something it is not, or the 2027.1-RC1 pages disappearing.

## Approaches

| Question | Chosen | Not chosen |
|---|---|---|
| Vocabularies | separate pages: own update cycle, clearly not normative | addendum to the curricula: adds many pages and makes AI-proposed terms look official |
| Extra pages | AsciiDoc pages plus a small addition to `build.gradle`: same look as the index | links to GitHub: no build work, but readers leave the site and see internal notes |
| Timing | now, with honest labels | wait for DeepL: the mislabelled PDFs stay online |

## Design

### Index page (`docs/index.adoc`)

Under "Version 2025.1", two tables:

1. "Maintained by the Foundation Level Working Group": German and English, HTML and PDF.
2. "Translations", with a link to "On Our Translations":

| Language | Based on | Translated by | PDF | Vocabulary |
|---|---|---|---|---|
| Spanish | 2025.1 | human translators | PDF | EN-ES |
| Italian | 2025.1 | human translators | PDF | - |
| Portuguese (Brazil) | 2021.1 (outdated) | human translators | PDF | EN-PT |

When an AI-supported version is released, its row changes to "2025.1" and "AI-supported (DeepL)".

### PDFs (`docs-ext/`)

- ES and IT: replaced by the human 2025.1 translations from `documentation/translation/sources/`.
- PT: unchanged (2021.1). There is no newer one.

### Page "On Our Translations" (`docs/translations.adoc`)

Proposed text:

> The Foundation Level Working Group maintains the German and English versions of this curriculum. Only these two are authoritative. In case of doubt, they take precedence over any translation.
>
> The translations currently available were made by human translators. We are preparing AI-supported translations, which will replace them step by step:
>
> 1. We collect the established terms from earlier human translations in a vocabulary for each language.
> 2. DeepL translates the English text, using this vocabulary.
> 3. Scripts check the result, for example for correct terms and for sections that are out of date.
> 4. Native speakers can review and correct the text. Reviewed text is never overwritten automatically.
>
> Every AI-supported translation is clearly marked as such.
>
> Found a mistake, or would you like to review? Please open an issue on GitHub.

Below the text: links to the vocabularies and to the full translation concept.

### Vocabulary pages (`docs/vocabulary-es.adoc`, `docs/vocabulary-pt.adoc`)

- Three columns: English, translation, status (human, AI-proposed, reviewed), plus a CSV download with the same columns.
- A short introduction says that the vocabulary is a translation aid, not part of the curriculum.
- The `note` and `source` columns are not published.
- A script generates the CSVs from `documentation/translation/vocabulary/en-*.csv`, and the pages include them as tables. The CSVs are committed. A test fails if they are out of date.

### Build and release

- The branch's root `build.gradle` adds the new pages to the HTML tasks and copies the CSVs to `build/`. The `gradle-tools` submodule stays unchanged.
- The branch's `build_main.yml` calls the shared `build.yml` directly, with the same settings plus `deploy-keep-files: true`. This keeps `/release-candidate/`. Files dropped in later releases then also stay online until someone removes them.
- Pushing the tag `2025.1-rev3` publishes the site. An FLWG maintainer does this, not the implementation.

### `main`

- `docs/index.adoc` and `docs/translations.adoc` get the same content.
- `build_main.yml` gets the same `deploy-keep-files` setting.
- The builder image renders only the index and the curriculum. `curriculum-builder` needs an option for extra pages before 2027.1 is released. This is a separate change in that repository.

## Checks

- Local build of the branch: all pages exist, every relative link resolves, and the 2023.1 section is gone.
- ES and IT PDFs in `docs-ext/` are identical to the archived 2025.1 files.
- No internal notes appear in the published vocabulary pages or CSVs.
- After the release: the index, the sub-pages and `/release-candidate/` are reachable.

## Left to the builder

Names of the script and test, table widths, and the exact wording of the vocabulary introduction.
