## Table of Contents
- [Changes in 2025.1-rev4](#changes-in-20251-rev4)
  - [Translations](#translations)
  - [Website](#website)
- [Changes in 2025.1-rev3](#changes-in-20251-rev3)
  - [Curriculum Text](#curriculum-text)
  - [Translations](#translations-1)
  - [Website](#website-1)
- [Changes in 2025.1](#changes-in-20251)
  - [Very Short Summary](#very-short-summary)
  - [Summary](#summary)
  - [Detailed Change History](#detailed-change-history)


>#### Abbreviations used below:
>
> * LG: Learning goal
> * LGI: Learning goal item (_bullet item_ within LG)
> * RC: Release candidate
  

# Changes in 2025.1-rev4

The baseline for the following comparison is `2025.1-rev3`.
The German and English texts have not changed. Learning goals and exam relevance are the same. Training material does not need to be adjusted.

## Translations

| Language | 2025.1-rev3 | From 2025.1-rev4 |
|:----|:----|:----|
| Spanish | human translation | human translation, and next to it an AI-supported translation |
| Italian | human translation | human translation, and next to it an AI-supported translation |
| Portuguese (Brazil) | AI-supported translation | unchanged |
| Chinese (simplified) | none | AI-supported translation |

* The AI-supported translations were made with DeepL and a vocabulary taken from our earlier human translations ([#876](https://github.com/isaqb-org/curriculum-foundation/issues/876)). They are marked as AI-supported and have not been reviewed by native speakers. In case of doubt, the German and English versions take precedence.
* The Chinese vocabulary comes from the human translation of 2023.1.
* File names: `curriculum-foundation-es.pdf` and `curriculum-foundation-it.pdf` remain the human translations. The AI-supported ones are `curriculum-foundation-es-ai.pdf` and `curriculum-foundation-it-ai.pdf`. Portuguese and Chinese have no human translation of 2025.1: `curriculum-foundation-pt.pdf` and `curriculum-foundation-zh.pdf` are AI-supported.

## Website

These changes concern [public.isaqb.org/curriculum-foundation](https://public.isaqb.org/curriculum-foundation/):

* The download page lists the new translations. Below the German and English downloads, three lines say what revisions 3 and 4 change.
* New page with the English-Chinese vocabulary.

# Changes in 2025.1-rev3

The baseline for the following comparison is `2025.1-rev2`.
Learning goals and exam relevance have not changed. Training material does not need to be adjusted.

## Curriculum Text

* LG 03-09 (EN only): "Software can describe ..." corrected to "Software architects can describe ..." ([#878](https://github.com/isaqb-org/curriculum-foundation/issues/878)). The German text was already correct.

## Translations

The Spanish, Italian and Portuguese PDFs published with 2025.1 were in fact translations of 2021.1 ([#877](https://github.com/isaqb-org/curriculum-foundation/issues/877)).

| Language | Up to 2025.1-rev2 | From 2025.1-rev3 |
|:----|:----|:----|
| Spanish | translation of 2021.1 | translation of 2025.1 |
| Italian | translation of 2021.1 | translation of 2025.1 |
| Portuguese (Brazil) | translation of 2021.1 | AI-supported translation of 2025.1 |

* The Spanish and Italian translations were made by human translators. In case of doubt, the German and English versions take precedence.
* The Portuguese translation was made with DeepL and a vocabulary taken from our earlier human translation ([#876](https://github.com/isaqb-org/curriculum-foundation/issues/876)). It is marked as AI-supported and has not been reviewed by native speakers.
* Drafts of AI-supported translations into Spanish and Italian are in the folder `docs-ai/`. They are not among the published PDFs.

## Website

These changes concern [public.isaqb.org/curriculum-foundation](https://public.isaqb.org/curriculum-foundation/):

* The German and English versions, maintained by the Foundation Level Working Group, are listed separately from the translations. For each translation, the page shows which version it is based on.
* New page "On Our Translations".
* New vocabularies English-Spanish, English-Italian and English-Portuguese, also as CSV. They are an aid for translators and not part of the curriculum.
* The section on version 2023.1, which was valid until March 31, 2025, has been removed. Older versions remain available on the [GitHub Releases page](https://github.com/isaqb-org/curriculum-foundation/releases).


# Changes in 2025.1

The baseline for the following comparison is the latest release of 2023.1

The list of fixed/resolved issues can be found in the [Kanban board](https://github.com/orgs/isaqb-org/projects/7/views/1) on GitHub.
For 2025.1, we have resolved more than 60 issues, comments and problems in both the English (EN) and German (DE) version.

## Very Short Summary

* The structure of the curriculum has been aligned with the architectural tasks (clarify requirements, design the system, communicate, evaluate/analyze)
* As a consequence, many learning goals have been moved.
* Examination-relevant content largely remained unchanged.
* Many LGs got new numbers, but the old numbers are kept in the title to facilitate migration.   

## Summary

The new version is structured along the fundamental activities and responsibilities of software architecture as a role, preceeded by some basic concepts:

| Section | Content |
|:----|-------|
| 1| Basic concepts |
| 2 | Clarifying stakeholder requirements and constraints|
| 3|  Designing and developing software architectures, taking structural and conceptual decisions|
| 4|  Communicating and documenting the architecture for various stakeholders|
| 5|  Analyzing and assessing software architectures|
| 6| Examples of software architectures |


####  The following topics have been removed:

* Software Lifecycle
* Differentiate types of IT systems
* Expect-errors principle

#### The following topics are new in V2025:

* Data models
* Stakeholder concerns + interviews
* Static and dynamic coupling
* Efferent and afferent coupling
* SysML, C4
* Deal with unexpected situations
* Reasons for architecture analysis
* Evaluate conformance to architectural decisions

The mapping of V2023 to V2025 is provided in graphical format for your convenience:

![Mapping V2023 to V2025](./documentation/Mapping-2023-2025.drawio.png)


## Detailed Change History

In case you are curious, take a look at the [change history](https://github.com/isaqb-org/curriculum-foundation/activity). 
Work relevant for 2025.1 has begun October 2023, and is documented by detailed commits to the repository.

>Count commits across all branches:
>`git rev-list --all --count --since="23 October 2023"`

![Commits since last version](https://img.shields.io/github/commits-since/isaqb-org/curriculum-foundation/2023.1-rev3.svg)

