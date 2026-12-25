#!/usr/bin/env bash
# Run in the disposable GitHub runner after docker compose up --wait.
set -euo pipefail
api=http://127.0.0.1:8000
curl -fsS "$api/health"
curl -fsS "$api/ready"
curl -fsS "$api/docs" >/dev/null
curl -fsS "$api/api/v1/examples" | python3 -c 'import json,sys; assert len(json.load(sys.stdin))==4'
node tests/browser_smoke.cjs
node tests/browser_chat_errors.cjs
node tests/browser_sources.cjs
docker compose stop qdrant
test "$(curl -sS -o /dev/null -w '%{http_code}' "$api/ready")" = 503
curl -fsS "$api/health"
node tests/browser_smoke.cjs --degraded
docker compose up -d --wait --wait-timeout 90
curl -fsS "$api/ready"
echo "PASS: service recovery"
