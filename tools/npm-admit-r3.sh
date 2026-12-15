#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(node --version)" = v26.13.1
test "$(npm --version)" = 11.20.0
npm ci --ignore-scripts --no-audit --no-fund
node --input-type=commonjs - <<'JS'
const assert=require('node:assert/strict');
for(const [name,v] of Object.entries({wrangler:'4.173.1',esbuild:'0.28.2',workerd:'1.20261208.1'}))assert.equal(require('./node_modules/'+name+'/package.json').version,v,name);
console.log('PASS_PINNED_NATIVE_SCRIPT_DEPENDENCIES');
JS
npm install-scripts ls 2>&1 | tee .jp-evidence/npm-install-scripts.log
grep -Fq 'No packages with unreviewed install scripts.' .jp-evidence/npm-install-scripts.log
npm rebuild esbuild workerd
npm audit --audit-level=moderate
npm audit --omit=dev --audit-level=moderate
npm exec -- wrangler --version
