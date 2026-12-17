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
# Measure by directory, not import name: tests and direct CLI entrypoints
# must contribute to the same data file. Greenlet-aware tracing also covers
# Playwright sync callbacks; thread tracing covers loopback HTTP. Preserve the original five-file
# active-runtime gate and the existing nine-file combined gate.
coverage_source="$PWD/jp/stem"
active_files="$coverage_source/review.py,$coverage_source/tutor/r32.py,$coverage_source/tutor/service.py,$coverage_source/tutor/server.py,$coverage_source/tutor/engine.py"
coverage_files="$active_files,$coverage_source/tutor/retained_r2/gateway.py,$coverage_source/benchmark_local.py,$coverage_source/browser_check.py,$coverage_source/check_build.py"
export COVERAGE_FILE="$PWD/.jp-evidence/stem/.coverage"
python -m coverage run --branch --concurrency=thread,greenlet --source="$coverage_source" -m unittest discover -s jp/stem/tests -p 'test_*.py'
python -m coverage report --include="$active_files" --fail-under=80
node --experimental-test-coverage --test-coverage-include='apps/web/stem/src/poc-client.ts' --test-coverage-lines=80 --test-coverage-branches=80 --test-coverage-functions=80 --test-reporter=spec --test-reporter-destination=stdout --test-reporter=lcov --test-reporter-destination=.jp-evidence/stem/client.lcov.info --test jp/stem/tests/client.check.mjs
fixture="$(mktemp -d "$PWD/.jp-evidence/stem/teacher-fixture.XXXXXX")"
trap 'rm -rf -- "$fixture"' EXIT
source_root="$PWD"
(cd "$fixture"; python "$source_root/jp/stem/review.py" prepare --language mr; python "$source_root/jp/stem/review.py" prepare --language hi)
JP_TEACHER_FIXTURE="$fixture" node --experimental-test-coverage --test-coverage-include='jp/stem/qualification/review.js' --test-reporter=spec --test-reporter-destination=stdout --test-reporter=lcov --test-reporter-destination=.jp-evidence/stem/review.lcov.info --test jp/stem/tests/review_ui.check.cjs
python - <<'PYEOF'
from pathlib import Path
p=Path('.jp-evidence/stem/review.lcov.info')
s=p.read_text()
assert 'jp/stem/qualification/review.js' in s and any(line.startswith('DA:') and int(line.split(',')[1])>0 for line in s.splitlines()),'review_js_coverage_missing'
print('PASS_R33_REVIEW_JS_LCOV_INVENTORY')
PYEOF
./node_modules/.bin/vitest run --config vitest.stem.config.mjs --coverage
# Capture real benchmark and browser qualification, not just unit-test coverage.
python -m coverage run --append --branch --concurrency=thread,greenlet --source="$coverage_source" jp/stem/benchmark_local.py --record
# Public build is created by the existing integrated application workflow; no deployment.
test -f dist/index.html
./node_modules/.bin/tsc --noEmit --project tsconfig.stem.json
./node_modules/.bin/vite build --config vite.stem.config.mjs
python -m coverage run --append --branch --concurrency=thread,greenlet --source="$coverage_source" jp/stem/check_build.py dist .jp-evidence/stem/private-dist
python -m coverage run --append --branch --concurrency=thread,greenlet --source="$coverage_source" jp/stem/browser_check.py
python -m coverage report --include="$coverage_files" --fail-under=80
python -m coverage xml --include="$coverage_files" -o .jp-evidence/stem/coverage.xml
python - <<'PYEOF'
from pathlib import Path
import xml.etree.ElementTree as ET
root=ET.parse(Path('.jp-evidence/stem/coverage.xml')).getroot()
# Coverage XML may use paths relative to its measured source directory or
# repository root. Resolve each class to one and only one of the nine files.
targets={'review.py','tutor/r32.py','tutor/service.py','tutor/server.py','tutor/engine.py',
         'tutor/retained_r2/gateway.py','benchmark_local.py','browser_check.py','check_build.py'}
seen=set()
for cls in root.findall('.//class'):
    name=Path(cls.get('filename','')).as_posix()
    matches={target for target in targets if name==target or name.endswith('/'+target)}
    assert len(matches)==1,'unexpected_coverage_class:'+name
    target=matches.pop()
    assert target not in seen,'duplicate_coverage_class:'+name
    seen.add(target)
    hits=[int(line.get('hits','0')) for line in cls.findall('lines/line')]
    assert hits and any(hits),'missing_real_coverage:'+target
assert seen==targets,'coverage_inventory:'+str(sorted(targets-seen))
print('PASS_R33_REAL_QUALIFICATION_COVERAGE_INVENTORY')
PYEOF
printf '\nRESULT=PASS_JP_P3_R32_R2_LOCAL_TECHNICAL_CANDIDATE_ONLY\n'
