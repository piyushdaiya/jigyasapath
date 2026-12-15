# Contributing

Use the professional repository, feature branches and reviewed pull requests targeting main. Never force-push shared history or commit local secrets, private deployment settings, model weights, restricted curriculum files, student records or generated environment directories.

Use Python 3.12 in a local .venv and a pinned Node/npm toolchain with a committed npm lockfile once application source is imported. Reproduce dependencies from reviewed locks and requirements. Scope install-script approvals to reviewed versions; never use an unrestricted forced dependency fix.

For an implementation change, identify requirements and affected screens, execute syntax, unit/integration, security, coverage, performance and applicable browser tests, and attach sanitized evidence. Separate author fixtures from actual local, hosted and live qualification. Use exact source and build identities and retain historical visual references.

The bootstrap workflow deliberately covers documentation tooling only. The first application PR must replace its analysis scope with all production application sources, real Python and JS/TS coverage reports, PR/main quality gates, and applicable security checks. See [quality gates](docs/QUALITY_GATES.md).

No implicit source or content license is granted. Confirm contributor and third-party rights before copying or translating code or distributing curriculum material. No release or deployment without explicit scope and review.
