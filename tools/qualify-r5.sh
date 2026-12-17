#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/jp/stem"
umask 077
test "$(node --version)" = v26.13.1
python -c 'import sys,importlib.metadata as m; assert sys.version_info[:3]==(3,12,16); assert m.version("playwright")=="1.51.0"; import review; assert len(review.frozen())==216; print("PASS_R5_EXACT_SOURCE_LOCK="+review.verify_source())'
test -f .jp-evidence/stem/private-dist/index.html
mkdir -p .jp-evidence/r5
python -m bandit -r jp/stem/pilot_r5 -ll -ii
export COVERAGE_FILE="$PWD/.jp-evidence/r5/.coverage"
python -m coverage run --branch --concurrency=thread,greenlet --source="$PWD/jp/stem/pilot_r5" -m unittest discover -s tests/r5 -p 'test_*.py' -v
python -m coverage report --fail-under=80
python -m coverage xml -o .jp-evidence/r5/coverage.xml
node --check jp/stem/pilot_r5/client.js
node --check jp/stem/pilot_r5/student.js
node --experimental-test-coverage --test-coverage-include='jp/stem/pilot_r5/*.js' --test-coverage-lines=80 --test-coverage-branches=80 --test-coverage-functions=80 --test-reporter=spec --test-reporter-destination=stdout --test-reporter=lcov --test-reporter-destination=.jp-evidence/r5/client.lcov.info --test tests/r5/client.test.mjs
python - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
root=ET.parse('.jp-evidence/r5/coverage.xml').getroot()
classes={Path(c.attrib['filename']).name:c for c in root.findall('.//class')}
expected={'__init__.py','__main__.py','pages.py','server.py','store.py'}
assert set(classes)==expected, classes.keys()
for name in expected-{'__init__.py'}:
    assert any(int(l.attrib['hits'])>0 for l in classes[name].findall('lines/line')), name
lcov=Path('.jp-evidence/r5/client.lcov.info').read_text()
for name in ('client.js','student.js'): assert f'jp/stem/pilot_r5/{name}' in lcov,name
print('PASS_R5_REAL_RUNTIME_COVERAGE_INVENTORY')
PY
printf '\nRESULT=PASS_JP_P3_R32_R5_PROTECTED_LOCAL_SYNTHETIC_PILOT\n'
