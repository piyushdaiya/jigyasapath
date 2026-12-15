# Quality gates

## Bootstrap

The first main analysis establishes scanner connectivity and a real tooling baseline. The workflow tests the documentation inventory and generates Python coverage for that validator. This is not application coverage. The bootstrap Sonar scan runs on main and manual main runs, while PRs run documentation/tooling tests; the first analysis needs a main baseline. No Sonar check is bypassed after a scanner failure. No application source may be admitted under the bootstrap-only workflow.

SonarQube Cloud: organization piyushdaiya, project piyushdaiya_jigyasapath, GitHub repository secret SONAR_TOKEN mapped to SONAR_TOKEN. Use CI-based analysis (Administration > Analysis Method; automatic analysis off), full Git history and wait for the server quality gate. A missing token, scanner failure or failed gate is a failure, not a pass. Do not print secret values.

## Application admission

Before the first application PR merges, replace the bootstrap-only scope and workflow with full PR/main application analysis. Include all production Python, React TS/TSX, logic and Worker code; distinguish tests and justified generated/vendor exclusions. Generate fresh Python coverage XML and JS/TS LCOV from real tests. Reject missing, empty, stale or unmapped reports; do not use bootstrap coverage as application evidence.

Minimum new-code coverage 80%, locally and in official SonarQube where applicable; target security, reliability and maintainability A, duplication at most 3%, all security hotspots reviewed, no unresolved high/critical risks. Do not lower thresholds, add misleading exclusions or manufacture coverage. Verify the server's actual gate configuration; repository settings and branch protection require owner verification.

Python CI dependency installation must use reviewed, pinned binary wheels (`--only-binary :all:`); missing compatible wheels fail the job rather than silently building source distributions. Binary-only installation does not replace dependency vulnerability review.

Required checks: reproducible dependency installation; Python/JS lint, type and syntax checks; unit, integration and browser tests; secret, dependency and static security scanning; accessibility and visual regression; performance measured against a defined workload. Review scope-appropriate evidence and publish no application until gates and review pass.

## Evidence

Keep exact source and lockfile identity, environment/tool versions, test logs and sanitized reports. Local R2 evidence reports 12 Python tests, 99% measured Python coverage, 9 logic/Worker tests, a passing 80% line gate for selected JS modules, Vite build, browser candidate and Cloudflare dry-run. This is not full React coverage or hosted CI. Zero npm findings in that run is not a perpetual security guarantee. Visual fidelity remains on hold.
