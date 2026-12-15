# JigyasaPath | जिज्ञासापथ

**Learn in your language. Explore without limits.**

आपल्या भाषेत शिका, जिज्ञासेला नवी दिशा द्या.

अपनी भाषा में सीखें, जिज्ञासा को नई दिशा दें।

JigyasaPath is a vernacular STEM tutor for Maharashtra State Board learners. The initial proof of concept targets Standard 9 mathematics and science in Marathi and Hindi, with English technical vocabulary as a bridge. It combines structured learning, objective practice, revision, interactive experiments and eventually curriculum-grounded AI assistance.

[Project website](https://jigyasapath.org/) · [Roadmap](ROADMAP.md) · [Architecture](ARCHITECTURE.md) · [Quality gates](docs/QUALITY_GATES.md) · [SonarQube Cloud](https://sonarcloud.io/project/overview?id=piyushdaiya_jigyasapath)

## Project status

Development / proof of concept; not an educational release. This source contains the R3 React/FastAPI/Worker candidate, evolved from the locally tested R2 application. Local functional tests, build, browser checks and a Cloudflare dry-run passed; visual fidelity remains under correction. The R3 candidate adds a deterministic offline learning demonstration; see [implementation scope](docs/R3_IMPLEMENTATION.md). Live AI, speech, authorized curriculum retrieval, production hosting and educator validation are pending.

## Intended experience

- Learn: structured lessons, worked examples, objectives and textbook references.
- Ask: Marathi/Hindi conversational explanations and progressive guidance.
- Practice and revise: deterministic scoring, flashcards and evidence-based recommendations.
- Explore: mathematically verified interactive STEM simulations.

The approved design combines a subject-first dashboard, conversational tutor and curriculum reader, using white surfaces and the Warli & Sahyadri Earth palette. See [design baseline](docs/DESIGN.md).

## Engineering

React + TypeScript PWA, Cloudflare Workers and static assets, Python/FastAPI tutor services, and private local inference through portable interfaces. Application development belongs exclusively to this repository. The initial hosting model is hybrid; no public access to private infrastructure is granted by this repository.

See [contributing](CONTRIBUTING.md), [security](SECURITY.md) and [reuse boundaries](docs/REUSE.md).

## Licensing and content

A source license has not yet been selected. Public visibility is not a grant of reuse rights. No textbook corpus, model weights, private configuration or student data is distributed here. Model, artwork and curriculum rights must be independently verified before release.
