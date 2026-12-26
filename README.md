# JigyasaPath | जिज्ञासापथ

**Learn in your language. Explore without limits.**

आपल्या भाषेत शिका, जिज्ञासेला नवी दिशा द्या.

अपनी भाषा में सीखें, जिज्ञासा को नई दिशा दें।

JigyasaPath is an Indian-LLM-powered educational tutor in development. Its initial proof of concept (POC) targets Maharashtra State Board Standard 9 mathematics and science in Marathi and Hindi, with English technical vocabulary as a bridge. The product hypothesis is that a curriculum-grounded Indian LLM can explain verified STEM concepts interactively in a learner's own language.

[Project website](https://jigyasapath.org/) · [POC scope and acceptance](docs/POC-SCOPE.md) · [Roadmap](ROADMAP.md) · [Architecture](ARCHITECTURE.md) · [Quality gates](docs/QUALITY_GATES.md) · [SonarQube Cloud](https://sonarcloud.io/project/overview?id=piyushdaiya_jigyasapath)

## Project status — 2026-12-26

**Public demonstration ready; development paused for showcase feedback.** This is a development POC, not an authorized educational release or a live bilingual AI tutor.

- **Try the [public PWA](https://demo.jigyasapath.org/).** Demonstrate the Marathi/Hindi interface, original sample Standard 9 STEM content, guided offline tutor, linear-equation example, interactive force/mass experiment, practice, revision, planner and local progress. Prepared demonstrations are not live AI responses.
- **Showcase kit:** presentation, guide and narrated screenshot walkthrough prepared for feedback on 2026-12-25. See [public showcase and private AI research status](docs/POC-SHOWCASE.md).
- **Merged engineering baseline:** [PR #14](https://github.com/piyushdaiya/jigyasapath/pull/14), merge [ca338ef3](https://github.com/piyushdaiya/jigyasapath/commit/ca338ef3424ec4000f3b76736f19ac3aeddebf02). Reviewed paired runtime-pin alignment and an exact raster exception; local qualification and post-merge application quality and CodeQL passed. The deterministic STEM, enrollment, teacher and administration foundations are retained.
- **Private Indian-LLM research:** Dhīr 5B Q8 remains the selected conditional candidate. The final isolated schema-constrained Marathi trial received HTTP 200 and generated a structured draft, but the exact math verifier rejected an invalid operation. No verified generated answer was released; the Hindi trial was not attempted. Cleanup and rollback were verified. This is a HOLD for bilingual verified generation, not a completed AI tutor.
- **No live JigyasaPath production admission:** the public demonstration does not call the private model. The dedicated Gateway admission, protected hosted AI application and formal independent educator evaluation remain pending; no real learner data or Board endorsement is claimed.

**Next step: gather feedback on the public showcase.** On owner-approved resumption, address the smallest evidence-backed remaining R6-D gap (verified model-generated algebraic steps in both languages and dedicated Gateway admission), then follow [ROADMAP.md](ROADMAP.md). Do not restart infrastructure qualification or change the public hosting path merely to present the showcase.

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
