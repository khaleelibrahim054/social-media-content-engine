#!/usr/bin/env bash
# Start the autopilot build. Run from anywhere: autopilot/run.sh [--step] [--shell]
#   --step   stop after each committed phase (review, then run again)
#   --shell  open a shell in the builder container instead of building
set -euo pipefail
cd "$(dirname "$0")/.."
COMPOSE=(docker compose -f autopilot/docker-compose.yml)

if [[ ! -f autopilot/.env ]]; then
  cp autopilot/.env.example autopilot/.env
  echo "Created autopilot/.env — add CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY, then run again."
  exit 1
fi
if ! grep -Eq '^(CLAUDE_CODE_OAUTH_TOKEN|ANTHROPIC_API_KEY)=.+' autopilot/.env; then
  echo "autopilot/.env has no CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY."
  exit 1
fi

if [[ ! -d .git ]]; then
  git init -q -b main
  git add -A
  git -c user.name="ml-reels autopilot" -c user.email="autopilot@localhost" commit -qm "Kit: rules, spec, plan, autopilot"
fi

"${COMPOSE[@]}" up -d --build

STEP=0
for arg in "$@"; do
  case "$arg" in
    --step) STEP=1 ;;
    --shell) exec "${COMPOSE[@]}" exec builder bash ;;
  esac
done

rm -f autopilot/STOP
echo "Autopilot running. Logs: autopilot/logs/   Stop after the current step: touch autopilot/STOP"
exec "${COMPOSE[@]}" exec -e STEP_MODE="$STEP" builder bash autopilot/loop.sh
