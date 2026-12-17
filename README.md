# JigyasaPath | जिज्ञासापथ

**Learn in your language. Explore without limits.**

आपल्या भाषेत शिका, जिज्ञासेला नवी दिशा द्या.

अपनी भाषा में सीखें, जिज्ञासा को नई दिशा दें।

JigyasaPath is an Indian-LLM-powered educational tutor in development. Its initial proof of concept (POC) targets Maharashtra State Board Standard 9 mathematics and science in Marathi and Hindi, with English technical vocabulary as a bridge. The product hypothesis is that a curriculum-grounded Indian LLM can explain verified STEM concepts interactively in a learner's own language.

[Project website](https://jigyasapath.org/) · [POC scope and acceptance](docs/POC-SCOPE.md) · [Roadmap](ROADMAP.md) · [Architecture](ARCHITECTURE.md) · [Quality gates](docs/QUALITY_GATES.md) · [SonarQube Cloud](https://sonarcloud.io/project/overview?id=piyushdaiya_jigyasapath)

## Project status — 2026-12-17

Development POC; not an authorized educational release.

- **Merged and technically qualified:** React PWA and offline demonstration; protected deterministic STEM tutor in Marathi and Hindi; independent language-specific teacher review; student enrollment, teacher registration and administration; synthetic managed identity and secure Unix-origin readiness (R6-C).
- **Canonical engineering baseline:** [PR #11](https://github.com/piyushdaiya/jigyasapath/pull/11), merge commit [1a560567](https://github.com/piyushdaiya/jigyasapath/commit/1a560567ebe8c4774d40e1cc9223dae776edb7fd). Post-merge application and CodeQL workflows passed.
- **Core gap:** the current private STEM tutor is deterministic and reports zero model calls. The retained [Indian LLM comparison](jp/stem/benchmark/COMPARATIVE-REPORT.md) identifies Dhīr 5B Q8 as the lightweight primary POC candidate and Dhīr Thinking as challenger, not an approved educational model. Actual LLM-powered tutoring through the existing AI Gateway remains pending.
- **Deployment:** the historical public R3 demo is separately scoped. The protected hosted AI application is not activated; no new live domain, tunnel or gateway admission is authorized by the repository. Current live edge availability is not established by a source merge.
- **Educational status:** formal independent Marathi and Hindi teacher validation is deferred for synthetic POC qualification, not waived for real learners. No Board endorsement, production release, or real student-data approval is claimed.

**Active deliverable:** JP-P3 R3.2 R6-D — Indian LLM POC Restoration, Dhīr Integration through the Existing AI Gateway & Verified Bilingual Generative Tutoring. See [R6-D candidate scope](docs/JP-P3-R32-R6-D.md). Actual admitted inference and educational qualification remain pending; hosting migration follows the AI and educational gates, as defined in [ROADMAP.md](ROADMAP.md).

## Intended experience

- Learn: structured lessons, worked examples, objectives and authorized curriculum references.
- Ask: genuine LLM-generated Marathi/Hindi explanations, progressive hints and follow-up guidance; verified calculations and factual claims.
- Practice and revise: deterministic scoring, flashcards and evidence-based recommendations.
- Explore: mathematically verified interactive STEM simulations.
- Teachers: independent assigned-language review and feedback; administrators manage enrollment and roles without granting the LLM authority over assessments.

The approved design combines a subject-first dashboard, conversational tutor and curriculum reader, using white surfaces and the Warli & Sahyadri Earth palette. See the [design baseline](docs/DESIGN.md). Preserve the approved student, teacher and administrator experience unless a change is separately approved.

## Engineering and hosting direction

Cloudflare is the target application host: React PWA, protected Worker API, managed Access identity, durable application state, and the verified STEM engine. AI inference goes through the existing privately admitted AI Gateway; no duplicate gateway and no directly reachable GPU/model endpoint. The homelab is an inference/development dependency only, not a JigyasaPath application origin. The exact Cloudflare-native runtime and private binding must pass separate qualification. See [architecture](ARCHITECTURE.md).

See [contributing](CONTRIBUTING.md), [security](SECURITY.md) and [reuse boundaries](docs/REUSE.md).

## Licensing and content

A source license has not yet been selected. Public visibility is not a grant of reuse rights. No textbook corpus, model weights, private configuration or student data is distributed here. Model, artwork and curriculum rights must be independently verified before release.
