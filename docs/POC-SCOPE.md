# Authoritative POC scope and acceptance contract

**Last aligned: 2026-12-17; owner-approved showcase pause recorded 2026-12-26.** See [ordered roadmap](../ROADMAP.md) and [current/target architecture](../ARCHITECTURE.md). This document records the owner-confirmed LLM-first direction, not a release or deployment authorization. The canonical project is `piyushdaiya/jigyasapath`; professional identity only.

## Product hypothesis

JigyasaPath should demonstrate an Indian-LLM-powered, curriculum-grounded AI tutor that explains STEM in Marathi and Hindi for Maharashtra State Board learners. It should answer bounded Standard 9 synthetic questions, adapt explanations and offer hints and feedback. The deterministic solver is a correctness oracle and fallback, not the complete AI proposition. The initial content scope is the four qualified topic families: linear equations, motion, chemistry and biology, with original/authorized content and independent language-specific review.

The POC proves useful *verified model generation*. A model request that is rejected or replaced with deterministic content is not a successful LLM educational response. An offline tutor, a login screen, a scanner pass or a deployed static app is not completion of this POC.

## Current showcase boundary — 2026-12-26

The owner approved a bounded isolated AI demonstration attempt instead of activating the shared Gateway, then approved pausing development and sharing the public showcase kit pending feedback. The [public showcase](POC-SHOWCASE.md) is a useful offline/interactive educational experience, not a completed LLM POC. In the final schema-constrained trial the Marathi model response was received but a mathematical step failed verification; no accepted generated answer was released and the Hindi call was not attempted. Cleanup and rollback passed. Shared-Gateway admission, protected hosted AI, verified bilingual generation and formal educator review remain on HOLD. This is a temporary pause in delivery, not a reduction of the acceptance criteria below. No real learner pilot or live activation is approved.

## Evidence at scope reset

- PR #11 merge [1a560567](https://github.com/piyushdaiya/jigyasapath/commit/1a560567ebe8c4774d40e1cc9223dae776edb7fd) passed main application quality and CodeQL. Student/teacher/admin UI, access control and synthetic managed identity are substantial completed foundation.
- Current private tutor [service](../jp/stem/tutor/service.py) reports `model_calls: 0`; its 216 frozen deterministic cases and tests are not model accuracy results. Independent Marathi and Hindi teacher validation has been deferred for the synthetic POC.
- [Retained comparative report](../jp/stem/benchmark/COMPARATIVE-REPORT.md) screened 120 questions per mode. The three completed retained model runs had the following raw latency and hybrid fallback counts:

| Candidate | Raw p50 (s) | Raw p95 (s) | Hybrid fallback | POC decision |
|---|---:|---:|---:|---|
| Dhīr 5B Q8 | 0.795 | 1.338 | 119 / 120 | Lightweight primary candidate, conditional on exact runtime/license verification and educational evaluation |
| Dhīr 5B Thinking Q8 | 1.761 | 4.610 | 119 / 120 | Reasoning challenger, not automatic fallback |
| Krutrim-2 Q4 | 4.616 | 28.174 | 101 / 120 | Defer tested configuration |

Qwen3 was slower; Sarvam-M and Sarvam-30B were partial/unsuccessful under tested settings; Param2 was not tested due to a model revision HOLD. Read the comparative report for complete dispositions and limitations. Latency includes failed attempts and is not educational accuracy. All 120 released hybrid answers were identical across the three completed configurations after whitespace normalization, so the historical hybrid result did not demonstrate a distinct accepted model explanation. The report documents factual errors and does not establish a complete accuracy score or production licensing.

- **After owner-approved resumption:** R6-D must restore meaningful Indian LLM generation using Dhīr Q8 through the existing AI Gateway, then R6-E must evaluate it. Do not re-run the full seven-model matrix without evidence of a need; reuse exact already admitted artifacts and reverify model provenance, current availability, runtime, applicable license and resource constraints. Changing the primary model requires an explicit evidence-backed owner decision.

## Included in the POC

| Capability | Required result |
|---|---|
| Learner | Marathi and Hindi questions, verified LLM-generated explanations/hints and feedback, clear learning/failure states, deterministic scoring and safe supported fallback |
| Curriculum | Initial Standard 9 Maharashtra board-aligned topic scope using original or authorized examples; verified solution/reference context; no claim of complete Board coverage |
| Teacher | Separate Marathi and Hindi reviewer roles; review actual candidate answers and independently authored questions; no cross-language access |
| Administrator | Enrollment, teacher application/approval, role/language assignment, account lifecycle and session revocation; preserve already approved UI |
| AI integration | Existing privately admitted AI Gateway with dedicated JigyasaPath identity/task, local Dhīr candidate, quota and service isolation; no direct or duplicate inference endpoint, no hidden external fallback |
| Hosted application | Cloudflare-native PWA, protected Worker, managed admission and persistent role state; home infrastructure is inference/development only, not application origin |
| Evidence | Actual model and gateway calls; educational checks in both languages; exact source/model identities; local, hosted and live status kept distinct |

## Acceptance rules — do not substitute proxy metrics

Before claiming a working LLM POC, demonstrate real end-to-end Dhīr inference through the existing gateway for both languages on synthetic student flows, and release substantive verified generated responses. Verify numerical answers and curriculum facts, avoid unsafe/unsupported claims, and preserve refusals and deterministic fallback when a model is unavailable or a generated draft cannot be verified. Do not accept text merely because it is nonempty, and do not use exact equality with a canned deterministic answer as the only generation gate.

Separate the following metrics: attempts; actual model calls; responses received; valid generated drafts; *released substantive verified model responses*; deterministic fallbacks; unsupported/refused questions; timeouts/failures; correctness and language/pedagogy evaluation per language; p50/p95 latency measured end to end. Break down by route and language. Report all rejected outputs in aggregate without exposing real learner data. Determine explicit educational targets and minimum useful model-generated yield with the owner before R6-E blind/novel evaluation; do not retroactively tune a threshold to pass. Existing coverage/security gates remain mandatory.

Use the retained 120-question regression and 216-case private/novel deterministic bank as applicable baseline evidence. Evaluate genuinely novel unseen/teacher-authored questions separately; never treat author-novel cases or provided reference answers as independent teacher approval. Synthetic review does not validate educational credentials or Board endorsement. Formal independent teacher evaluation is deferred with owner agreement for the synthetic POC only; it remains mandatory before a real learner pilot.

## Out of scope until the ordered roadmap gates are satisfied

- New hosting/deployment or UI redesign ahead of demonstrable LLM tutoring, unless a minimum prerequisite is documented and owner-approved.
- Homelab-hosted JigyasaPath application, duplicate gateway, direct browser-to-model request, wide private-network binding or automatic external LLM fallback.
- Model-weight redistribution, restricted textbook corpus, real learner identity or student records, broad curriculum coverage, ASR/TTS, exam preparation, verified school/Board endorsement or production pilot readiness.
- Actual Cloudflare route/Access policy/tunnel activation and gateway/network policy changes without separately reviewed authorization. Canonical source merge is not permission to deploy.

## Change control and handoff

1. Before each deliverable read README, this scope contract, ROADMAP, architecture and relevant merged source/PRs; verify retained evidence and active milestone.
2. Document the exact objective, exclusions, evidence to be collected, UI impact, risks and exit condition in the PR. Use the [PR template](../.github/pull_request_template.md).
3. If a material assumption, hosting/model/sequence change or deferment is needed, obtain explicit owner agreement before implementation and update this scope/roadmap in the same reviewed PR or a preceding documentation-only PR. Record the rationale and what is superseded. Do not silently reclassify a hard gate, replace a primary objective with infrastructure or infer a live PASS from fixtures.
4. Preserve qualified historical artifacts and hash-locked milestone records; do not overwrite snapshots merely to make status text current. Active roadmap/scope are the navigation authority.
5. At milestone closure update the current state and exact PR/merge/CI/evidence links, and identify the next milestone or HOLD. No automatic merge, deployment or real-user acceptance.
