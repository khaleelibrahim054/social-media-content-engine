#!/usr/bin/env bash
# Smoke test of the Fake stack (docker-compose.fake.yml) through Caddy: health, dashboard, sign-in.
set -euo pipefail
base="${SMOKE_BASE_URL:-http://localhost:8080}"
email="${SMOKE_EMAIL:-smoke-owner@example.test}"
password="${SMOKE_PASSWORD:-smoke-password-1234}"
compose=(docker compose -f deploy/docker-compose.prod.yml -f deploy/docker-compose.fake.yml)
cd "$(dirname "$0")/.."

echo "· creating the smoke owner (ignored if it exists)"
"${compose[@]}" run --rm -T api reels create-admin "$email" --name "Smoke" --password "$password" || true

echo "· waiting for the stack"
for _ in $(seq 1 60); do curl -fsS "$base/api/v1/health" >/dev/null 2>&1 && break; sleep 5; done
echo "· health"
curl -fsS "$base/api/v1/health" | grep -q '"ok"'
echo "· dashboard"
curl -fsS -o /dev/null "$base/"
echo "· sign-in"
curl -fsS -o /dev/null -D - -H 'Content-Type: application/json' \
  -d "{\"email\":\"$email\",\"password\":\"$password\"}" "$base/api/v1/auth/login" | grep -qi '^set-cookie: reels_session='
echo "smoke OK"
