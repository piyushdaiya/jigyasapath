# Architecture

## Target and current-state boundary

JigyasaPath is an independently deployable educational application. The product definition and ordered milestones are in [POC scope](docs/POC-SCOPE.md) and [Roadmap](ROADMAP.md). The target is a **Cloudflare-hosted application using the existing private AI Gateway for inference**. Do not place a JigyasaPath application origin on a homelab host or create another inference gateway.

The merged R6-C baseline is not that final architecture: React PWA and deterministic private tutor are qualified; R5/R6/R6-C Python services are local/synthetic reference implementations with SQLite, role separation and mandatory Access assertion checks. R6-C's private Unix-origin design remains a historical security/qualification reference, not deployment authorization. The protected deterministic tutor remains available as a local reference. The later R6-D source and paired runtime-pin correction were merged in PR #14, but this does not establish live model integration. The final isolated runtime returned a structured draft that the verifier rejected; no released verified answer or shared-Gateway production admission was established. The [public showcase](docs/POC-SHOWCASE.md) is intentionally offline/interactive, and development is paused for feedback. Native hosted runtime migration and actual admitted LLM integration remain pending.

## Target components (not deployed yet)

| Layer | Responsibility | Planned qualification |
|---|---|---|
| React / TypeScript / Vite PWA, Worker static assets | Approved bilingual student, teacher and administration experience | Preserve design and browser/accessibility evidence; no client-side gateway secrets |
| Cloudflare Access | Protected HTTPS and managed user admission | Exact issuer/audience, signed assertions, denial and actual browser onboarding |
| Cloudflare Worker API | Server-side access enforcement, session/RBAC, tutor routing, quotas and bounded requests | No direct browser-to-gateway path; preserve existing R6-C security controls |
| Cloudflare SQLite-backed Durable Objects (proposed persistent state) | Enrollment codes, pseudonymous accounts, role/language assignments, sessions and review records | Atomic state transitions, persistence, migration, backup/rollback and isolation; final storage design qualified in R7 |
| Verified deterministic STEM engine | Curriculum facts, calculations, correctness checks, scoring and safe fallback | Reuse exact retained solver and regression bank; Cloudflare runtime compatibility must be tested |
| Dedicated JigyasaPath provider adapter | Existing AI Gateway application/task identity and approved model call | R6-D actual Dhīr 5B Q8 call, signed admission, no silent paid/external model fallback |
| Existing private AI Gateway and inference runtime | Managed routing, local inference, model identity, quotas, timeout and resource admission | Reuse existing gateway on an owner-approved OptiPlex and model runtime on the existing GPU host; live location/model binding must be verified, not hardcoded |
| Curriculum grounding | Versioned authorized content, references, and verified context for explanations | No unlicensed textbook ingestion; broader retrieval deferred until rights and usefulness are established |

The Python Worker or equivalent Cloudflare-native runtime for the verified STEM engine is a candidate to validate in R7. Do not presume conventional Python TCP/Unix listeners or local-file SQLite persistence work unchanged in Workers. Cloudflare's SQLite-backed durable storage API and Python Worker runtime are separate compatibility targets.

## Intended trust and data flow

    Browser / PWA
        | HTTPS / Access for protected application
    Cloudflare Worker
        |-- durable application state (server-side authorization)
        |-- verified STEM solver / curriculum context
        |-- dedicated private service binding --> existing AI Gateway
                                                   |
                                                   +--> admitted local Dhīr runtime

No application server is required on the homelab. The only planned private infrastructure dependency is the existing AI Gateway and its admitted inference runtime for AI requests. Core enrollment, administration, review and supported deterministic fallback remain independently operational when inference is unavailable. That fallback is a useful safety feature, **not proof of the LLM POC**.

Prefer a narrow Cloudflare Workers VPC Service binding to the existing gateway if compatible and explicitly approved; beta/runtime support needs actual qualification. An independently reviewed private service-identity alternative may be proposed if unavailable. Do not bind an entire private network, expose a public gateway endpoint, forward traffic to arbitrary caller-supplied destinations, or change Tailscale/firewall policy without explicit authorization. No direct access to Ollama, GPU services, knowledge stores, home infrastructure or credentials from a browser.

The Worker authenticates users; JigyasaPath assigns application roles and language. Admission is not authorization. Session identities must be bound to the signed provider subject and expected role; revoke sessions on applicable lifecycle changes. Model output has no authority to mutate accounts, assessments or curriculum. Gateway receives only minimized bounded question/context and non-identifying service metadata, not student identity, Access assertions, cookies or credentials. Preserve no-store semantics, explicit timeout, failure/refusal reporting and per-application scope. Existing gateway client isolation and other workloads must remain intact.

## Educational answer pipeline

1. Classify the Marathi/Hindi question and assess supported scope.
2. Ground on authorized curriculum facts and verified numerical results, independently of the model.
3. Request a genuine model-generated explanation, progressive hint or feedback via the dedicated gateway adapter.
4. Validate numerical facts, grounded claims, language, instruction safety and response shape; reject unsupported or unverifiable drafts and expose the appropriate fallback/refusal state.
5. Record route and model-call outcomes as privacy-safe evidence. Distinguish released verified generation, deterministic fallback, refusal and unavailable inference. Evaluate both languages independently.

The verifier must not require exact equality to a canned response as its only acceptance criterion; a valid model-generated explanation must demonstrate useful variation without changing verified facts. Neither generation nor a deterministic solver alone establishes educational approval.

## Domain plan (proposed; no route change by this document)

| Domain | Intended use |
|---|---|
| `jigyasapath.org` | Main project website |
| `demo.jigyasapath.org` | Existing separately scoped public demonstration |
| `pilot.jigyasapath.org` | Proposed protected staging after explicit owner approval |
| `learn.jigyasapath.org` | Protected educational application following acceptance and separate cutover approval |

Read back existing Cloudflare Worker, Access and DNS resources before any future change. Current live route state is not inferred from Git. Preserve existing demo and learn behavior until separate approval; no direct public private-origin route.

## Curriculum and portability

Version board, standard, medium, subject, chapter, topic, textbook edition, content fingerprint and source locator. Keep interaction language separate from curriculum medium. Preserve historical question/reference revisions and evidence. Use original or appropriately licensed synthetic material; no actual learner identity, restricted corpus, model weights or private runtime parameters in Git. Review educational correctness, rights, privacy, retention and applicable child-data obligations before real learner participation.
