#!/usr/bin/env bash
# The definition of green. Used by the builder at the end of each phase and re-run by loop.sh before committing.
set -uo pipefail
cd "$(dirname "$0")/.."

fail=0
step() { echo; echo "── $*"; }
run() { step "$*"; if ! "$@"; then echo "✗ FAILED: $*"; fail=1; fi; }
phase_done() { grep -qP "^- \[x\] \*\*Phase $1 " docs/plan.md; }

if [[ -f api/pyproject.toml ]]; then
  pushd api >/dev/null
  run uv sync --quiet
  run uv run ruff check .
  run uv run ruff format --check .
  run uv run mypy
  run uv run pytest -q
  popd >/dev/null
elif phase_done 0; then
  echo "✗ api/ is missing but Phase 0 is ticked"; fail=1
fi

if [[ -f tts-server/pyproject.toml ]]; then
  pushd tts-server >/dev/null
  run uv sync --quiet
  run uv run ruff check .
  run uv run pytest -q
  popd >/dev/null
fi

if [[ -f dashboard/package.json ]]; then
  pushd dashboard >/dev/null
  run pnpm install --silent
  run pnpm lint
  run pnpm exec tsc --noEmit
  run pnpm exec vitest run
  run pnpm build
  if [[ -f e2e/RUN_IN_VERIFY ]]; then run pnpm e2e; fi
  popd >/dev/null
elif phase_done 0; then
  echo "✗ dashboard/ is missing but Phase 0 is ticked"; fail=1
fi

if [[ -f deploy/docker-compose.prod.yml ]] && command -v docker >/dev/null; then
  run docker compose -f deploy/docker-compose.prod.yml config -q
fi

echo
if (( fail )); then echo "VERIFY: RED"; exit 1; fi
echo "VERIFY: GREEN"
