#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .jp-evidence/p21
python -c 'import sys; assert sys.version_info[:3] == (3,12,16),sys.version'
[[ "$(node --version)" == v26.13.1 ]]
for path in pilot/*.mjs pilot/tests/*.mjs; do node --check "$path"; done
python -m compileall -q pilot
python -m pip check
python -m pip_audit --strict
python -m bandit -r pilot -x pilot/tests -ll -ii
node --experimental-test-coverage --test-coverage-include='pilot/*.mjs' \
  --test-coverage-lines=80 --test-coverage-branches=80 --test-coverage-functions=80 \
  --test-reporter=spec --test-reporter-destination=stdout \
  --test-reporter=lcov --test-reporter-destination=.jp-evidence/p21/lcov.info \
  --test pilot/tests/worker.test.mjs
COVERAGE_FILE=.jp-evidence/p21/.coverage python -m coverage run --branch --source=pilot.origin -m unittest discover -s pilot/tests -p 'test_*.py'
COVERAGE_FILE=.jp-evidence/p21/.coverage python -m coverage report --fail-under=80
COVERAGE_FILE=.jp-evidence/p21/.coverage python -m coverage xml -o .jp-evidence/p21/coverage.xml
node pilot/tests/benchmark.mjs
node pilot/tests/runtime-compat.mjs
./node_modules/.bin/wrangler deploy --dry-run --config pilot/wrangler.jsonc
printf '\nRESULT=PASS_JP_P21_SOURCE_SYNTHETIC_QUALIFICATION_ONLY\n'
