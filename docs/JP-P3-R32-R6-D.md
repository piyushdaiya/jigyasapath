# R6-D — Verified model-step integration (source candidate)

Baseline: merged PR #12, `dad65175abb75c484d8514f36741908595541ea8`.
The active POC scope and roadmap remain authoritative. This is a bounded first
generative vertical slice; it is not a qualified live Indian LLM POC.

- Existing role-gated managed student tutor and teacher/admin workflows retained.
- The application sends only exact affine coefficients and language to the
  dedicated private `stem.explain` task. No original question text, learner
  pseudonym, cookie, Access assertion or history is sent.
- Dhīr Q8 proposes reversible algebraic operations and intermediate equations.
  The app independently checks each transformation in exact rational arithmetic,
  prevents cycles, requires isolated x and the correct solution, and renders
  only verified step text in Marathi or Hindi. Distinct valid proof paths are
  allowed; arbitrary free-form prose is never released.
- The approved UI retains the same layout, with explicit verified AI, deterministic,
  fallback and unsupported labels. A fallback is not a successful LLM answer.
- Initially eligible: supported one-variable linear equations with one solution,
  not feedback claims, already-isolated, degenerate or secret/injection prompts.
  Motion, chemistry and biology remain on the existing deterministic path.
  Further language pedagogy, hints, science generation and novel evaluation are
  R6-E work and remain unqualified.
- Existing public Worker, DNS, Access, tunnels, deployment state, account roles,
  and frozen 216-case deterministic bank are unchanged. Local preview only.
- Gateway identity and model/runtime SHA-256 pins are checked against the
  retained R3 candidate. Public publisher cards declare Apache-2.0:
  https://huggingface.co/zenteiq-ai/Dhir-5B-A1.7B and
  https://huggingface.co/zenteiq-ai/Dhir-5B-A1.7B-GGUF. Exact revision/license
  retention, runtime and dependencies must be independently reviewed on the
  actual host; this is not a legal or deployment approval.
- The separate gateway candidate is for the existing private gateway; it requires
  an explicitly bound independent credential, quota, mTLS worker and verified
  model runtime. No other application credentials or external inference fallback.

Evidence categories: requests, gateway attempts, confirmed model responses,
released verified model steps, deterministic fallback and unsupported. A transport
failure after sending a request may have an unknown underlying model-call outcome;
zero confirmed calls does not prove zero provider calls. Fixture counters are
never live counts. R6-D remains HOLD until actual admitted calls release verified
answers through the application in both languages and gateway regression passes.
