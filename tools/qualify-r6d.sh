#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/jp/stem"
umask 077
mkdir -p .jp-evidence/r6d
export COVERAGE_FILE="$PWD/.jp-evidence/r6d/.coverage"
python -m bandit -r jp/stem/pilot_r6d -ll -ii
python -m coverage run --branch --concurrency=thread,greenlet --source=jp/stem/pilot_r6d -m unittest discover -s jp/stem/tests -p 'test_r6d_tutor.py' -v
python -m coverage run --append --branch --concurrency=thread,greenlet --source=jp/stem/pilot_r6d -m unittest discover -s tests/r6d -p 'test_*.py' -v
python -m coverage report --fail-under=80
python -m coverage xml -o .jp-evidence/r6d/coverage.xml
printf '\nRESULT=PASS_R6D_FIXTURE_ONLY; LIVE_INFERENCE_PENDING\n'
