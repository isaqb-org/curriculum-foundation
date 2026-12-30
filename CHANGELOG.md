## Table of Contents
- [Trainer Notes: 2025.1 → 2027.1-RC2](#trainer-notes-20251--20271-rc2)
  - [At a Glance](#at-a-glance)
  - [Changed Learning Goals](#changed-learning-goals)
  - [New Timing](#new-timing)
  - [LG Numbers with New Meaning](#lg-numbers-with-new-meaning)
  - [New Content](#new-content)
  - [Changed Content (R1/R2)](#changed-content-r1r2)
  - [Deleted Content](#deleted-content)
  - [Still Under Discussion](#still-under-discussion)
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
  

# Trainer Notes: 2025.1 → 2027.1-RC2

A short guide for trainers and training providers to the changes that affect training material.
It compares release `2025.1-rev2` with `2027.1-RC2` and focuses on R1/R2 content.
Much has changed since `2027.1-RC1`, especially through the split into Foundation and Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)).
Wording is quoted from the EN version; DE has been changed the same way.
Purely editorial changes (typos, references, build) are not listed.
For all details, see the [full diff](https://github.com/isaqb-org/curriculum-foundation/compare/2025.1-rev2...2027.1-RC2), the [diff since RC1](https://github.com/isaqb-org/curriculum-foundation/compare/2027.1-RC1...2027.1-RC2) and the [closed issues labelled V2027](https://github.com/isaqb-org/curriculum-foundation/issues?q=is%3Aissue+is%3Aclosed+label%3AV2027).

**Upcoming: `2027.1-RC3`, planned for January 30th, 2027 at the latest.**

**This is a release candidate. Your feedback is welcome in the [issue tracker](https://github.com/isaqb-org/curriculum-foundation/issues).**

## At a Glance

* **New section 5 "Data Architecture"** (90 min including 30 min of exercises, 3 LGs) replaces the former LG 01-07 "Importance of Data and Data Models".
* **New section 6 "Use and Risks of Artificial Intelligence"** (60 min including 15 min of exercises, 3 LGs): when to use AI in architecture work, how to verify its output, and which risks it brings ([#824](https://github.com/isaqb-org/curriculum-foundation/issues/824)).
* **Architecture analysis is no longer part of Foundation.** All LGs of the former section 5 were removed; several CPSA-A modules cover analysis and evaluation ([#791](https://github.com/isaqb-org/curriculum-foundation/issues/791), [#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)).
* **Some content was taken out of Foundation and is planned for the new Intermediate Level** ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)): the role of architects among other stakeholders, Domain-Driven Design, evolutionary architecture, Liskov, "Expect errors", approaches for remote service interfaces, many patterns (e.g. Microservices), deployment and distributed systems.
* **All patterns are now in one LG** (LG 03-08). The distinction between "architectural patterns" and "design patterns" has been dropped ([#772](https://github.com/isaqb-org/curriculum-foundation/issues/772)).
* **Higher exam relevance:** Dependency Injection (R3 → R1), DRY (R3 → R2), LG 04-09 documentation frameworks such as arc42 and C4 (R3 → R2).
* **Removed without replacement:** SOLID as a block, architecture domains, global analysis, model-based design, ISO/IEC/IEEE 42010.
* **LG 04-03 (notations)** now requires participants to *read and create* UML diagrams and to *choose* a suitable notation, instead of just *knowing* the diagram types.
* **Section 7 (Examples, formerly section 6) MUST now be covered in training** ([#790](https://github.com/isaqb-org/curriculum-foundation/issues/790)). It is still not relevant for the exam.
* The "[previously LG x-y]" and "[new]" markers have been removed from all LG titles.

Overview of all LGs: 2025.1, 2027.1-RC2, and content planned for the Intermediate Level ([SVG version](./documentation/Mapping-2025-2027.svg)):

![Mapping V2025 to V2027](./documentation/Mapping-2025-2027.png)

**Interactive version:** [compare the old and new wording of every LG](https://public.isaqb.org/curriculum-foundation/release-candidate/changes-2025-2027.html), with search and filters, in English and German.

[![Interactive comparison: LG 02-05 with its wording in 2025.1 and 2027.1 side by side](./documentation/changes-2025-2027-interactive.png)](https://public.isaqb.org/curriculum-foundation/release-candidate/changes-2025-2027.html)

## Changed Learning Goals

One row per LG that was changed, moved, added or removed. The sections below give the details.
"→ Intermediate" marks content that is planned for the Intermediate Level and no longer part of Foundation.

| 2025.1 | 2027.1-RC2 | R-level | Change |
|:--|:--|:--|:--|
| 01-05 Other architectural domains | — | R3 | **Removed** |
| 01-06 Role of architects and other stakeholders | — | R1 | **Removed** → Intermediate |
| 01-07 Data and data models | 05-01 to 05-03 | R2 | **Replaced** by the new section 5 |
| 02-05 Explicit statements | 02-05 | R1 → R1, R2 | **Extended:** write explicit specifications (R2), explain what makes them good (R1) |
| 03-03 Approaches and heuristics | 03-03 | R1, R3 → R1 | **Reduced:** Domain-Driven Design and evolutionary architecture (R3) → Intermediate; global analysis and model-based design (R3) removed |
| 03-04 Design principles | 03-04 | R1-R3 | **Reduced:** Liskov (R3) and "Expect errors" (R2, R3) → Intermediate; SOLID as a block (R3) removed. **DRY is now R2** (was R3) |
| 03-06 Dependencies | 03-06 | R1 | **Reduced:** possibilities to reduce coupling (R1) removed; "incoming and outgoing dependencies" replaces "efferent and afferent coupling" |
| 03-07 Interfaces | 03-07 | R1-R3 | **Reduced:** implementation approaches for remote service interfaces (R3) → Intermediate |
| 03-08 Architectural patterns | 03-08 Patterns | R1, R3 | **Changed:** Dependency Injection, Adapter and Facade are now R1 (were R3); **Microservices (R1)** and most R3 patterns → Intermediate |
| 03-09 Design patterns | 03-08 Patterns | R3 → R1, R3 | **Merged** into 03-08; Proxy → Intermediate |
| 03-10 Cross-cutting concerns | 03-09 | R1 | **Renumbered** |
| 03-11 Software deployment | — | R3 | **Removed** → Intermediate |
| 03-12 Distributed systems | — | R3 | **Removed** → Intermediate |
| — | 03-10 Business perspective | R3 | **New** |
| 04-02 Describe and communicate architectures | 04-02 | R1-R3 | **Reduced:** harmonizing contributions from several authors (R1) removed; formality and formal reviews (R3) removed |
| 04-03 Notations | 04-03 | R2-R3 | **Changed:** read and create UML diagrams, choose and justify a notation, quality criteria for diagrams (all R2) |
| 04-05 Architectural views | 04-05 | R1 | **Extended:** technical details in the building block view; examples of additional views (R3) removed |
| 04-09 Resources and tools | 04-09 | R3 → R2 | **Higher level:** arc42 and C4 are now R2; ISO/IEC/IEEE 42010 removed |
| 05-01 Reasons for architecture analysis | — | R1 | **Removed** |
| 05-02 Analyzing qualities | — | R1, R3 | **Removed** |
| 05-03 Conformance to decisions | — | R2 | **Removed** |
| — | 05-01 Data models | R1-R3 | **New** |
| — | 05-02 Storage models and databases | R2, R3 | **New** |
| — | 05-03 Data access and evolution | R2, R3 | **New** |
| — | 06-01 Deciding on the use of AI | R1, R2 | **New** |
| — | 06-02 Verification of AI-generated artifacts | R1, R2 | **New** |
| — | 06-03 Risks and externalities of AI | R2, R3 | **New** |
| 06-01 Requirements, constraints, solutions | 07-01 | R3 | **Renumbered** |
| 06-02 Technical implementation of a solution | 07-02 | R3 | **Renumbered** |

All other LGs are unchanged, except for typos, cross-references and terminology: 01-01 to 01-04, 02-01 to 02-04, 03-01, 03-02, 03-05, 04-01, 04-04 and 04-06 to 04-08.

## New Timing

The recommended duration remains 1080 minutes (18 hours): three days of four 90-minute sessions each.
Exercises now take up 390 instead of 270 minutes ([#881](https://github.com/isaqb-org/curriculum-foundation/issues/881)).
All times are in minutes, shown as total (teaching + exercises).

| Section in 2027.1-RC2 | 2025.1 | 2027.1-RC2 | Change | Why |
|:--|--:|--:|--:|:--|
| 1. Basic Concepts | 120 (120 + 0) | 90 (75 + 15) | −30 | Data and data models moved to the new section 5. |
| 2. Requirements and Constraints | 180 (90 + 90) | 180 (90 + 90) | 0 | Unchanged. |
| 3. Design and Development | 360 (270 + 90) | 360 (210 + 150) | 0 | Reduced scope ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)) frees 60 minutes of teaching for practice, e.g. a second design iteration after feedback. |
| 4. Specification and Communication | 240 (180 + 60) | 240 (150 + 90) | 0 | 30 minutes shifted from teaching to exercises, as LG 04-03 now asks participants to read and create UML diagrams. |
| 5. Data Architecture | — | 90 (60 + 30) | +90 | New section, with time for modeling practice. |
| 6. Use and Risks of Artificial Intelligence | — | 60 (45 + 15) | +60 | New section, with a short exercise. |
| 7. Examples (formerly section 6) | 90 (90 + 0) | 60 (60 + 0) | −30 | Now mandatory in training; 60 minutes allow for one worked example. |
| Analysis and Assessment (formerly section 5) | 90 (60 + 30) | — | −90 | Section removed; several CPSA-A modules cover analysis and evaluation ([#791](https://github.com/isaqb-org/curriculum-foundation/issues/791), [#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| **Total** | **1080 (810 + 270)** | **1080 (690 + 390)** | **0** | |

These times are recommendations.
Training providers must plan separately for breaks, discussions beyond the curriculum and buffer time ([#779](https://github.com/isaqb-org/curriculum-foundation/issues/779)).

## LG Numbers with New Meaning

Please check the LG references in your slides and exercises:

| LG | 2025.1 | 2027.1-RC2 |
|:--|:--|:--|
| 03-08 | Important **Architectural** Patterns (R1, R3) | Important Patterns (R1, R3), including the former LG 03-09 |
| 03-09 | Important Design Patterns (R3) | Identify, Design and Implement Cross-Cutting Concerns (R1), formerly LG 03-10 |
| 03-10 | Identify, Design and Implement Cross-Cutting Concerns (R1) | Use of business perspective (R3) |
| 05-01 | Know Reasons for Architecture Analysis (R1) | Design Data Models (R1-R3) |
| 05-02 | Analyze the Qualities of a Software System (R1, R3) | Select Storage Models and Database Systems (R2, R3) |
| 05-03 | Evaluate Conformance to Architectural Decisions (R2) | Data Access and Data Evolution (R2, R3) |
| 06-01 | Know the Relation between Requirements, Constraints, and Solutions (R3) | Deciding on the Use of AI in Architecture Work (R1, R2). The former LG 06-01 is now LG 07-01 |
| 06-02 | Understand the technical implementation of a solution (R3) | Verification of AI-generated Artifacts (R1, R2). The former LG 06-02 is now LG 07-02 |

## New Content

**Section 5: Data Architecture.** Introduces the fundamentals of data architecture: basic elements of conceptual data modeling, with an overview of storage models, data access, data exchange, and data evolution. Designing the complete data architecture of a system is beyond its scope.
It replaces LG 01-07 (R2), "Importance of Data and Data Models", and covers the topic in more depth.
Only the basic elements of data models are R1.

| LG | Content |
|:--|:--|
| 05-01 (R1-R3) | Apply the basic elements of conceptual data models: entities, attributes, relationships, value objects (R1). Describe entity-relationship models and map them to a relational schema (R2). Model data as products and sums (R2). **Make illegal states unrepresentable** (R2, [#767](https://github.com/isaqb-org/curriculum-foundation/issues/767)). Tell validation from plausibility checks, represent sums in tables and JSON, compare transport formats (R3). |
| 05-02 (R2, R3) | Describe the fundamental storage models, compare them and select suitable ones based on requirements (R2). Compare schema-on-write and schema-on-read; explain polyglot persistence (R3). |
| 05-03 (R2, R3) | Describe the mapping between code and stored data, and explain the impedance mismatch (R2). Describe schema and data migration, and keep stored data and transport formats compatible (R2). Describe object-relational mappers and their pitfalls (R3). |

**Section 6: Use and Risks of Artificial Intelligence** ([#824](https://github.com/isaqb-org/curriculum-foundation/issues/824)). The section sets the foundations only. Advanced Level modules AGENTA (AI-assisted architecture) and SWARC4AI (architecture of AI-based systems) cover these topics in depth.

| LG | Content |
|:--|:--|
| 06-01 (R1, R2) | Decide, based on stated criteria, whether and how to use AI for a task, and justify this as an architectural decision (R2). Explain why delegating tasks to AI agents amplifies the consequences of implicit assumptions (R1). |
| 06-02 (R1, R2) | Responsibility for decisions and artifacts stays with humans (R1). Verifying AI output must be part of the development process (R1). Name verification approaches: review, tests/CI, static analysis, type systems, scenario-based and formal methods (R2). Explain the risks of delegating review and verification to an LLM (R2). |
| 06-03 (R2, R3) | Name the risks of AI use: IP/legal, disclosure of code or data to model providers, prompt injection, loss of skills, dependence on providers and models (R2). Describe the societal externalities: energy/CO₂, labor market, open-source ecosystems, model bias, political destabilization (R3). This LG is a deliberate exception to ADR 011, see [ADR 016](documentation/decisions/016-ai-externalities-exception-to-011.md). |

**Other new content:**

| LG | Content |
|:--|:--|
| 02-05 | *Write explicit specifications of requirements, constraints, edge cases, forbidden actions, and escalation paths, and treat this as an architectural responsibility* (R2). *Explain why good specifications contain unambiguous, general descriptions of the desired behavior, not merely examples* (R1). |
| 03-08 | Advantages and disadvantages of patterns; how to decide which patterns to use in the architecture ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)) |
| 03-10 | *Use of business perspective* (R3): business objectives, external actors, business components, relationships and events ([#797](https://github.com/isaqb-org/curriculum-foundation/issues/797)) |
| 04-05 | The building block view now names technology stacks, internal interfaces (channels, protocols, message formats) and authentication mechanisms ([#797](https://github.com/isaqb-org/curriculum-foundation/issues/797)) |
| 04-03 | New R2 items: choose and justify a notation for given stakeholder concerns; justify when text or tables are better than a diagram; quality criteria for diagrams (purpose, legend, level of abstraction, consistency with the text). See the next section for details. |

## Changed Content (R1/R2)

| LG | 2025.1-rev2 | 2027.1-RC2 |
|:--|:--|:--|
| 02-05 | *Prefer Explicit Statements over Implicit Assumptions* (R1). Participants "know that implicit assumptions can lead to misunderstandings" | Now (R1, R2). Participants "can explain why implicit assumptions can lead to misunderstandings" (R1), plus the new items above |
| 03-03 | "name, explain, and use **fundamental approaches of** architecture development" | "name, explain, and use **approaches that support** architecture development" |
| 03-03 | "**view-based architecture development**" (R1) | "**architectural views**" (R1). This is no longer presented as a fixed method ([#784](https://github.com/isaqb-org/curriculum-foundation/issues/784)) |
| 03-04 | Complexity reduction (R3), including DRY | Complexity reduction (R2-R3): **DRY is now R2** ([#836](https://github.com/isaqb-org/curriculum-foundation/issues/836)), KISS/YAGNI/CUPID stay R3 |
| 03-06 | "**efferent and afferent coupling**" | "**incoming and outgoing dependencies**" ([#775](https://github.com/isaqb-org/curriculum-foundation/issues/775)) |
| 03-06, 03-08 | Dependency Injection **(R3)**, in both LGs | Dependency Injection **(R1)**, now only in LG 03-08 ([#801](https://github.com/isaqb-org/curriculum-foundation/issues/801), [#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)) |
| 03-08 | "Describe, Explain and Apply Important **Architectural** Patterns". R1: Layers, Pipes and Filters, Microservices. Dependency Injection was in the R3 list | "Describe, Explain and Apply Important Patterns". R1: Layers, Pipes and Filters, **Dependency Injection**, **Adapter**, **Facade**. The R3 list now contains only former design patterns: Combinator, Interpreter, Observer, Template Method/Strategy, Visitor. GoF has been added as a source ([#772](https://github.com/isaqb-org/curriculum-foundation/issues/772), [#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)) |
| 04-02 | Participants "know (R1) the benefits of template-based documentation" and "know that various properties of documentation depend on …" | Participants "can (R1) **explain** the benefits of template-based documentation" and "**describe how** various properties of documentation depend on …" |
| 04-02 | "measures to support the consistency of written and verbal communication, and balance one against the other" | "measures that keep verbal and written communication aligned with one another and appropriately balanced" ([#793](https://github.com/isaqb-org/curriculum-foundation/issues/793)) |
| 04-02 | Situational adjustment (R3) of 5 characteristics: amount/detail, format, accessibility, formality, formal reviews/sign-off | One sentence: "adapt the scope, detail, format, and accessibility of documentation to the situation" (R3) ([#794](https://github.com/isaqb-org/curriculum-foundation/issues/794)) |
| 04-03 | "**know** at least the following UML diagrams": class, package, component (R2), composite structure (R3), deployment (R2), sequence/activity (R2), state (R3) | "are able to **read** … and to **create** them for simple systems (R2)": package/component/class (building block and context view), sequence/activity (runtime view), deployment (deployment view). State and composite structure diagrams are now in the R3 overview list ([#795](https://github.com/isaqb-org/curriculum-foundation/issues/795)) |
| 04-03 | "know alternative notations to UML" (R3): ArchiMate, SysML, C4, ERD, flow charts, numbered lists, BPMN | "know further notations at an overview level and … relate them to their primary intended use" (R3). Numbered lists now appear under the R2 item on text and tables |
| 04-05 | Additional views "such as functional safety, information view, operational view or user-interface view" (R3) | The examples have been removed: "Additional views might be used as needed …" (R3) |
| 04-09 | *Know Additional Resources and Tools for Documentation* **(R3)**: ISO/IEC/IEEE 42010, arc42, C4 | **(R2)**: arc42, C4. ISO 42010 has been removed ([#798](https://github.com/isaqb-org/curriculum-foundation/issues/798)) |

**Terminology** (in all sections):
* "architectural pattern" / "design pattern" are now simply "pattern" (DE: "Architekturmuster"/"Entwurfsmuster" → "Muster").
* DE: "Trennung von Verantwortlichkeiten" → "Trennung von Belangen" (Separation of Concerns). "Layer" → "Schichten (Layers)".

## Deleted Content

"Moved to Intermediate" means planned for the Intermediate Level, which has not been published yet.

| Former LG / item | Level | Note |
|:--|:--|:--|
| LG 01-05 Distinction from other architectural domains | R3 | [#787](https://github.com/isaqb-org/curriculum-foundation/issues/787). |
| LG 01-06 Relate the Role of Software Architects to Other Stakeholders | R1 | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 01-07 Importance of Data and Data Models | R2 | Replaced by the new section 5. The impact of data on security, scalability, reliability and performance is no longer a separate item. |
| in 03-03 Domain-Driven Design, Evolutionary Architecture | R3 | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 03-03 Global analysis, model-based design | R3 | [#799](https://github.com/isaqb-org/curriculum-foundation/issues/799), [#800](https://github.com/isaqb-org/curriculum-foundation/issues/800) |
| in 03-04 Liskov, Expect Errors | R2, R3 | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 03-04 SOLID principles as a block | R3 | [#859](https://github.com/isaqb-org/curriculum-foundation/issues/859). The Open/closed and Dependency inversion principles (R1, Modularization) remain. |
| in 03-06 possibilities to reduce or eliminate coupling: patterns, fundamental design principles, externalization of dependencies | R1, R3 | [#862](https://github.com/isaqb-org/curriculum-foundation/issues/862). Dependency Injection is now R1 in LG 03-08. |
| in 03-07 implementation approaches for remote service interfaces | R3 | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| in 03-08 Microservices | **R1** | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| in 03-08 Blackboard, Broker, CQRS, Event sourcing, integration and messaging patterns, RPC, MVC/MVVM/MVU/PAC, Plugin, Ports and Adapters, SOA; in the former 03-09 Proxy | R3 | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 03-08 "that there are different categories of patterns" | R3 | follows from merging the pattern LGs |
| LG 03-11 Know Fundamental Principles of Software Deployment | R3 | Moved to Intermediate ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 03-12 Challenges of distributed systems | R3 | Moved to Intermediate ([#828](https://github.com/isaqb-org/curriculum-foundation/issues/828), [#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 04-02 "consolidate and harmonise the style and content of contributions from different groups of authors" | **R1** | [#792](https://github.com/isaqb-org/curriculum-foundation/issues/792) |
| LG 04-02 formality of documentation, formal reviews and sign-off processes | R3 | [#794](https://github.com/isaqb-org/curriculum-foundation/issues/794) |
| LG 05-01 Know Reasons for Architecture Analysis | **R1** | Was LG 03-09 in RC1, then removed ([#862](https://github.com/isaqb-org/curriculum-foundation/issues/862)). |
| LG 05-02 Analyze the qualities of a software system: analysis methods (acceptance tests, run-time measurement, scenario-based analysis, metrics, ATAM, …) and sources of information for quality analysis | **R1**, R3 | [#791](https://github.com/isaqb-org/curriculum-foundation/issues/791). Static analysis now appears only as a verification approach in LG 06-02 (AI). |
| LG 05-03 Evaluate conformance to architectural decisions | **R2** | [#791](https://github.com/isaqb-org/curriculum-foundation/issues/791) |
| ISO/IEC/IEEE 42010 (LG 04-09, references of LG 01-01) | R3 | [#798](https://github.com/isaqb-org/curriculum-foundation/issues/798) |

## Still Under Discussion

* Wording and levels of data modeling in section 5 ([#774](https://github.com/isaqb-org/curriculum-foundation/issues/774), [#768](https://github.com/isaqb-org/curriculum-foundation/issues/768)).
* Open topics that may affect the final 2027.1 release include agent terminology aligned with AGENTA ([#867](https://github.com/isaqb-org/curriculum-foundation/issues/867)) and reorganizing section 4 ([#814](https://github.com/isaqb-org/curriculum-foundation/issues/814)).
* Future LG wording will follow the new [list of operators](documentation/didactics/operators-learning-goals.md) (verbs such as *name*, *explain*, *assess*), see [#850](https://github.com/isaqb-org/curriculum-foundation/issues/850).

---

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

> Correction: the "Expect errors" principle (LG 03-04) was not removed, as an earlier version of this list claimed. Its relevance was lowered from R1-R2 to R2-R3.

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

