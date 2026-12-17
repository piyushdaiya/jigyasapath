# Quality gates

## Canonical engineering admission

Current merged baseline: [R6-C PR #11](https://github.com/piyushdaiya/jigyasapath/pull/11), with passing main [application quality](https://github.com/piyushdaiya/jigyasapath/actions/runs/50143135206) and [CodeQL](https://github.com/piyushdaiya/jigyasapath/actions/runs/50143135240). The original documentation-tooling bootstrap was superseded; it is not application evidence. The source-controlled [quality workflow](../.github/workflows/ci.yml), [CodeQL workflow](../.github/workflows/codeql.yml) and [Sonar properties](../sonar-project.properties) are the executable reference, not this historical baseline statement.

SonarQube Cloud: organization piyushdaiya, project piyushdaiya_jigyasapath, repository secret SONAR_TOKEN. Use CI-based analysis, full Git history and wait for the actual server quality gate. Missing secret, scanner failure or failed gate is a failure; do not print secret values.

Before merging require applicable full application and security checks, including existing integrated application, protected synthetic pilot, private STEM, R5/R6/R6-C, secrets, CodeQL analysis and separate CodeQL findings, and Sonar steps. Do not drop checks or interpret workflow success as closure of a red findings check. Include all production Python, React TS/TSX, logic and Worker code as appropriate; distinguish tests and justified generated/vendor exclusions. Generate fresh Python XML and JS/TS LCOV from real tests. Reject missing, empty, stale or unmapped reports; do not use bootstrap coverage or invented coverage.

Existing requirements remain: minimum applicable new-code coverage 80%, locally and in official SonarQube where configured, target security, reliability and maintainability A, duplication at most 3%, all applicable security hotspots reviewed, no unresolved high/critical risks. Verify actual server gate configuration and branch protections; this document does not change them. Do not lower thresholds, manufacture coverage, add misleading exclusions, suppress real findings or dismiss new risk without evidence and explicit approval.

Retain exact Python and Node/npm pins from the workflow and reviewed lockfiles. Python CI uses binary-only wheels, pinned hashes, no unreviewed dependency resolution, `pip check` and vulnerability audit. `requirements-ci.lock.txt` captures the 49 resolved baseline application/quality packages for CPython 3.12.16 on Ubuntu 24.04 x86-64; R6-C adds the reviewed identity dependency lock `requirements-r6c.lock.txt`. Platform-specific wheel identities differ on macOS. Preserve npm admission and scripts policy, exact reviews and binary/package hashes. Do not use blanket force-fix or unreviewed install scripts.

Required evidence includes reproducible installation, syntax/type/logic checks, unit/integration and actual browser tests, dependency/secret/static security analysis, accessibility and approved visual regression, performance on a defined workload and review of material UI changes. Preserve existing evidence-bound visual policy and goldens; a change to policy or golden requires explicit owner approval.

## LLM POC gate (R6-D/R6-E; not yet passed)

The [POC scope](POC-SCOPE.md) and [Roadmap](../ROADMAP.md) set the product-specific gate. Prove real dedicated-gateway Dhīr calls from both Marathi and Hindi student workflows and useful verified model-generated explanations. Measure actual route-specific results, educational correctness, fallback/refusal, failures and latency, visibly distinguishing deterministic output and synthetic/unit mocks from accepted actual model generation. Require evidence of model/runtime/quantization and applicable rights, scoped identity and other-client regression. Keep personal data out of all prompts/evidence.

Before the R6-E novel evaluation, explicitly agree minimum useful generation yield, correctness, language/pedagogy and safety gates with the owner and separate historical regression from genuinely unseen cases. Do not retune gates after seeing evaluation results. The original deterministic benchmark remains a regression baseline, not a proof of LLM performance. Formal independent Marathi/Hindi teacher validation remains deferred for synthetic POC only; no real learner pilot without educational/privacy/content approval.

## Hosted and live acceptance

Hosting-native runtime and persistence migration follows the AI qualification, not the reverse. Validate Access assertions, roles/language isolation, quota, lifecycle and session revocation, secure private inference admission and end-to-end failure/rollback behavior. The previous isolated Unix-origin technical qualification is not proof of native Worker runtime or live Cloudflare ingress. Approved owner UI remains in force unless material changes require a fresh review.

Keep author, actual local, live runtime, hosted CI, merge, deployment and real operational acceptance distinct. Use exact source and model/build/lock identities, sanitized reports, independent reviews and owner decision. Do not merge or deploy simply because one scanner or local script passed. The current repository documentation is an alignment action only; no quality configuration, active route, gateway access or deployment is modified.
