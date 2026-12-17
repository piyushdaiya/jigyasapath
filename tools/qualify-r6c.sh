#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/jp/stem"
unset JP_R6C_AUTHOR_WIRE
umask 077
mkdir -p .jp-evidence/r6c
python -c 'import importlib.metadata as m,sys; assert sys.version_info[:3]==(3,12,16); assert {n:m.version(n) for n in ("PyJWT","cryptography","cffi","pycparser")}=={"PyJWT":"2.15.1","cryptography":"51.0.1","cffi":"2.1.1","pycparser":"3.12"}; import review; print("PASS_R6C_SOURCE_LOCK="+review.verify_source()); assert len(review.frozen())==216'
python -m pip check
python -m pip_audit --strict
python -m bandit -r jp/stem/pilot_r6c -ll -ii
test -f .jp-evidence/stem/private-dist/index.html
export COVERAGE_FILE="$PWD/.jp-evidence/r6c/.coverage"
python -m coverage run --branch --concurrency=thread,greenlet --source="$PWD/jp/stem/pilot_r6c" -m unittest discover -s tests/r6c -p 'test_*.py' -v
python -m coverage report --fail-under=80
python -m coverage xml -o .jp-evidence/r6c/coverage.xml
python tests/r6c/benchmark.py --output .jp-evidence/r6c/performance.json
printf '\nRESULT=PASS_R6C_SYNTHETIC_MANAGED_IDENTITY_AND_UNIX_INGRESS; LIVE_EDGE_NOT_ACTIVATED\n'
