# Security

JigyasaPath is a development POC, not an authorized student-data processing service. Use synthetic questions and original or appropriately licensed example material until privacy, content and educational review are complete.

## Reporting

Use GitHub private vulnerability reporting if enabled, or contact the repository owner privately. Do not publish secrets, exploit details, personal data or private infrastructure evidence in a public issue. No response-time or bounty commitment is asserted.

## Required controls

- Least-privilege CI permissions, pinned actions, scoped secrets and dependency scanning.
- No secret values in source, logs or client bundles. The Sonar secret is referenced by name only.
- Managed Access admission is distinct from application roles. Preserve R6-C verified assertion, subject/session binding, lifecycle revocation and exact role/language isolation; do not treat a synthetic or local test as live admission.
- Target Cloudflare-native application hosting. Only a separately authorized, narrow Worker-to-existing-AI-Gateway service binding may reach private inference, with independent service identity, bounds and negative tests. No public gateway/Ollama endpoint, direct browser calls or broad private-network binding. Public demo cannot reach private inference by default.
- No implicit external AI fallback or cross-product learner-data sharing. Strip identity and credentials from inference payloads; request only minimized question and authorized context. Distinguish verified generated response, deterministic fallback and refusal; do not grant model output authority over roles, records, curriculum or assessment scoring.
- Validate content, answer visibility, input bounds, authorization and source provenance; do not execute model-generated commands.
- Review privacy, retention, consent and applicable child-data obligations before a school pilot.
- Review vulnerability findings, security hotspots and residual risks before release. Do not lower gates or conceal failures.

No live application or gateway activation, domain cutover, Access policy change, private connector or network change is authorized by this baseline or documentation. Hosted and real-user gates remain separate. See [POC scope](docs/POC-SCOPE.md) and [architecture](ARCHITECTURE.md).
