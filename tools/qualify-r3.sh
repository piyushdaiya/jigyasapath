#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .jp-evidence
python -c 'import sys; assert sys.version_info[:3]==(3,12,16),sys.version'
python -m pip check
python -m compileall -q jp jp_r2 tests tools
python -m pip_audit --strict
python -m bandit -r jp jp_r2 tools/bootstrap -ll -ii
python tools/bootstrap/validate_docs.py
python -m coverage erase
python -m coverage run --branch --source=jp,jp_r2,tools/bootstrap -m unittest discover -s tests -p 'test*.py'
python -m coverage run --append --branch --source=jp,jp_r2,tools/bootstrap -m unittest discover -s tests/bootstrap
PYTHONPATH="$PWD/jp/stem" python -m coverage run --append --branch --source=jp,jp_r2,tools/bootstrap -m unittest discover -s jp/stem/tests -p 'test_*.py'
python -m coverage report --fail-under=80
python -m coverage xml
npm test
npm run test:coverage
python tools/check_coverage_r3.py
npm run build
python -m playwright install chromium
python tools/browser_r3.py
python tools/browser_hosting_r3.py
npm run deploy:preview
PYTHONPATH=. python tools/benchmark.py
node --experimental-strip-types tools/bench-r2.mjs
node --experimental-strip-types tools/bench-r3.mjs
printf '\nRESULT=PASS_JP_R3_LOCAL_CANDIDATE_ONLY\n'
