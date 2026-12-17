#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/jp/stem"
umask 077
test "$(node --version)" = v26.13.1
python -c 'import sys,importlib.metadata as m; assert sys.version_info[:3]==(3,12,16); assert m.version("playwright")=="1.51.0"; import review; assert len(review.frozen())==216; print("PASS_R6_SOURCE_LOCK="+review.verify_source())'
test -f .jp-evidence/stem/private-dist/index.html
mkdir -p .jp-evidence/r6
python -m bandit -r jp/stem/pilot_r6 -ll -ii
export COVERAGE_FILE="$PWD/.jp-evidence/r6/.coverage"
python -m coverage run --branch --concurrency=thread,greenlet --source="$PWD/jp/stem/pilot_r6" -m unittest discover -s tests/r6 -p 'test_*.py' -v
python -m coverage report --fail-under=80
python -m coverage xml -o .jp-evidence/r6/coverage.xml
printf '\nRESULT=PASS_R6_LOCAL_MANAGED_ENROLLMENT_CANDIDATE; HOSTED_IDENTITY_NOT_ACTIVATED\n'
