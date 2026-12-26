#!/usr/bin/env bash
# Starts the whole stack for Playwright: a fresh, migrated and seeded test database, the API (port 8000, the one
# the dashboard build rewrites /api to), worker, scheduler and the dashboard (port 3100). Every integration is Fake.
# Stays in the foreground; stopping it (Playwright does) stops everything.
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT="$PWD"

DB_URL="${E2E_DATABASE_URL:-${TEST_DATABASE_URL:-postgresql+asyncpg://reels:reels@localhost:5432/ml_reels_agent_test}}"
PG_URL="${DB_URL/+asyncpg/}"
DB_NAME="${PG_URL##*/}"
ADMIN_URL="${PG_URL%/*}/postgres"
RUN_DIR="$(mktemp -d)"

export APP_ENV=Testing
export DATABASE_URL="$DB_URL" TEST_DATABASE_URL="$DB_URL"
export PUBLIC_BASE_URL="http://localhost:3100"
export APP_SECRET_KEY="e2e-signing-secret"
APP_ENCRYPTION_KEY="$(cd api && uv run python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
export APP_ENCRYPTION_KEY
export AGENT_MODE=Fake TTS_MODE=Fake RENDERER_MODE=Fake TELEGRAM_MODE=Fake INSTAGRAM_MODE=Fake STORAGE_MODE=Fake
export FAKE_RENDER_SIZE_DIVISOR=4 SCHEDULER_TICK_SEC=2 LATE_APPROVAL_POLICY=Immediately
export ARGON2_TIME_COST=1 ARGON2_MEMORY_KIB=8 ARGON2_PARALLELISM=1
export WORK_DIR="$RUN_DIR/work" STORAGE_DIR="$RUN_DIR/storage" STUDIO_DIR="$ROOT/studio"
export E2E_OWNER_EMAIL="${E2E_OWNER_EMAIL:-e2e-owner@example.test}"
export E2E_OWNER_PASSWORD="${E2E_OWNER_PASSWORD:-e2e-owner-password}"

pids=()
cleanup() {
  for pid in "${pids[@]:-}"; do [[ -n "$pid" ]] && kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
  rm -rf "$RUN_DIR"
}
trap cleanup EXIT INT TERM

# Fresh database: drop everything, migrate, create the owner, seed the demo scenarios.
if ! psql "$ADMIN_URL" -tAc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" | grep -q 1; then
  psql "$ADMIN_URL" -q -c "CREATE DATABASE \"$DB_NAME\""
fi
psql "$PG_URL" -q -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
(
  cd api
  uv run alembic upgrade head
  uv run reels create-admin "$E2E_OWNER_EMAIL" --name "[Claude QA] E2E Owner" --password "$E2E_OWNER_PASSWORD"
  uv run reels seed-scenarios
)

(cd api && exec uv run uvicorn reels.main:app --port 8000 --log-level warning) & pids+=($!)
(cd api && exec uv run reels worker --loops 2) & pids+=($!)
(cd api && exec uv run reels scheduler) & pids+=($!)

cd dashboard
if [[ ! -f .next/BUILD_ID ]]; then pnpm build; fi
APP_ENV=Testing pnpm exec next start -p 3100 & pids+=($!)
wait -n
