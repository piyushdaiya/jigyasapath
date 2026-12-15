#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export JP_MODE=demo
python -m uvicorn jp_r2.api:from_env --factory --host 127.0.0.1 --port 8767 --no-access-log &
PID=$!
trap 'kill "$PID" 2>/dev/null || true; wait "$PID" 2>/dev/null || true' EXIT
for i in {1..40}; do
  if ! kill -0 "$PID" 2>/dev/null; then exit 1; fi
  if curl --noproxy '*' -fsS http://127.0.0.1:8767/healthz >/dev/null 2>&1; then break; fi
  sleep .25
done
curl --noproxy '*' -fsS http://127.0.0.1:8767/healthz; echo
printf 'JigyasaPath: http://127.0.0.1:5173/ (Ctrl+C stops both services)\n'
npm run dev
