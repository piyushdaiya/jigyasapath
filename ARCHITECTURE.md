# Architecture

## Product boundary

JigyasaPath is an independently deployable education application. Its public source must not depend on personal hostnames, private addresses, credentials, hobby repositories or learner data from another product. The initial POC is hybrid Cloudflare plus private inference infrastructure.

## Intended components

| Layer | Responsibility |
|---|---|
| React / TypeScript / Vite PWA | Bilingual UI, accessible navigation, structured lessons and deterministic demo activities |
| Cloudflare Worker / static assets | Public website, demonstration responses, protected API boundary |
| Deterministic learning core | Curriculum graph, question bank, scoring, flashcards, evidence and planning |
| FastAPI tutor service | Curriculum retrieval, AI orchestration, validated STEM tools and speech interfaces |
| Inference provider adapter | Dedicated application identity, locally hosted Indian-language model candidates, no external model fallback by default |
| Knowledge plane | Authorized, versioned curriculum sources, embeddings and references |

The R2 candidate uses custom CSS and a preliminary PWA implementation. Further typography, accessible components, mathematical rendering and offline behavior are subject to implementation and qualification; do not claim a library or feature is in use until verified.

## Trust and data flow

Browser -> Cloudflare -> authenticated dedicated origin -> application-specific gateway -> inference or knowledge service. Public demo assets and deterministic sample content must remain available without private connectivity. A protected origin is disabled by default. No direct public access to Ollama, gateway, MCP, private databases or administrative endpoints. No inbound router forwarding; any future tunnel must have a reviewed, narrow service boundary and egress authorization.

Use independent credentials and data scopes. Bound input length, concurrency, processing time and model output. Do not use an LLM as the authoritative assessment scorer or allow it to mutate curriculum or records directly. Treat retrieved content and model output as untrusted; validate citations and generated drafts.

## Curriculum and portability

Version board, grade, medium, subject, chapter, topic, textbook edition, content fingerprint and source page/locator. Keep interaction language separate from curriculum medium. Preserve historical question revisions and evidence; never silently re-anchor a changed edition. Unavailable sources and insufficient evidence must have explicit states.

Use portable provider contracts and deployable service configuration; keep private runtime details outside Git. Student-identifiable data is excluded from the initial demonstration. Separate permissions, consent, retention and cross-border processing review are required before a school pilot.
