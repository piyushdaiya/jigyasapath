#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(node --version)" = v26.13.1
test "$(npm --version)" = 11.20.0
python -c 'import sys, importlib.metadata as m; assert sys.version_info[:3]==(3,12,16); assert m.version("playwright")=="1.51.0"'
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/jp/stem"
umask 077
mkdir -p .jp-evidence/stem
python -c 'import review;print("PASS_EXACT_R32_R2_SOURCE_LOCK="+review.verify_source()); assert len(review.frozen())==216'
python -m compileall -q jp/stem
node --check jp/stem/qualification/review.js
# Keep original application coverage gate intact; measure active private runtime and reviewer code separately.
COVERAGE_FILE=.jp-evidence/stem/.coverage python -m coverage run --branch --source=review,tutor.r32,tutor.service,tutor.server,tutor.engine -m unittest discover -s jp/stem/tests -p 'test_*.py'
COVERAGE_FILE=.jp-evidence/stem/.coverage python -m coverage report --fail-under=80
COVERAGE_FILE=.jp-evidence/stem/.coverage python -m coverage xml -o .jp-evidence/stem/coverage.xml
node --experimental-test-coverage --test-coverage-include='apps/web/stem/src/poc-client.ts' --test-coverage-lines=80 --test-coverage-branches=80 --test-coverage-functions=80 --test-reporter=spec --test-reporter-destination=stdout --test-reporter=lcov --test-reporter-destination=.jp-evidence/stem/client.lcov.info --test jp/stem/tests/client.check.mjs
fixture="$(mktemp -d)"
trap 'rm -rf -- "$fixture"' EXIT
python jp/stem/review.py prepare --language mr --output "$fixture/mr"
python jp/stem/review.py prepare --language hi --output "$fixture/hi"
node jp/stem/tests/review_ui.check.cjs "$fixture"
./node_modules/.bin/vitest run --config vitest.stem.config.mjs --coverage
python jp/stem/benchmark_local.py --output .jp-evidence/stem/performance.json
# Public build is created by the existing integrated application workflow; no deployment.
test -f dist/index.html
./node_modules/.bin/tsc --noEmit --project tsconfig.stem.json
./node_modules/.bin/vite build --config vite.stem.config.mjs
python jp/stem/check_build.py dist .jp-evidence/stem/private-dist
python jp/stem/browser_check.py .jp-evidence/stem/private-dist .jp-evidence/stem
printf '\nRESULT=PASS_JP_P3_R32_R2_LOCAL_TECHNICAL_CANDIDATE_ONLY\n'
