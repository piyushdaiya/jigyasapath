# Roadmap

**Effective scope alignment: 2026-12-17; status and owner-approved pause updated 2026-12-26.** The [POC scope](docs/POC-SCOPE.md) is the authoritative product objective and acceptance contract. Planning targets are not release claims. Deliver coherent working increments; no supporting platform milestone is a substitute for proving the AI tutor.

## Completed engineering foundation

| Milestone | Delivered scope | Evidence / current disposition |
|---|---|---|
| JP Foundation / JP-P1 R1–R3 | Original bilingual demo, React PWA, approved Warli design, deterministic offline Tutor, CI and hosted offline navigation corrections | [PR #1](https://github.com/piyushdaiya/jigyasapath/pull/1), [#4](https://github.com/piyushdaiya/jigyasapath/pull/4), [#5](https://github.com/piyushdaiya/jigyasapath/pull/5) merged. Public demo scope separate from current hosted AI acceptance. |
| JP-P2.1 R1–R6 | Protected synthetic pilot Worker, authentication, abuse prevention and runtime diagnostics | [PR #6](https://github.com/piyushdaiya/jigyasapath/pull/6), [#7](https://github.com/piyushdaiya/jigyasapath/pull/7), [#8](https://github.com/piyushdaiya/jigyasapath/pull/8) merged. No approval of live AI or production student traffic. |
| JP-P3 R1–R3 | Indian-LLM inference qualification, curriculum grounding, comparative benchmark and hybrid verification research | [Comparative report](jp/stem/benchmark/COMPARATIVE-REPORT.md): Dhīr Q8 primary candidate, Dhīr Thinking challenger. Accuracy gaps and near-total deterministic fallback; model selection remains conditional. |
| JP-P3 R3.1–R3.2 R2/R3 | Private STEM application, novel-question bank, independent Marathi/Hindi teacher workflow, canonical integration, security/accessibility/quality closure | Included in [PR #9](https://github.com/piyushdaiya/jigyasapath/pull/9). Current frozen private bank: 216 cases (108 per language). No LLM calls. |
| JP-P3 R3.2 R4/R5 | Owner UI review, protected POC student/teacher authentication and RBAC | PR #9 merged including R5 corrections. Formal independent teacher ratings remain deferred for synthetic scope. |
| JP-P3 R3.2 R6-B | Administration portal, managed student enrollment, independent teacher application/approval and identity management | [PR #10](https://github.com/piyushdaiya/jigyasapath/pull/10) merged. Local synthetic workflow qualified. |
| JP-P3 R3.2 R6-C | Signed Access assertions, separate source/provider-bound state, private Unix-origin readiness and security correction | [PR #11](https://github.com/piyushdaiya/jigyasapath/pull/11) merged. Main [application quality](https://github.com/piyushdaiya/jigyasapath/actions/runs/50143135206) and [CodeQL](https://github.com/piyushdaiya/jigyasapath/actions/runs/50143135240) passed. Hosted activation remains HOLD. |

R6-C is a qualified local/synthetic reference and security contract, not the intended deployed topology. The previously proposed homelab application-origin rollout is superseded; keep its evidence, but do not launch it.

## Showcase checkpoint — 2026-12-26

The public PWA and presentation kit are ready for sharing; further project development is paused at the owner's direction pending feedback. See [public showcase status](docs/POC-SHOWCASE.md). The R6-D3 R10-D1 paired source and exact runtime pin / raster evidence were qualified and [PR #14](https://github.com/piyushdaiya/jigyasapath/pull/14) was merged at `ca338ef3424ec4000f3b76736f19ac3aeddebf02`; the [application quality](https://github.com/piyushdaiya/jigyasapath/actions/runs/51214006397) and [CodeQL](https://github.com/piyushdaiya/jigyasapath/actions/runs/51214006485) main workflows passed. In the final bounded isolated Dhīr trial, the structured Marathi draft was rejected by exact algebraic verification; Hindi was not attempted. Cleanup and rollback passed. No verified bilingual answers, production admission or live educational inference are claimed.

This pause changes the immediate activity to feedback collection, not the underlying educational acceptance contract or target architecture. Resume only after the owner reviews feedback and approves a narrowly scoped plan; reuse qualified artifacts and do not repeat previous platform work absent drift or evidence of a new requirement.

## Ordered remaining milestones

| Milestone | Scope | Required exit evidence | Status |
|---|---|---|---|
| **JP-P3 R3.2 R6-D** | **Indian LLM POC Restoration, Dhīr Integration through the Existing AI Gateway & Verified Bilingual Generative Tutoring** | Verify exact model/runtime identity and applicable license; admit a dedicated JigyasaPath task through the existing gateway; show actual model calls and substantive validated Marathi and Hindi explanations through the existing student workflow. Keep solver/refusal paths, separate release-route accounting, gateway and other-client regression, security and latency evidence. | **Paused / source qualified; verified bilingual generation and live Gateway admission HOLD** |
| JP-P3 R3.2 R6-E | Bilingual generative tutoring, curriculum grounding, verification and novel-question evaluation | Fixed regression and genuinely novel cases, independent language-specific quality results, substantive model-output yield, correctness and unsupported/safety behavior; actual gateway evidence. Document limitations and residual risks. Formal independent teacher review pending unless actually performed. | Planned after R6-D |
| JP-P3 R7 | Cloudflare-native application hosting and persistent managed identity | Build/qualify the Worker/PWA, durable application state and verified STEM runtime; exact private gateway service boundary; Access and RBAC parity; persistence/migration and failure tests; existing demo/learn routes unchanged until approved staging/activation. No homelab application server. | Planned after R6-E |
| JP-P3 R8 | Protected hosted educational pilot and independent teacher validation | Explicit owner approval for protected staging (proposed `pilot.jigyasapath.org`); actual authenticated admin/student/Marathi teacher/Hindi teacher workflows, LLM inference and deny/rollback tests, latency and availability; independent bilingual teacher validation and privacy/content/licensing review before real learners; separate learn-domain cutover authorization. | Planned after R7 |
| Later, independently scoped | Authorized broader curriculum/retrieval, speech, exam preparation and physical-device acceptance | Separate curriculum/source rights, model/runtime and product acceptance evidence. | Deferred until core POC is proved |

The [R6-D source candidate](docs/JP-P3-R32-R6-D.md) starts with verified algebraic proof generation; runtime admission and actual model evidence remain mandatory. The milestone must demonstrate actual Indian-LLM tutoring; it must not be declared complete using a deterministic-only response, mocked model call or a hosted shell without inference. Do not silently choose another model or restore the old hosting plan. A materially changed sequence or acceptance criteria requires an owner-approved roadmap amendment.

## Release and roadmap governance

- Begin each delivery with the active milestone, exact merged baseline/PR identity, retained evidence, product objective and explicitly excluded scope. Check canonical source and current roadmap before implementation.
- New functionality must trace to the active milestone's exit evidence; issue/PR descriptions must state why it advances the educational AI POC. If a blocker is unrelated, record and resolve the minimum prerequisite rather than moving the goal.
- Preserve R6-C source lock, historical milestone documents, evidence and approved design. A document update does not invalidate a completed technical result or establish new approval.
- Record any changed priority, selected model, hosting topology, quality target, scope expansion or deferment in this roadmap and the [POC scope](docs/POC-SCOPE.md); get explicit owner agreement before implementing a materially different plan.
- Maintain the existing professional repository, draft PR, tests, visual/UX review when applicable, all hosted CI/security/quality gates, exact source identity and owner merge decision. Passing local tests, hosted CI, merge, deployment and live operational acceptance are distinct events.
- Publish no learner data, actual credentials, private network topology, model weights or restricted curriculum material. Do not activate a route, Access policy, tunnel, gateway admission or new deployment merely because code is merged.

A synthetic POC may defer formal educator sign-off with recorded owner approval; it cannot represent a deterministic-only path as proof of AI tutoring, and it cannot waive formal educational and privacy review for real learners.
